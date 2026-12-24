# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Background jobs of server.py: import worker, NAS care, step pictures, headings, notifications and the start.
Endless loops are stopped after one round by letting time.sleep (or the queue) raise Stop."""
import io
import json
import os
import pathlib
import shutil
import tempfile
import threading
import unittest
from unittest import mock

import db
import plan
import recipe_import
import server

NAMES = os.environ["FOOODIE_VOTERS"]

A, B = NAMES.split(",")[:2]


class Stop(Exception):
    """Ends an endless background loop in a test."""


def jpeg(width=40, height=30):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (width, height), (90, 160, 60)).save(b, "JPEG")
    return b.getvalue()


def steps(rid):
    """step_images as stored (NULL = still to fetch)."""
    return db.one("SELECT step_images FROM recipes WHERE id=?", rid)["step_images"]


def sleeps(n):
    """time.sleep replacement: lets the loop run n times, then stops it."""
    calls = []

    def sleep(_seconds):
        calls.append(_seconds)
        if len(calls) > n:
            raise Stop()
    return sleep


class Base(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.tmp = tempfile.mkdtemp(prefix="fooodie_jobs_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.images = os.path.join(self.tmp, "images")
        for p in (mock.patch.object(recipe_import, "IMAGES", self.images),
                  mock.patch.object(server.api, "UPLOADS", os.path.join(self.tmp, "uploads")),
                  mock.patch("ha.available", return_value=False),
                  mock.patch("traceback.print_exc"),
                  mock.patch.dict(os.environ, {"FOOODIE_NAS": "", "FOOODIE_PHONES": ""})):
            p.start()
            self.addCleanup(p.stop)

    def recipe(self, title="Dal", **extra):
        return db.save_recipe(dict({"title": title, "ingredients": ["200 g Linsen"], "steps": ["Kochen."]}, **extra))

    def job(self, url=None, text=None, auto=0, status="waiting"):
        return db.run("INSERT INTO imports (url, who, status, ts, auto, text) VALUES (?,?,?,?,?,?)", url, A, status, 1.0, auto, text)


class Options(Base):
    def test_options_become_environment(self):
        o = {"notify": ["%s=mobile_app_a" % A], "voters": [A, B], "days": 5, "pantry": True, "only_listed_users": False,
             "printer": "192.168.1.20"}
        with mock.patch("options.read", return_value=o), mock.patch.dict(os.environ, {}, clear=False), \
                mock.patch("os.path.isdir", return_value=True):
            server._options_load("x")
            self.assertEqual(os.environ["FOOODIE_DAYS"], "5")
            self.assertEqual(os.environ["FOOODIE_PANTRY"], "true")
            self.assertEqual(os.environ["FOOODIE_PHONES"], "%s=mobile_app_a" % A)
            self.assertEqual(os.environ["FOOODIE_PRINTER"], "192.168.1.20")       # the saved printer after a restart
        with mock.patch("options.read", return_value={}):
            server._options_load("x")          # nothing stored: nothing changes


class ImportWorker(Base):
    def run_worker(self, jobs, **patches):
        """Runs the worker until the queue is empty."""
        q = mock.Mock()
        q.get.side_effect = list(jobs) + [Stop()]
        with mock.patch.object(server.api, "import_queue", q):
            with self.assertRaises(Stop):
                server.api.import_worker()

    def test_link_text_files_and_errors(self):
        good = {"title": "Dal", "ingredients": ["200 g Linsen"], "steps": ["Kochen."], "image": jpeg(), "step_images": [None]}
        j1 = self.job(url="https://www.example.org/dal")
        j2 = self.job(text="Dal mit Linsen")
        j3 = self.job(text="@@FILES@@" + json.dumps([os.path.join(self.tmp, "x.jpg")]))
        j4 = self.job(url="https://www.example.org/kaputt")
        j5 = self.job(url="https://www.example.org/zu", status="done")
        with mock.patch("recipe_import.import_recipe", side_effect=[good, RuntimeError("Seite weg")]), \
                mock.patch("recipe_import.off_pasted", return_value=dict(good, image=None)), \
                mock.patch("recipe_import.off_files", return_value=dict(good, image=b"no picture", step_images=None)), \
                mock.patch("classify.trigger"), mock.patch("filters.trigger"):
            self.run_worker([j1, j2, j3, j4, j5, 999999])
        rows = {j["id"]: j for j in db.rows("SELECT * FROM imports")}
        self.assertEqual([rows[j]["status"] for j in (j1, j2, j3, j4, j5)], ["done", "done", "done", "error", "done"])
        self.assertEqual(rows[j4]["error"], "Seite weg")
        self.assertEqual(db.recipe(rows[j1]["recipe_id"])["status"], "preview")
        self.assertTrue(os.path.exists(os.path.join(self.images, "%d.jpg" % rows[j1]["recipe_id"])))
        self.assertFalse(db.recipe(rows[j3]["recipe_id"])["image"])          # unreadable picture: no picture

    def test_progress_in_the_language_of_the_request(self):
        import i18n
        seen = []

        def capture(url):
            seen.append((i18n.language(), recipe_import._('Starting browser …')))
            return {"title": "Dal", "ingredients": ["200 g Linsen"], "steps": ["Kochen."], "image": None}
        i18n.apply("en")
        self.addCleanup(i18n.apply, None)
        with mock.patch.object(server.api, "import_queue", mock.Mock()):
            j1 = server.api.import_trigger("https://www.example.org/en", A)
        i18n.apply(None)                       # the worker is another thread: no language of its own
        j2 = self.job(url="https://www.example.org/after-restart")
        with mock.patch("recipe_import.import_recipe", side_effect=capture), mock.patch("classify.trigger"), \
                mock.patch("filters.trigger"):
            self.run_worker([j1, j2])
        self.assertEqual(seen, [("en", "Starting browser …"), ("de", "Browser startet …")])
        self.assertEqual(server.api._import_language, {})

    def test_auto_import_replaces_mealie_entry_and_reports_failure(self):
        url = "https://www.example.org/mealie"
        old = self.recipe("Vorläufig", source=url, status="without_source", mealie_slug="dal", image=1)
        j1 = self.job(url=url, auto=1)
        good = {"title": "Dal", "ingredients": ["200 g Linsen"], "steps": ["Kochen."], "image": None}
        with mock.patch("recipe_import.import_recipe", return_value=good), mock.patch("classify.trigger"), mock.patch("filters.trigger"):
            self.run_worker([j1])
        r = db.recipe(old)
        self.assertEqual((r["title"], r["status"], r["mealie_slug"]), ("Dal", "ok", "dal"))
        # the new picture cannot be saved: the one it had is still there and still shown (review)
        again = self.recipe("Mit Bild", source=url + "3", status="without_source", mealie_slug="y", image=1)
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        files = [os.path.join(folder, "%d%s.jpg" % (again, x)) for x in ("", "_small")]
        for path in files:
            with open(path, "wb") as f:
                f.write(b"as before")
        with mock.patch("recipe_import.import_recipe", return_value=dict(good, image=b"broken")), \
                mock.patch("classify.trigger"), mock.patch("filters.trigger"), mock.patch.object(recipe_import, "IMAGES", folder), \
                mock.patch("recipe_import.image_save", side_effect=OSError("share gone")) as tried:
            self.run_worker([self.job(url=url + "3", auto=1)])
        tried.assert_called_once()
        for path in files:
            with open(path, "rb") as f:
                self.assertEqual(f.read(), b"as before")
        self.assertEqual(db.recipe(again)["image"], 1)
        # merged or deleted while it is saved: a recipe of its own, not an error (review)
        gone = self.recipe("Weg", source=url + "4", status="without_source", mealie_slug="z")

        def deleted(names, *_a, **_k):
            db.run("DELETE FROM recipes WHERE id=?", gone)
            return "de"
        with mock.patch("recipe_import.import_recipe", return_value=dict(good, title="Dal neu")), \
                mock.patch("classify.trigger"), mock.patch("filters.trigger"), mock.patch("brands.language_of", deleted):
            self.run_worker([self.job(url=url + "4", auto=1)])
        self.assertEqual(db.one("SELECT COUNT(*) n FROM recipes WHERE title='Dal neu'")["n"], 1)
        other = self.recipe("Andere", source=url + "2", status="without_source", mealie_slug="x")
        j2 = self.job(url=url + "2", auto=1)
        with mock.patch("recipe_import.import_recipe", side_effect=recipe_import.Locked("gesperrt")):
            self.run_worker([j2])
        self.assertEqual(db.recipe(other)["status"], "import_error")

    def test_waiting_jobs_from_the_database_and_cleanup(self):
        import queue
        folder = os.path.join(server.api.UPLOADS, "1_1")
        os.makedirs(folder)
        pathlib.Path(os.path.join(folder, "00.jpg")).write_bytes(b"x")
        self.job(text="@@FILES@@" + json.dumps([os.path.join(folder, "00.jpg")]), status="done")
        self.job(text="@@FILES@@kaputt", status="error")
        jid = self.job(url="https://www.example.org/a")
        with mock.patch("recipe_import.import_recipe", side_effect=RuntimeError("x" * 400)):
            self.run_worker([queue.Empty(), queue.Empty()])
        self.assertFalse(os.path.exists(folder))
        self.assertEqual(db.one("SELECT status FROM imports WHERE id=?", jid)["status"], "error")
        self.assertEqual(db.one("SELECT COUNT(*) n FROM imports WHERE text='@@FILES_GONE@@'")["n"], 2)

    def test_batch_report_when_all_are_done(self):
        rid = self.recipe("Fertig", source="https://www.example.org/ok")
        ok = self.job(url="https://www.example.org/ok", status="done")
        db.run("UPDATE imports SET recipe_id=? WHERE id=?", rid, ok)
        bad = self.job(url="https://www.example.org/bad", status="error")
        db.run("UPDATE imports SET error='weg' WHERE id=?", bad)
        server.api._batch["1"] = {"jobs": [ok, bad], "already": ["Alt"], "error": ["kein link"], "report": True}
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call_service") as cs:
            server.api._batch_check(ok)
        msg = cs.call_args[0][2]
        self.assertIn("Fertig", msg["message"])
        self.assertIn("weg", msg["message"])
        server.api._batch["2"] = {"jobs": [], "already": [], "error": [], "report": True}
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call_service", side_effect=RuntimeError()):
            server.api._batch_report("2")          # HA refuses: no crash
        server.api._batch_report("gibtsnicht")


class Notify(Base):
    def test_message_and_search_report(self):
        self.assertEqual(server.api.message([A], "T", "x"), [])
        with mock.patch.dict(os.environ, {"FOOODIE_PHONES": "%s=notify.a1,%s=a2,%s=b1" % (A, A, B)}), \
                mock.patch("ha.available", return_value=True), \
                mock.patch("ha.call_service", side_effect=[None, RuntimeError(), None]) as cs:
            self.assertEqual(server.api.message([A, B], "Titel", "Text", "thaw"), [A, B])
        self.assertEqual(cs.call_args[0][2]["data"]["tag"], "fooodie-thaw")
        server.api.search_report("T", "x")
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call_service", side_effect=RuntimeError()):
            server.api.search_report("T", "x")

    def test_open_shopping_list(self):
        self.assertEqual(server.api.open_shopping_list(), [])
        answer = {"service_response": {"todo.einkauf": {"items": [{"summary": "Milch"}, {"summary": "Brot"}]}}}
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.einkauf"}), mock.patch("ha.call_service", return_value=answer):
            self.assertEqual(server.api.open_shopping_list(), ["Milch", "Brot"])

    def test_ha_names_and_language_survive_errors(self):
        with mock.patch.dict(server._ha_names_cache, {"ts": 0}), mock.patch("ha.available", return_value=True), \
                mock.patch("ha.call", side_effect=OSError("HA not reachable")):
            server._ha_names()
        with mock.patch.dict(server._ha_names_cache, {"ts": 0}), mock.patch("ha.available", return_value=True), \
                mock.patch("ha.call", return_value={"internal_url": "http://ha.example:8123", "external_url": "https://x.example"}), \
                mock.patch.dict(os.environ, {"FOOODIE_HOSTS": "tablet.example"}):
            self.assertEqual(server._ha_names(), ("ha.example", "x.example", "tablet.example"))
            self.assertIn("https://x.example", server._allowed_origins())
        with mock.patch.dict(server.api._ha_language_cache, {"ts": 0}), mock.patch("ha.available", return_value=True), \
                mock.patch("ha.call", side_effect=RuntimeError()):
            self.assertIsNone(server.api._ha_language())

    def test_round_send_and_tick_off_without_list(self):
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", side_effect=RuntimeError()):
            server.api.round_send()
            self.assertIsNone(server.api.shopping_tick_off("milch"))

    def test_resort_and_barcode_name_errors(self):
        server.api._resort()            # no HA: the error is only printed
        with mock.patch("scanner.set_name", return_value={"old": "1", "new": "Milch"}), mock.patch("ha.available", return_value=True), \
                mock.patch.object(server.api, "open_shopping_list", side_effect=RuntimeError()), mock.patch("scanner.unknown", return_value=[]):
            self.assertEqual(server.api.barcode_name("1", "Milch")["text"], "Milch")

    def test_uploads_size(self):
        os.makedirs(os.path.join(server.api.UPLOADS, "a"))
        pathlib.Path(os.path.join(server.api.UPLOADS, "a", "f")).write_bytes(b"12345")
        self.assertEqual(server.api._uploads_size(), 5)
        with mock.patch("os.path.getsize", side_effect=OSError()):
            self.assertEqual(server.api._uploads_size(), 0)


class Pictures(Base):
    def test_pdf_images_catch_up(self):
        rid = self.recipe()
        os.makedirs(os.path.join(server.api.UPLOADS, "u1"), exist_ok=True)    # only files in the upload folder count (0.9.2)
        pdf = os.path.join(server.api.UPLOADS, "u1", "r.pdf")
        pathlib.Path(pdf).write_bytes(b"%PDF-1.4")
        picture = os.path.join(self.tmp, "p.jpg")
        pathlib.Path(picture).write_bytes(jpeg())
        j = self.job(text="@@FILES@@" + json.dumps([os.path.join(self.tmp, "gone.pdf"), pdf]), status="done")
        db.run("UPDATE imports SET recipe_id=? WHERE id=?", rid, j)

        def uploaded(_pdf):
            db.run("UPDATE recipes SET image=77 WHERE id=?", rid)
            return picture
        with mock.patch("read.pdf_image", uploaded):         # someone uploads one while the PDF is read: that one stays
            server.pdf_images_catch_up()
        self.assertEqual(db.recipe(rid)["image"], 77)
        db.run("UPDATE recipes SET image=0 WHERE id=?", rid)
        with mock.patch("read.pdf_image", return_value=picture):
            server.pdf_images_catch_up()
        self.assertEqual(db.recipe(rid)["image"], 1)
        db.run("UPDATE recipes SET image=0, picture_removed=1 WHERE id=?", rid)
        with mock.patch("read.pdf_image") as again:          # deleted by hand: the PDF is not even read again
            server.pdf_images_catch_up()
        again.assert_not_called()
        db.run("UPDATE recipes SET image=1, picture_removed=NULL WHERE id=?", rid)
        server.pdf_images_catch_up()             # has a picture now: nothing to do
        with mock.patch("db.rows", side_effect=RuntimeError()):
            server.pdf_images_catch_up()

    def test_small_step_images_fetched_again(self):
        rid, big = self.recipe(), self.recipe("Groß")
        os.makedirs(self.images)
        pathlib.Path(os.path.join(self.images, "%d_s0.jpg" % rid)).write_bytes(jpeg(100, 80))
        pathlib.Path(os.path.join(self.images, "%d_s1.jpg" % rid)).write_bytes(jpeg(100, 80))
        pathlib.Path(os.path.join(self.images, "%d_s0.jpg" % big)).write_bytes(jpeg(500, 300))
        os.makedirs(os.path.join(self.images, "%d_s2.jpg" % big))              # no picture file (a link, a folder): passed over
        db.run("UPDATE recipes SET step_images='[1]'")
        server.api._small_step_images_new()
        self.assertIsNone(steps(rid))
        self.assertEqual(steps(big), "[1]")
        db.run("UPDATE recipes SET step_images='[1]'")
        server.api._small_step_images_new()           # only once
        self.assertEqual(steps(rid), "[1]")
        os.remove(os.path.join(self.images, ".schrittbilder_large"))
        with mock.patch("glob.glob", side_effect=RuntimeError()):
            server.api._small_step_images_new()

    def test_step_images_catch_up(self):
        a = self.recipe("A", source="https://www.example.org/a", steps=["Eins.", "Zwei."])
        b = self.recipe("B", source="https://www.rewe.de/b")
        c = self.recipe("C", source="https://www.example.org/c")
        with mock.patch.object(server.api, "_small_step_images_new"), mock.patch("time.sleep", side_effect=sleeps(4)), \
                mock.patch("recipe_import.step_images_by_page", side_effect=[[jpeg(600, 400), None], RuntimeError("weg")]):
            with self.assertRaises(Stop):
                server.api.step_images_catch_up()
        self.assertEqual(steps(b), "[]")
        self.assertTrue(json.loads(steps(a))[0])
        self.assertEqual(steps(c), "[]")
        with mock.patch.object(server.api, "_small_step_images_new"), mock.patch("time.sleep", side_effect=sleeps(2)), \
                mock.patch("db.one", side_effect=RuntimeError()):
            with self.assertRaises(Stop):
                server.api.step_images_catch_up()

    def test_groups_catch_up(self):
        ingr = ["200 g Mehl", "1 Ei", "100 ml Milch", "1 Prise Salz"]
        a = self.recipe("A", source="https://www.example.org/a", ingredients=ingr)
        b = self.recipe("B", source="https://www.example.org/b", ingredients=ingr[:2])
        c = self.recipe("C", source="https://www.example.org/c", ingredients=ingr)
        upper = self.recipe("D", ingredients=["## HEFETEIG", "200 g Mehl"], source="https://www.example.net/d")
        db.run("UPDATE recipes SET groups_checked=1 WHERE id=?", upper)
        grouped = ["## Teig"] + ingr
        with mock.patch("time.sleep", side_effect=sleeps(4)), mock.patch.object(server.api, "HEADINGS_SITE_GAP", 0), \
                mock.patch("recipe_import.groups_by_page", side_effect=[grouped, RuntimeError("weg")]):
            with self.assertRaises(Stop):
                server.api.groups_catch_up()
        self.assertEqual(db.recipe(upper)["ingredients"], ["## HEFETEIG", "200 g Mehl"])       # never just removed
        self.assertEqual(db.recipe(a)["ingredients"], grouped)
        self.assertEqual(db.recipe(b)["ingredients"], ingr[:2])
        self.assertEqual(db.recipe(c)["ingredients"], ingr)
        with mock.patch("time.sleep", side_effect=sleeps(1)), mock.patch("db.one", side_effect=RuntimeError()):
            with self.assertRaises(Stop):
                server.api.groups_catch_up()

    def test_groups_fetched_once_more_where_none_were_found(self):
        # before 0.9.3.4 lines behind a box (“▢ 250 ml Rotwein”) were not read: such recipes are fetched once more
        ingr = ["250 ml Rotwein", "1 Lorbeerblatt", "1 kg Rinderbraten", "400 ml Rinderfond"]
        none = self.recipe("Sauerbraten", source="https://www.example.org/s", ingredients=ingr)
        kept = self.recipe("Gulasch", source="https://www.example.org/g", ingredients=["## Teig"] + ingr)
        db.run("UPDATE recipes SET groups_checked=2")
        grouped = ["## Marinade"] + ingr[:2] + ["## Braten"] + ingr[2:]
        with mock.patch("time.sleep", side_effect=sleeps(2)), \
                mock.patch("recipe_import.groups_by_page", side_effect=[grouped]) as fetch:
            with self.assertRaises(Stop):
                server.api.groups_catch_up()
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(db.recipe(none)["ingredients"], grouped)
        self.assertEqual(db.one("SELECT groups_checked FROM recipes WHERE id=?", none)["groups_checked"], 3)
        self.assertEqual(db.one("SELECT groups_checked FROM recipes WHERE id=?", kept)["groups_checked"], 2)

    def test_headings_never_push_lines_of_the_recipe_out(self):
        # with the page's headings more than 200 lines: the recipe stays as it is instead of losing its last lines
        ingr = ["%d g Zutat %d" % (i, i) for i in range(1, 200)]
        r = self.recipe("Viel", source="https://www.example.org/v", ingredients=ingr)
        grouped = ["## Teig"] + ingr[:100] + ["## Belag"] + ingr[100:]
        with mock.patch("time.sleep", side_effect=sleeps(2)), \
                mock.patch("recipe_import.groups_by_page", side_effect=[grouped]):
            with self.assertRaises(Stop):
                server.api.groups_catch_up()
        self.assertEqual(db.recipe(r)["ingredients"], ingr)
        self.assertEqual(db.one("SELECT groups_checked FROM recipes WHERE id=?", r)["groups_checked"], 3)


class HeadingsOnly(Base):
    """The recipes fetched once more after the update: only headings are added, slowly, and the old list can come back."""
    INGR = ["250 ml Rotwein", "1 Lorbeerblatt", "1 kg Rinderbraten", "400 ml Rinderfond"]
    PAGE = ["## Marinade", "250 ml Rotwein", "1 Lorbeerblatt", "## Braten", "1 kg Rinderbraten", "400 ml Rinderfond"]
    GROUPED = ["## Marinade", *INGR[:2], "## Braten", *INGR[2:]]

    passed = 0.0                                                     # seconds of the runs before (a restart)

    def run_(self, n, pages=None, checked=2, **more):
        """The loop with n sleeps; the pages come through the real groups_by_page. -> (addresses asked, sleeps)"""
        if checked:
            db.run("UPDATE recipes SET groups_checked=?", checked)
        sleep, clock, calls = sleeps(n), [1000.0], []

        def slept(s):
            clock[0] += s
            calls.append(s)
            return sleep(s)
        with mock.patch("time.sleep", side_effect=slept), mock.patch("time.monotonic", side_effect=lambda: clock[0]), \
                mock.patch("time.time", side_effect=lambda: 1.8e9 + self.passed + clock[0]), \
                mock.patch.object(server.api, "_imports_busy", return_value=False), mock.patch("ai.question_json") as asked, \
                mock.patch("recipe_import.page_load", side_effect=pages or (lambda *a, **k: {"page": {"ingredients": self.PAGE}})) as load:
            with self.assertRaises((Stop, KeyboardInterrupt)):       # (the latter: the app is stopped)
                server.api.groups_catch_up()
        self.passed += clock[0]
        asked.assert_not_called()                                    # no AI at all
        return [c.args[0] for c in load.call_args_list], calls

    def row(self, rid):
        r = db.one("SELECT * FROM recipes WHERE id=?", rid)
        return {k: v for k, v in r.items() if k not in ("groups_checked", "groups_tried", "ingredients", "ingredients_before")}, json.loads(r["ingredients"])

    def test_nothing_changed_by_hand_is_overwritten(self):
        own = {"title": "Omas Braten", "servings": 7, "minutes": 90, "steps": ["Mein eigener Schritt."], "source": "https://www.example.org/s"}
        lines = {"plain": self.INGR, "amount": ["500 ml Rotwein", *self.INGR[1:]], "more": [*self.INGR, "1 Prise Zimt"], "less": self.INGR[:-1] + ["Salz"],
                 "order": self.INGR[::-1], "heading": ["## Mein Teil", *self.INGR], "note": [self.INGR[0] + " (trocken)", *self.INGR[1:]]}
        ids = {k: self.recipe(ingredients=v, **own) for k, v in lines.items()}
        db.run("UPDATE recipes SET image=5, step_images='[1]', kind='main', classification='manual'")
        before = {k: self.row(i) for k, i in ids.items()}
        self.run_(40)
        for k, i in ids.items():
            with self.subTest(k):
                self.assertEqual(self.row(i)[0], before[k][0])       # title, amounts, steps, pictures, …: not one is written
                self.assertEqual(self.row(i)[1], self.GROUPED if k == "plain" else lines[k])
                self.assertEqual(db.recipe(i)["headings_undo"], k == "plain")

    def test_the_list_as_it_was_comes_back_and_stays(self):
        rid = self.recipe(ingredients=self.INGR, source="https://www.example.org/s")
        self.run_(4)
        me = mock.Mock(safe_who=A)
        r = server.api.route(me, "POST", "/recipe/%d/headings_undo" % rid, {}, {"who": A})
        self.assertEqual((r["ingredients"], r["headings_undo"]), (self.INGR, False))
        self.assertEqual(self.run_(3, checked=None)[0], [])          # not fetched again
        with self.assertRaises(plan.Error):
            server.api.route(me, "POST", "/recipe/%d/headings_undo" % rid, {}, {"who": A})
        self.assertFalse(db.headings_undo(4711))

    def test_changed_by_hand_afterwards_nothing_is_undone(self):
        rid = self.recipe(ingredients=self.INGR, source="https://www.example.org/s")
        self.run_(4)
        server.api.route(mock.Mock(safe_who=A), "POST", "/recipe/%d/edit" % rid, {}, {"who": A, "ingredients": [*self.GROUPED, "1 Prise Zimt"]})
        self.assertFalse(db.recipe(rid)["headings_undo"])
        self.assertFalse(db.headings_undo(rid))
        self.assertEqual(self.row(rid)[1][-1], "1 Prise Zimt")

    def test_headings_written_by_hand_afterwards_stay(self):
        rid = self.recipe(ingredients=self.INGR, source="https://www.example.org/s")
        self.run_(4)
        me, edit = mock.Mock(safe_who=A), "/recipe/%d/edit" % rid
        self.assertTrue(server.api.route(me, "POST", edit, {}, {"who": A, "title": "Neuer Name"})["headings_undo"])
        own = ["## Meine Beize", *self.GROUPED[1:]]
        self.assertFalse(server.api.route(me, "POST", edit, {}, {"who": A, "ingredients": own})["headings_undo"])
        self.assertFalse(db.headings_undo(rid))
        self.assertEqual(self.row(rid)[1], own)

    def test_saved_by_hand_while_the_page_loads(self):
        rid = self.recipe(ingredients=self.INGR, source="https://a.example/1")
        for answer in (RuntimeError("away"), None):
            def page(*_a, answer=answer, **_k):
                db.run("UPDATE recipes SET groups_checked=3")
                if answer:
                    raise answer
                return {"page": {"ingredients": self.PAGE}}
            with self.subTest(answer):
                db.run("UPDATE recipes SET groups_tried=NULL")
                self.assertEqual(len(self.run_(40, pages=page)[0]), 1)
                self.assertEqual((self.row(rid)[1], db.one("SELECT groups_checked c FROM recipes")["c"]), (self.INGR, 3))

    def test_a_restart_after_a_save_does_not_ask_the_page_again(self):
        for _i in range(2):
            self.recipe(ingredients=self.INGR, source="https://a.example/1")

        def page(*_a, **_k):
            db.run("UPDATE recipes SET groups_checked=3 WHERE id=(SELECT MIN(id) FROM recipes)")      # saved by hand meanwhile
            raise KeyboardInterrupt                                                                  # and the app is stopped
        self.assertEqual([len(self.run_(3, checked=c, pages=page)[0]) for c in (2, None)], [1, 0])

    def test_restarts_do_not_use_up_the_tries(self):
        self.recipe(ingredients=self.INGR, source="https://a.example/1")
        away = {"pages": lambda *a, **k: (_ for _ in ()).throw(RuntimeError("away"))}
        self.assertEqual([len(self.run_(3, checked=c, **away)[0]) for c in (2, None, None, None)], [1, 0, 0, 0])
        self.assertEqual(len(self.run_(120, checked=None, **away)[0]), 2)

    def test_a_pause_per_site_other_sites_meanwhile(self):
        for u in ("https://www.a.example/1", "https://a.example/2", "https://b.example/1"):
            self.recipe(ingredients=self.INGR, source=u)
        asked, sleep = self.run_(5)
        self.assertEqual(asked, ["https://www.a.example/1", "https://b.example/1", "https://a.example/2"])
        self.assertEqual(sleep[:6], [120, 5, 5, 50, 5, 3600])       # then the loop's own error pause

    def test_a_page_that_is_away_is_tried_three_times_a_day_apart(self):
        rid = self.recipe(ingredients=self.INGR, source="https://a.example/1")
        with mock.patch("builtins.print") as out:
            asked, sleep = self.run_(120, pages=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("away")))
        self.assertEqual(len(asked), 3)
        self.assertGreater(sum(sleep), 2 * 24 * 3600)
        out.assert_not_called()                                      # skipped without a message
        self.assertEqual((self.row(rid)[1], db.one("SELECT groups_checked c FROM recipes")["c"]), (self.INGR, 3))

    def test_recipes_of_the_same_page_share_its_tries(self):
        for _i in range(2):
            self.recipe(ingredients=self.INGR, source="https://a.example/1")
        self.assertEqual(len(self.run_(200, pages=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("away")))[0]), 3)
        self.assertEqual({r["groups_checked"] for r in db.rows("SELECT groups_checked FROM recipes")}, {3})
        self.assertEqual(len(self.run_(80, pages=lambda *a, **k: (_ for _ in ()).throw(recipe_import.Locked("x")))[0]), 1)
        self.assertEqual(len(self.run_(40)[0]), 2)                   # an answer is asked for again: each recipe has its own list
        self.assertEqual({tuple(json.loads(r["ingredients"])) for r in db.rows("SELECT ingredients FROM recipes")}, {tuple(self.GROUPED)})

    def test_stopped_while_the_page_loads(self):
        # the try is noted before the page is asked for: restarts in the middle never ask more often
        for _i in range(2):
            self.recipe(ingredients=self.INGR, source="https://a.example/1")
        stop = {"pages": mock.Mock(side_effect=KeyboardInterrupt)}
        self.assertEqual([len(self.run_(3, checked=c, **stop)[0]) for c in (2, None, None)], [1, 0, 0])
        for _day in range(4):
            self.passed += 24 * 3600
            self.run_(3, checked=None, **stop)
        self.assertEqual(stop["pages"].call_count, 3)                # for both recipes of the page

    def test_an_undo_never_comes_between_the_parts_of_an_edit(self):
        rid = self.recipe(ingredients=self.INGR, source="https://www.example.org/s")
        self.run_(4)
        own, real, undone = ["## Meine Beize", *self.GROUPED[1:]], db.recipe, []

        def slow(r, **k):
            t = threading.Thread(target=lambda: undone.append(db.headings_undo(rid)))
            t.start()
            t.join(0.3)
            self.addCleanup(t.join)
            return real(r, **k)
        with mock.patch("db.save_recipe", side_effect=lambda d, i, _save=db.save_recipe: (_save(d, i), slow(i))[0]):
            server.api.route(mock.Mock(safe_who=A), "POST", "/recipe/%d/edit" % rid, {}, {"who": A, "ingredients": own})
        self.doCleanups()
        self.assertEqual((undone, self.row(rid)[1]), ([False], own))

    def test_an_unforeseen_error_and_a_site_that_wants_no_visits(self):
        self.recipe(ingredients=self.INGR, source="https://a.example/1")
        self.assertEqual(len(self.run_(80, pages=lambda *a, **k: {}[1])[0]), 3)
        self.assertEqual(len(self.run_(80, pages=lambda *a, **k: (_ for _ in ()).throw(recipe_import.Locked("x")))[0]), 1)

    def test_headings_in_capitals_are_replaced_never_removed(self):
        capital = ["## MARINADE", *self.INGR[:2], "## BRATEN", *self.INGR[2:]]
        rid = self.recipe(ingredients=capital, source="https://a.example/1")
        own = self.recipe(ingredients=["## Eigenes", *self.INGR], source="https://b.example/1")
        self.run_(4, checked=1)
        self.assertEqual(self.row(rid)[1], self.GROUPED)
        self.assertEqual(self.row(own)[1][0], "## Eigenes")
        self.assertTrue(db.headings_undo(rid))
        self.assertEqual(self.row(rid)[1], capital)
        pages = [RuntimeError("away"), {"page": {"ingredients": self.PAGE}}]                      # away once: still replaced later

        def page(*_a, **_k):
            if isinstance(pages[0], dict):
                return pages[0]
            raise pages.pop(0)
        db.run("DELETE FROM recipes WHERE id=?", own)
        self.run_(60, checked=1, pages=page)
        self.assertEqual(self.row(rid)[1], self.GROUPED)


class Nas(Base):
    def test_moves_pictures_and_keeps_seven_backups(self):
        nas = os.path.join(self.tmp, "nas")
        os.makedirs(os.path.join(nas, "backup"))
        for i in range(9):
            open(os.path.join(nas, "backup", "fooodie-2026-01-0%d.db" % (i + 1)), "w").close()
        os.makedirs(self.images)
        pathlib.Path(os.path.join(self.images, "1.jpg")).write_bytes(jpeg())
        dbfile = os.path.join(self.tmp, "f.db")
        db.reconnect(dbfile)
        self.recipe()
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas, "FOOODIE_NAS_MODE": "always"}), \
                mock.patch("time.sleep", side_effect=sleeps(1)):       # one after the picture
            with self.assertRaises(Stop):
                server.nas_care()
            state = server.api.db_state()
        db.reconnect(":memory:")
        self.assertTrue(os.path.exists(os.path.join(nas, "images", "1.jpg")))
        self.assertEqual(len(os.listdir(os.path.join(nas, "backup"))), 7)
        self.assertTrue(state["nas"])
        self.assertTrue(state["last_backup"].startswith("fooodie-"))
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch("os.makedirs", side_effect=OSError()), \
                mock.patch("time.sleep", side_effect=sleeps(0)):
            with self.assertRaises(Stop):
                server.nas_care()


    def test_the_same_folder_spelled_another_way_is_not_emptied(self):
        # review: “/share/images/” and “/share/images” – every picture was written onto itself and then removed
        nas = os.path.join(self.tmp, "nas")
        folder = os.path.join(nas, "images")
        os.makedirs(folder)
        picture = pathlib.Path(folder, "5.jpg")
        picture.write_bytes(jpeg())
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas, "FOOODIE_NAS_MODE": "always"}), \
                mock.patch.object(server.recipe_import, "IMAGES", folder + "/"), mock.patch.object(server, "_backup"), \
                mock.patch("time.sleep", side_effect=sleeps(1)), self.assertRaises(Stop):
            server.nas_care()
        self.assertTrue(picture.exists())


class Start(Base):
    def test_main_starts_everything(self):
        self.job(url="https://www.example.org/x", status="running")
        waiting = self.job(url="https://www.example.org/y")
        started = []
        with mock.patch("threading.Thread") as th, mock.patch.object(server, "Server") as srv, \
                mock.patch("ha.available", return_value=True), mock.patch("settings.value", return_value="on"), \
                mock.patch("classify.rules_catch_up"), mock.patch("classify.recheck"), mock.patch("pantry.setup"), \
                mock.patch("ai.own_lock_cleanup"), mock.patch.object(server.api, "import_queue") as q, \
                mock.patch("signal.signal"), mock.patch("os._exit") as end:
            th.side_effect = lambda target=None, **kw: started.append(target) or mock.Mock()
            server.run()
        srv.return_value.serve.assert_called_once()
        end.assert_called_once_with(0)
        q.put.assert_called_once_with(waiting)
        self.assertIn(server.api.import_worker, started)
        self.assertIn(server._assist_refresh, started)
        self.assertEqual(db.one("SELECT status FROM imports WHERE status='error'")["status"], "error")
        import recipe_search
        with mock.patch.object(server.api, "import_trigger", return_value=7):
            self.assertEqual(recipe_search.import_recipe("https://www.example.org/z", A), 7)

    def test_assist_refresh(self):
        with mock.patch("assist.setup") as s:
            server._assist_refresh()
        s.assert_called_once_with(True, ai=False)
        with mock.patch("assist.setup", side_effect=RuntimeError()):
            server._assist_refresh()


if __name__ == "__main__":
    unittest.main()
