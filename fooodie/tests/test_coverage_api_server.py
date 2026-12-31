# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Remaining paths of api.py and server.py: shopping list and scanner without HA list, TV round without TV switch,
upload paths, notifications, caches, import worker corners, filters, admin routes, and the HTTP transport's error cases.
Home Assistant, the AI, printers and the network are mocked – nothing leaves the machine."""
import json
import os
import pathlib
import queue
import shutil
import signal
import socketserver
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

import ai
import api
import db
import ha
import keys
import plan
from i18n import _
import recipe_import
import server
import shopping

NAMES = os.environ["FOOODIE_VOTERS"]
A, B = NAMES.split(",")[:2]


class Stop(Exception):
    """Ends an endless background loop in a test."""


def sleeps(n):
    """time.sleep replacement: lets the loop run n times, then stops it (the calls are kept in .calls)."""
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        if len(calls) > n:
            raise Stop()
    sleep.calls = calls
    return sleep


def write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def jpeg(width=40, height=30):
    import io

    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (width, height), (90, 160, 60)).save(b, "JPEG")
    return b.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        keys.forget()
        self.tmp = tempfile.mkdtemp(prefix="fooodie_cov_api_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.images = os.path.join(self.tmp, "images")
        env = {"FOOODIE_VOTERS": NAMES, "ADMINS": A, "FOOODIE_ONLY_LISTED_USERS": "false", "FOOODIE_READ_ONLY": "",
               "FOOODIE_NAS": "", "FOOODIE_PHONES": "", "FOOODIE_LIST": "", "FOOODIE_TV_CAST": "", "FOOODIE_TV_ON": "",
               "FOOODIE_PRINTER": ""}
        for p in (mock.patch.object(recipe_import, "IMAGES", self.images),
                  mock.patch.object(api, "UPLOADS", os.path.join(self.tmp, "uploads")),
                  mock.patch("ha.available", return_value=False),
                  mock.patch("traceback.print_exc"),
                  mock.patch.dict(os.environ, env)):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(api._round.update, active=False, date=None, recipe_id=None)

    def recipe(self, title="Dal", **extra):
        return db.save_recipe(dict({"title": title, "ingredients": ["200 g Linsen"], "steps": ["Kochen."]}, **extra))

    def job(self, url=None, text=None, auto=0, status="waiting"):
        return db.run("INSERT INTO imports (url, who, status, ts, auto, text) VALUES (?,?,?,?,?,?)", url, A, status, 1.0, auto, text)


# ---------------------------------------------------------------- api.py: shopping list, previews, scanner
class ShoppingAndScanner(Base):
    def test_fill_without_list_entity(self):
        with mock.patch("ha.available", return_value=True), self.assertRaises(plan.Error):
            api.shopping_fill()

    def test_preview_keeps_only_the_last_twenty(self):
        self.addCleanup(api._previews.clear)
        api._previews.clear()
        for i in range(21):
            api._previews["old%02d" % i] = {"done": True}
        with mock.patch("runtime.spawn") as spawn:
            jid = api.preview_start(None, 3, None)
        spawn.assert_called_once()
        self.assertEqual(len(api._previews), 20)
        self.assertNotIn("old00", api._previews)
        self.assertNotIn("old01", api._previews)
        self.assertIn(jid, api._previews)

    def test_preview_reports_the_error(self):
        self.addCleanup(api._previews.clear)
        for error, expected in ((plan.Error("No valid start date"), "No valid start date"),
                                (ValueError("day is out of range for month"), "day is out of range for month"),
                                (KeyError("days"), "'days'")):            # unforeseen: in the log, its text for the card
            with self.subTest(error=error):
                with mock.patch("runtime.spawn") as spawn:
                    jid = api.preview_start("2026-12-07", 3, None)
                with mock.patch("shopping.compute", side_effect=error):
                    spawn.call_args[0][0]()
                j = api._previews[jid]
                self.assertEqual((j["error"], j["progress"], j["done"], j["result"]), (expected, 100, True, None))

    def test_preview_error_without_text_keeps_the_general_message(self):
        self.addCleanup(api._previews.clear)
        with mock.patch("runtime.spawn") as spawn:
            jid = api.preview_start(None, 3, None)
        with mock.patch("shopping.compute", side_effect=ValueError()):
            spawn.call_args[0][0]()
        self.assertTrue(api._previews[jid]["error"])
        self.assertTrue(api._previews[jid]["done"])

    def scan(self, pantry, available=True):
        info = {"text": "Milch", "ingredient": "milch", "known": True}
        with mock.patch("scanner.valid_code", return_value="4000000000001"), mock.patch("scanner.duplicate", return_value=False), \
                mock.patch("scanner.detect", return_value=dict(info)), mock.patch("scanner.off_pantry", return_value=pantry), \
                mock.patch("ha.available", return_value=available), mock.patch("ha.add_shopping_item") as add, \
                mock.patch("builtins.print"):
            res = api.barcode_scan("4000000000001")
        add.assert_not_called()
        return res

    def test_scan_with_ha_but_no_list_and_from_the_pantry(self):
        res = self.scan(pantry=True)
        self.assertFalse(res["on_list"])
        self.assertFalse(res["already_on_it"])
        self.assertEqual(res["message"].split(" · ")[0], "Milch")
        self.assertEqual(len(res["message"].split(" · ")), 2)       # “1× taken out of the pantry”

    def test_a_scan_that_failed_can_be_made_again(self):
        milk = "4000000000001"
        info = {"known": True, "text": "Milch", "ingredient": "milch"}
        there = {"service_response": {"todo.einkauf": {"items": []}}}
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.einkauf"}), \
                mock.patch("ha.available", return_value=True), \
                mock.patch("scanner.detect", side_effect=lambda *_a: dict(info)), \
                mock.patch("scanner.off_pantry", return_value="Milch") as off, \
                mock.patch("ha.add_shopping_item") as add, mock.patch("runtime.spawn"):
            with mock.patch("scanner.detect", side_effect=OSError("locked")), self.assertRaises(OSError):
                api.barcode_scan(milk)
            with mock.patch("ha.call_service", return_value={}), self.assertRaises(plan.Unavailable):
                api.barcode_scan(milk)
            off.assert_not_called()                                                      # nothing taken out yet
            with mock.patch("ha.call_service", return_value=there):
                r = api.barcode_scan(milk)                                               # at once: no “duplicate”
        self.assertEqual((r["on_list"], r["pantry"]), (True, "Milch"))
        add.assert_called_once_with("todo.einkauf", "Milch")
        off.assert_called_once_with(milk, "milch")

    def test_barcode_name_without_ha(self):
        with mock.patch("scanner.set_name", return_value="Milch"), \
                mock.patch("scanner.unknown", return_value=[]), mock.patch.object(api, "open_shopping_list") as osl:
            self.assertEqual(api.barcode_name("4000000000001", "Milch"), {"ok": True, "text": "Milch", "unknown": []})
        osl.assert_not_called()

    def test_barcode_name_renames_on_the_own_list(self):
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": ha.EINKAUFSLISTE}), mock.patch("ha.available", return_value=True), \
                mock.patch("scanner.set_name", return_value="Milch"), mock.patch("scanner.text_of", return_value="Milch"), \
                mock.patch("scanner.unknown", return_value=[]), \
                mock.patch.object(api, "open_shopping_list",
                                  return_value=["Unknown item (EAN 4000000000001)", "Brot"]), \
                mock.patch("ha.shopping_rename") as rename, mock.patch("ha.shopping_list_new") as new:
            api.barcode_name("4000000000001", "Milch")
        rename.assert_called_once_with(ha.EINKAUFSLISTE, "Unknown item (EAN 4000000000001)", "Milch", False)
        new.assert_not_called()

    def test_barcode_name_not_on_the_list(self):
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.einkauf"}), mock.patch("ha.available", return_value=True), \
                mock.patch("scanner.set_name", return_value="Milch"), \
                mock.patch("scanner.unknown", return_value=[]), mock.patch.object(api, "open_shopping_list", return_value=["Brot"]), \
                mock.patch("ha.shopping_rename") as rename, mock.patch("ha.shopping_list_new") as new:
            self.assertEqual(api.barcode_name("4000000000001", "Milch")["text"], "Milch")
        rename.assert_not_called()
        new.assert_not_called()

    def test_open_shopping_list_of_the_own_integration(self):
        answer = {"service_response": {"items": [{"name": "Milch"}, {"name": ""}, {"name": "Brot"}]}}
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": ha.EINKAUFSLISTE}), \
                mock.patch("ha.call_service", return_value=answer):
            self.assertEqual(api.open_shopping_list(), ["Milch", "Brot"])


# ---------------------------------------------------------------- api.py: TV round, notifications, caches
class RoundAndNotify(Base):
    def test_round_send_without_ha_only_counts(self):
        before = api._round["state"]
        with mock.patch("ha.call") as call:
            api.round_send()
        self.assertEqual(api._round["state"], before + 1)
        call.assert_not_called()

    def test_round_start_without_tv_switch_and_end_without_cast(self):
        with mock.patch.dict(os.environ, {"FOOODIE_TV_CAST": "media_player.tv"}), mock.patch("ha.available", return_value=True), \
                mock.patch("ha.call"), mock.patch("ha.call_service") as cs, mock.patch("time.sleep") as sl:
            res = api.round_start(A, days=3)
        self.assertTrue(res["active"])
        self.assertEqual(res["days"], 3)
        sl.assert_not_called()
        self.assertEqual(cs.call_count, 1)
        self.assertEqual(cs.call_args[0][:2], ("cast", "show_lovelace_view"))
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call"), mock.patch("ha.call_service") as cs:
            res = api.round_end(A)
        self.assertFalse(res["active"])
        cs.assert_not_called()

    def test_phones_skip_empty_service(self):
        with mock.patch.dict(os.environ, {"FOOODIE_PHONES": "%s=,%s=notify.b1, =x" % (A, B)}):
            self.assertEqual(api._phones(), {B: ["b1"]})

    def test_poll_send_without_ha(self):
        poll = {"start": "2026-12-10", "end_date": "2026-12-16", "dishes": 3}
        with mock.patch("plan.poll_create", return_value=dict(poll)) as pc, mock.patch("ha.call_service") as cs:
            res = api.poll_send(A, "2026-12-10", 7)
        pc.assert_called_once()
        cs.assert_not_called()
        self.assertEqual(res["notified"], [])

    def test_a_tap_on_the_poll_notification_opens_the_vote(self):
        poll = {"start": "2026-12-10", "end_date": "2026-12-16", "dishes": 3}
        with mock.patch("plan.poll_create", return_value=poll), mock.patch("ha.available", return_value=True), \
                mock.patch.object(plan, "voters", return_value=[A, B]), \
                mock.patch.object(api, "_phones", return_value={B: ["b1"]}), mock.patch("ha.call_service") as cs:
            api.poll_send(A, "2026-12-10", 7)
        data = cs.call_args[0][2]["data"]
        self.assertEqual({data["url"], data["clickAction"]}, {api.POLL_PATH + "?fooodie=vote"})

    def test_ha_language_from_cache(self):
        with mock.patch.dict(api._ha_language_cache, {"ts": time.time(), "value": "fr"}), mock.patch("ha.call") as call:
            self.assertEqual(api._ha_language(), "fr")
        call.assert_not_called()

    def test_printers_from_cache(self):
        found = [{"address": "192.168.1.20"}]
        with mock.patch.dict(api._FOUND, {"ts": time.time(), "printers": found}), mock.patch("printer.find") as find:
            res = api._find_printers()
        find.assert_not_called()
        self.assertEqual(res, found)
        self.assertIsNot(res, found)


# ---------------------------------------------------------------- api.py: uploads, batch import
class UploadsAndBatch(Base):
    def test_upload_paths_odd_content(self):
        self.assertEqual(api.upload_paths(api.MARKER + json.dumps({"a": 1})), [])
        good = os.path.join(api.UPLOADS, "1_1", "00.jpg")
        with mock.patch("os.path.relpath", side_effect=ValueError("another drive")):
            self.assertEqual(api.upload_paths(api.MARKER + json.dumps([good])), [])

    def test_batch_report_with_vanished_job(self):
        rid = self.recipe("Fertig", source="https://www.example.org/ok")
        ok = self.job(url="https://www.example.org/ok", status="done")
        db.run("UPDATE imports SET recipe_id=? WHERE id=?", rid, ok)
        api._batch["cov1"] = {"jobs": [ok, 98765], "already": [], "error": [], "report": True}
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call_service") as cs:
            api._batch_report("cov1")
        msg = cs.call_args[0][2]
        self.assertEqual(msg["message"], "- Fertig")
        self.assertNotIn("cov1", api._batch)

    def test_batch_check_waits_for_open_jobs(self):
        done = self.job(url="https://www.example.org/a", status="done")
        waiting = self.job(url="https://www.example.org/b")
        other = self.job(url="https://www.example.org/c", status="done")
        api._batch["covA"] = {"jobs": [done, waiting], "already": [], "error": [], "report": True}
        api._batch["covB"] = {"jobs": [other], "already": [], "error": [], "report": True}
        self.addCleanup(api._batch.pop, "covA", None)
        self.addCleanup(api._batch.pop, "covB", None)
        with mock.patch.object(api, "_batch_report") as rep:
            api._batch_check(done)
        rep.assert_not_called()          # covA still has a waiting job, covB does not contain it
        self.assertIn("covA", api._batch)

    def test_uploads_cleanup_survives_errors(self):
        j = self.job(text=api.MARKER + "[]", status="done")
        with mock.patch.object(api, "upload_paths", side_effect=RuntimeError("kaputt")):
            api._uploads_cleanup()
        self.assertEqual(db.one("SELECT text FROM imports WHERE id=?", j)["text"], "@@FILES_GONE@@")
        with mock.patch("db.rows", side_effect=RuntimeError("db weg")), mock.patch("traceback.print_exc") as pe:
            api._uploads_cleanup()
        pe.assert_called_once()


# ---------------------------------------------------------------- api.py: background jobs and imports
class Jobs(Base):
    def test_small_step_images_nothing_small(self):
        with mock.patch("builtins.print") as pr:
            api._small_step_images_new()
        pr.assert_not_called()
        self.assertTrue(os.path.exists(os.path.join(self.images, ".schrittbilder_large")))

    def test_step_images_wait_for_imports(self):
        rid = self.recipe(source="https://www.example.org/a", steps=["Eins.", "Zwei."])
        with mock.patch.object(api, "_imports_busy", side_effect=[True, False]), mock.patch("time.sleep") as sl, \
                mock.patch("recipe_import.step_images_by_page", return_value=[None, None]):
            self.assertEqual(api.step_images_once(), 5)
        sl.assert_called_once_with(15)
        self.assertEqual(db.one("SELECT step_images FROM recipes WHERE id=?", rid)["step_images"], "[]")

    def test_groups_wait_for_imports(self):
        ingr = ["200 g Mehl", "1 Ei", "100 ml Milch", "1 Prise Salz"]
        rid = self.recipe("A", source="https://www.example.org/a", ingredients=ingr)
        sleep = sleeps(3)
        with mock.patch("time.sleep", side_effect=sleep), mock.patch.object(api, "_imports_busy", side_effect=[True, False]), \
                mock.patch("recipe_import.groups_by_page", return_value=ingr):
            with self.assertRaises(Stop):
                api.groups_catch_up()
        self.assertEqual(sleep.calls[:4], [120, 15, 5, 3600])     # then the loop's own error pause
        self.assertEqual(db.one("SELECT groups_checked FROM recipes WHERE id=?", rid)["groups_checked"], 3)

    def test_import_next_skips_vanished_jobs(self):
        q = queue.Queue()
        q.put(424242)
        with mock.patch.object(api, "import_queue", q):
            self.assertFalse(api.import_next())
        self.assertTrue(q.empty())

    def test_import_unforeseen_error_marks_the_job(self):
        j = self.job(url="https://a.example/dal")
        with mock.patch.object(api, "_import_job", side_effect=KeyError("title")):
            self.assertTrue(api.import_run(j))
        row = db.one("SELECT status, error FROM imports WHERE id=?", j)
        self.assertEqual((row["status"], row["error"]), ("error", "'title'"))
        self.assertNotIn(j, api._state)

    def test_import_reports_progress_and_waiting_for_the_ai(self):
        j = self.job(url="https://a.example/dal")
        seen = []

        def job(jid, row):
            recipe_import.report(40, "Reading")
            seen.append(api._state[jid])
            ai.on__wait()
            seen.append(api._state[jid])
            raise KeyError("title")
        with mock.patch.object(api, "_import_job", side_effect=job):
            api.import_run(j)
        self.assertEqual(seen, [(40, "Reading"), (40, _("Waiting for the AI (currently busy) …"))])

    def test_import_without_ingredient_list_keeps_classification(self):
        real = db.save_recipe

        def save(d, rid=None):
            new = real(d, rid)
            db.run("UPDATE recipes SET classification='{\"meat\": false}' WHERE id=?", new)
            return new
        j = self.job(text="Dal mit Linsen")
        r = {"title": "Dal", "ingredients": None, "steps": ["Kochen."], "image": None}
        with mock.patch("recipe_import.off_pasted", return_value=r), mock.patch("db.save_recipe", side_effect=save), \
                mock.patch("classify.save") as cs, mock.patch("classify.trigger"), mock.patch("filters.trigger"):
            self.assertTrue(api.import_run(j))
        cs.assert_not_called()
        row = db.one("SELECT status, recipe_id FROM imports WHERE id=?", j)
        self.assertEqual(row["status"], "done")
        self.assertEqual(db.recipe(row["recipe_id"])["ingredients"], [])


# ---------------------------------------------------------------- api.py: recipes, filters, PDF sheet
class Recipes(Base):
    def test_filter_features_skip_headings_and_keep_given_classification(self):
        self.addCleanup(api._filter_cache.pop, 777, None)
        r = {"id": 777, "title": "Kuchen", "ingredients": json.dumps(["## Teig", "", "200 g Mehl"]), "steps": "[]",
             "kind": "Kuchen", "effort": "leicht", "cost": "günstig", "minutes": 30}
        with mock.patch("classify.estimate") as est:
            m = api._filter_features(r)
        est.assert_not_called()
        self.assertIn("mehl", m["zt"])
        self.assertNotIn("teig", m["zt"])

    def test_recipes_survive_filter_errors(self):
        self.recipe("Dal")
        with mock.patch.object(api, "_filter_features", side_effect=RuntimeError("x")), \
                mock.patch("filters.matching", side_effect=RuntimeError("y")):
            res = api.recipes()
        self.assertEqual([r["title"] for r in res], ["Dal"])
        self.assertNotIn("ingredients", res[0])

    def test_recipe_document(self):
        with self.assertRaises(plan.Error):
            api._recipe_document(424242, None)
        rid = self.recipe(image=1)
        os.makedirs(self.images)
        write(os.path.join(self.images, "%d.jpg" % rid), picture := jpeg())
        with mock.patch("recipe_print.sheet", return_value="SHEET") as sh, mock.patch("recipe_print.pdf", return_value=b"%PDF") as pdf:
            s, doc = api._recipe_document(rid, 4)
            self.assertEqual((doc.pdf(), doc.pdf()), (b"%PDF", b"%PDF"))
        self.assertEqual(s, "SHEET")
        self.assertEqual(sh.call_args[0][2], picture)
        pdf.assert_called_once()           # made once, only when needed


# ---------------------------------------------------------------- api.py: routes through handle()
class Routes(Base):
    def setUp(self):
        super().setUp()
        self.me = api.Caller(sidebar_who=A, sidebar_id="id-a", admin=True)

    def test_assist_cooking_for_a_confirmed_person(self):
        with mock.patch("assist.ui_cooking", return_value={"step": 1}) as uc:
            self.assertEqual(api.handle(api.Caller(safe_who=A), "POST", "/assist/cooking", {}, {"recipe_id": 1}), (200, {"step": 1}))
        self.assertEqual(uc.call_args[0][0], A)

    def test_preferences_read(self):
        listed = {"owned": [{"id": 1}], "unreadable": []}
        with mock.patch("preferences.listing", return_value=listed) as owned, mock.patch("preferences.enter") as enter:
            self.assertEqual(api.handle(self.me, "GET", "/preferences", {}, {}), (200, listed))
        owned.assert_called_once_with(A)
        enter.assert_not_called()

    def test_duplicates_without_picture_takeover(self):
        os.makedirs(self.images)
        keep, away = self.recipe("Behalten", image=5), self.recipe("Weg", image=6)
        picture = os.path.join(self.images, "%d.jpg" % away)
        write(picture, b"x")
        with mock.patch("os.remove", side_effect=OSError()):
            code, res = api.handle(self.me, "POST", "/duplicates/together", {}, {"keep": keep, "away": away})
        self.assertEqual((code, res), (200, {"ok": True, "duplicates": []}))
        self.assertTrue(os.path.exists(picture))           # could not be removed: no crash
        self.assertEqual(db.recipe(keep)["image"], 5)        # no picture taken over: the version stays

    def test_recipe_details_survive_filter_errors(self):
        rid = self.recipe()
        with mock.patch("filters.tags_by", side_effect=RuntimeError()):
            code, r = api.handle(self.me, "GET", "/recipe/%d" % rid, {}, {})
        self.assertEqual(code, 200)
        self.assertEqual(r["title"], "Dal")
        self.assertNotIn("filter_tags", r)

    def test_edit_keeps_picture_version(self):
        rid = self.recipe(image=12345)
        code, r = api.handle(self.me, "POST", "/recipe/%d/edit" % rid, {}, {"title": "Dal neu"})
        self.assertEqual(code, 200)
        self.assertEqual((r["title"], r["image"]), ("Dal neu", 12345))

    def test_import_job_with_recipe(self):
        rid = self.recipe()
        jid = self.job(url="https://www.example.org/dal", status="done")
        db.run("UPDATE imports SET recipe_id=? WHERE id=?", rid, jid)
        code, j = api.handle(self.me, "GET", "/import/%d" % jid, {}, {})
        self.assertEqual(code, 200)
        self.assertEqual(j["recipe"]["id"], rid)
        self.assertNotIn("text", j)

    def test_fill_twice_gives_the_first_answer(self):
        self.addCleanup(api._FILL_LAST.__setitem__, slice(None), [0, None, None])
        api._FILL_LAST[:] = [0, None, None]
        with mock.patch.object(api, "shopping_fill", return_value={"ok": True, "entries": 3}) as sf:
            first = api.handle(api.Caller(safe_who=A), "POST", "/shopping/fill", {}, {"days": 3})
            second = api.handle(api.Caller(safe_who=A), "POST", "/shopping/fill", {}, {"days": 3})
        sf.assert_called_once()
        self.assertEqual(first, second)
        self.assertEqual(second, (200, {"ok": True, "entries": 3}))

    def test_pantry_post_without_change(self):
        with mock.patch("shopping.is_all") as is_all, mock.patch("shopping.pantry_set") as ps, \
                mock.patch("shopping.pantry_list", return_value=["Salz"]):
            self.assertEqual(api.handle(api.Caller(safe_who=A), "POST", "/pantry", {}, {"name": "Salz"}), (200, {"pantry": ["Salz"]}))
        is_all.assert_not_called()
        ps.assert_not_called()


# ---------------------------------------------------------------- server.py: start, background jobs
class ServerJobs(Base):
    def test_options_without_homeassistant_folder(self):
        with mock.patch("options.read", return_value={"voters": [A, B]}), mock.patch.dict(os.environ, {}), \
                mock.patch("os.path.isdir", return_value=False):
            os.environ.pop("OLLAMA_BUSY_FILE", None)
            server._options_load("x")
            self.assertEqual(os.environ["FOOODIE_VOTERS"], "%s,%s" % (A, B))
            self.assertNotIn("OLLAMA_BUSY_FILE", os.environ)

    def test_pdf_images_skip_non_pdf_and_pdf_without_photo(self):
        rid = self.recipe()
        folder = os.path.join(api.UPLOADS, "u1")
        os.makedirs(folder)
        photo, pdf = os.path.join(folder, "00.jpg"), os.path.join(folder, "01.pdf")
        write(photo, jpeg())
        write(pdf, b"%PDF-1.4")
        j = self.job(text=api.MARKER + json.dumps([photo, pdf]), status="done")
        db.run("UPDATE imports SET recipe_id=? WHERE id=?", rid, j)
        with mock.patch("read.pdf_image", return_value=None) as pi:
            server.pdf_images_catch_up()
        pi.assert_called_once_with(pdf)
        self.assertFalse(db.recipe(rid)["image"])

    def test_nas_care_without_nas(self):
        with mock.patch("time.sleep", side_effect=sleeps(0)), mock.patch("os.makedirs") as mk:
            with self.assertRaises(Stop):
                server.nas_care()
        mk.assert_not_called()

    def test_nas_care_keeps_pictures_and_existing_backup(self):
        import datetime as dt
        nas = os.path.join(self.tmp, "nas")
        backup = os.path.join(nas, "backup")
        os.makedirs(backup)
        today = os.path.join(backup, "fooodie-%s.db" % dt.date.today().isoformat())
        write(today, b"")
        os.makedirs(self.images)
        write(os.path.join(self.images, "1.jpg"), b"x")
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch("recipe_import.nas_needed", return_value=True), \
                mock.patch("recipe_import.write_folder", return_value=self.images), mock.patch("builtins.print") as pr, \
                mock.patch("time.sleep", side_effect=sleeps(0)):
            with self.assertRaises(Stop):
                server.nas_care()
        self.assertTrue(os.path.exists(os.path.join(self.images, "1.jpg")))     # target is the local folder: stays
        self.assertEqual(os.path.getsize(today), 0)                             # today's backup is not made twice
        pr.assert_not_called()

    def test_nas_care_backup_is_written_safely_and_only_into_its_own_folder(self):
        import datetime as dt
        import recipe_import
        nas = os.path.join(self.tmp, "nas")
        os.makedirs(nas)
        dbfile = os.path.join(self.tmp, "f.db")
        db.reconnect(dbfile)
        self.addCleanup(db.reconnect, ":memory:")
        self.recipe()
        today = os.path.join(nas, "backup", "fooodie-%s.db" % dt.date.today().isoformat())
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch("recipe_import.nas_needed", return_value=False), \
                mock.patch("builtins.print"), mock.patch("time.sleep", side_effect=sleeps(0)), \
                mock.patch.object(recipe_import, "free_mb", return_value=10 ** 9), \
                mock.patch.object(recipe_import, "write_safely", wraps=recipe_import.write_safely) as wrote:
            with self.assertRaises(Stop):
                server.nas_care()
        self.assertEqual(wrote.call_args[0][0], today)                       # never through a link at that name (F37)
        self.assertFalse(isinstance(wrote.call_args[0][1], bytes))            # streamed from a local file, not in memory
        self.assertTrue(pathlib.Path(today).read_bytes().startswith(b"SQLite format 3"))
        self.assertEqual(wrote.call_args[0][2], 0o600)                       # holds the allergies (encrypted) and names
        self.assertTrue(os.path.exists(today))
        os.remove(today)
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": nas}), mock.patch("recipe_import.nas_needed", return_value=False), \
                mock.patch("builtins.print"), mock.patch("time.sleep", side_effect=sleeps(0)), \
                mock.patch("os.path.islink", side_effect=lambda p: p.endswith("backup")), \
                mock.patch.object(recipe_import, "DIR_FD", False):        # the path check (Windows); Linux: test_folder_writes
            with self.assertRaises(Stop):
                server.nas_care()
        self.assertFalse(os.path.exists(today))                               # a linked backup folder: no backup
        self.assertTrue(server._backup_folder_ok(nas, os.path.join(nas, "backup")))
        self.assertFalse(server._backup_folder_ok(nas, os.path.join(self.tmp, "elsewhere")))      # not a folder
        os.makedirs(os.path.join(self.tmp, "elsewhere"))
        self.assertFalse(server._backup_folder_ok(nas, os.path.join(self.tmp, "elsewhere")))      # not in the NAS folder

    def test_stored_pictures_are_read_without_following_a_link(self):
        import recipe_import
        rid = self.recipe(image=1, step_images=[1])
        os.makedirs(self.images)                      # Linux opens the folder first; a missing one is no picture
        with mock.patch.object(recipe_import, "read_regular", side_effect=OSError("a link")):
            self.assertEqual(api.route(api.Caller(None, None, A), "GET", "/image64/%d" % rid, {}, {}), {"image": None})
            self.assertEqual(api._picture("x"), None)
        with mock.patch.object(recipe_import, "read_regular", return_value=b"jpg") as rr:
            self.assertEqual(api.route(api.Caller(None, None, A), "GET", "/image64/%d" % rid, {}, {}),
                             {"image": "data:image/jpeg;base64,anBn"})
        self.assertTrue(rr.call_args[0][0].endswith("%d_small.jpg" % rid))

    def run_main(self, available, chmod_error):
        started = []
        with mock.patch("threading.Thread") as th, mock.patch.object(server, "Server") as srv, \
                mock.patch("ha.available", return_value=available), mock.patch("settings.value", return_value="on"), \
                mock.patch("classify.rules_catch_up"), mock.patch("classify.recheck"), mock.patch("pantry.setup"), \
                mock.patch("ai.own_lock_cleanup"), mock.patch.object(api, "import_queue"), \
                mock.patch("os.name", "posix"), mock.patch("os.geteuid", return_value=0, create=True), \
                mock.patch("os.path.isdir", return_value=True), \
                mock.patch("os.chmod", side_effect=OSError() if chmod_error else None) as chmod, mock.patch("builtins.print"):
            th.side_effect = lambda target=None, **kw: started.append(target) or mock.Mock()
            with mock.patch("signal.signal") as stop:
                server.main()
        srv.return_value.serve.assert_called_once()
        stop.assert_called_once_with(signal.SIGTERM, srv.return_value.stop)
        chmod.assert_called_once_with("/data", 0o700)
        return started

    def test_main_as_root_without_ha(self):
        started = self.run_main(available=False, chmod_error=True)
        self.assertIn(api.import_worker, started)
        self.assertNotIn(server._assist_refresh, started)
        self.assertEqual(len(started), 8)            # no reminders, no voice assistant refresh (kitchen timers run always)

    def test_main_as_root_chmod_works(self):
        started = self.run_main(available=True, chmod_error=False)
        self.assertIn(server._assist_refresh, started)


# ---------------------------------------------------------------- server.py: handler without HTTP
class HandlerDirect(Base):
    def handler(self, ip="127.0.0.1"):
        h = server.Handler.__new__(server.Handler)
        h.client_address = (ip, 0)
        h.headers = {}
        return h

    def test_log_only_when_wanted(self):
        h = self.handler()
        with mock.patch.object(BaseHTTPRequestHandler, "log_message") as lm:
            h.log_message("%s", "x")
            lm.assert_not_called()
            with mock.patch.dict(os.environ, {"FOOODIE_LOG": "1"}):
                h.log_message("%s", "x")
            lm.assert_called_once_with("%s", "x")

    def test_stopped_while_a_change_is_under_way(self):
        self.addCleanup(server.announce.begin)
        # under Docker's init the app ends at once when it is stopped: a list being written would stay half done
        begun, finish, done = threading.Event(), threading.Event(), []

        def slow(h, method):
            begun.set()
            finish.wait(5)
            done.append(method)
            h._header(204, "text/plain", 0)
        for wait, expected in ((5, ["POST"]), (0, [])):
            begun.clear()
            finish.clear()
            done.clear()
            srv = server.Server(("127.0.0.1", 0), server.Handler)
            with mock.patch.object(server.Handler, "_go", slow), mock.patch.object(server, "STOP_TIME", wait), \
                    mock.patch.object(api, "_imports_stopping", False):                # (put back: it holds for good)
                serving = threading.Thread(target=srv.serve, daemon=True)
                serving.start()
                client = threading.Thread(target=lambda url="http://127.0.0.1:%d/x" % srv.server_address[1]:
                                          urllib.request.urlopen(url, b"{}").close(), daemon=True)
                client.start()
                self.assertTrue(begun.wait(5))
                srv.stop(signal.SIGTERM, None)
                if wait:
                    serving.join(0.5)
                    self.assertTrue(serving.is_alive())        # waits for it
                    finish.set()
                serving.join(5)
                self.assertFalse(serving.is_alive())
                self.assertEqual(done, expected)
                finish.set()
                client.join(5)
            srv.server_close()
            shopping.FILL_LOCK.release()                        # (kept until the app has ended)

    def test_stopped_while_a_recipe_is_imported(self):
        """The import under way may finish within the time there is; the next one stays waiting for the next start."""
        self.addCleanup(server.announce.begin)
        for wait, expected in ((5, "done"), (0, "running")):
            begun, finish = threading.Event(), threading.Event()
            first, second = (db.run("INSERT INTO imports (url, who, status, ts) VALUES (?,'Anna','waiting',1.0)", u) for u in ("a", "b"))

            def job(jid, _j, begun=begun, finish=finish):
                begun.set()
                finish.wait(10)
                db.run("UPDATE imports SET status='done' WHERE id=?", jid)
            stopping, real = threading.Event(), api.imports_stop

            def stop(stopping=stopping, real=real):
                real()
                stopping.set()
            srv = server.Server(("127.0.0.1", 0), server.Handler)
            with mock.patch.object(api, "_import_job", side_effect=job), mock.patch.object(server, "STOP_TIME", wait), \
                    mock.patch.object(api, "imports_stop", stop), \
                    mock.patch.object(api, "_imports_stopping", False):
                serving = threading.Thread(target=srv.serve, daemon=True)
                serving.start()
                running = threading.Thread(target=api.import_run, args=(first,), daemon=True)
                running.start()
                self.assertTrue(begun.wait(5))
                srv.stop(signal.SIGTERM, None)
                self.assertTrue(stopping.wait(5))
                if wait:
                    self.assertFalse(api.import_run(second))
                    self.assertFalse(api.import_next())
                    serving.join(0.3)
                    self.assertTrue(serving.is_alive())        # waits for the first one
                    finish.set()
                serving.join(5)
                self.assertFalse(serving.is_alive())
                self.assertEqual(db.one("SELECT status FROM imports WHERE id=?", first)["status"], expected)
                self.assertEqual(db.one("SELECT status FROM imports WHERE id=?", second)["status"], "waiting")
                finish.set()
                running.join(5)
                self.assertFalse(running.is_alive())
            self.assertEqual(api._imports_running, 0)
            srv.server_close()
            shopping.FILL_LOCK.release()                        # (kept until the app has ended)

    def test_nothing_new_is_begun_while_stopping(self):
        srv = server.Server(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        srv._stopping = True                                   # a connection kept open is still served
        with mock.patch.object(server.Handler, "_go") as go, self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen("http://127.0.0.1:%d/x" % srv.server_address[1], b"{}")
        self.assertEqual(e.exception.code, 503)
        e.exception.close()
        go.assert_not_called()
        srv.shutdown()
        srv.server_close()

    def test_server_quiet_on_hung_up_clients(self):
        s = server.Server.__new__(server.Server)
        with mock.patch.object(socketserver.BaseServer, "handle_error") as he:
            try:
                raise BrokenPipeError()
            except BrokenPipeError:
                self.assertIsNone(s.handle_error(None, ("127.0.0.1", 1)))
            he.assert_not_called()
            try:
                raise RuntimeError("echt")
            except RuntimeError:
                s.handle_error("req", ("127.0.0.1", 1))
            he.assert_called_once_with("req", ("127.0.0.1", 1))


# ---------------------------------------------------------------- server.py: over HTTP
class OverHttp(Base):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d" % cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def call(self, path, raw=None, headers=None, method=None):
        h = {"Content-Type": "application/json"}
        h.update(headers or {})
        req = urllib.request.Request(self.url + path, raw, h, method=method)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_post_without_body(self):
        code, b = self.call("/remember", raw=b"", method="POST")
        self.assertEqual(code, 400)
        self.assertIn("error", json.loads(b))

    def test_throttled_device_key(self):
        with mock.patch("keys.lookup", side_effect=keys.Throttled()):
            code, b = self.call("/plan", headers={"X-Fooodie-Key": "fp_x"})
        self.assertEqual(code, 429)
        self.assertIn("error", json.loads(b))

    def test_json_that_is_no_object(self):
        code, b = self.call("/vote", raw=b"[1, 2]", method="POST")
        self.assertGreaterEqual(code, 400)
        self.assertIn("error", json.loads(b))

    def test_picture_gone_while_reading(self):
        os.makedirs(self.images)
        write(os.path.join(self.images, "5.jpg"), jpeg())
        with mock.patch("recipe_import.read_regular", side_effect=OSError()):
            code, b = self.call("/image/5.jpg")
        self.assertEqual((code, json.loads(b)), (404, {"error": "not found"}))
        code, b = self.call("/image/5.jpg")
        self.assertEqual(code, 200)
        self.assertEqual(b, jpeg())


if __name__ == "__main__":
    unittest.main()
