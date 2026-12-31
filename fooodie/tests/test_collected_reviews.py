# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Points still open from older reviews, server side: allergies and brands, step pictures of an edited recipe, votes, printers,
amounts, lead times, retailers, the announcement's volume and files that were cut off."""
import datetime as dt
import http.client
import io
import json
import os
import shutil
import sqlite3
import tempfile
import time
import unicodedata
import unittest
import urllib.error
from unittest import mock

import announce
import api
import brands
import db
import ingredients
import net
import pantry
import plan
import preferences
import prep
import printer
import read
import recipe_import
import retailers
import server
import shopping
from tests.test_coverage_api_server import A, Base


def jpg(colour):
    from PIL import Image
    out = io.BytesIO()
    Image.new("RGB", (300, 200), colour).save(out, "JPEG")
    return out.getvalue()


class BrandAllergy(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_a_brand_means_what_stands_in_the_recipe_instead_of_it(self):
        self.assertIn("Nuss-Nougat-Creme", brands.products("Nutella"))
        self.assertEqual(brands.products("Koriander"), [])
        for line, step, hit in (("200 g Nuss-Nougat-Creme", "Rühren.", True), ("2 tbsp hazelnut spread", "Stir.", True),
                                ("1 Toast", "Mit Nuss-Nougat-Creme bestreichen.", True), ("1 Toast", "Toasten.", False)):
            with self.subTest(line=line, step=step):
                entries = [("Anna", "allergy", m) for m in preferences._matchers("Nutella")]
                self.assertEqual(bool(preferences.hits({"ingredients": [line], "steps": [step]}, entries)["allergy"]), hit)
        self.assertEqual(len(preferences._matchers("Milch")), 1)
        for typed in ("Maggi", "maggi-Würze", "Maggi® Würze"):               # the table knows brand and product together
            with self.subTest(typed=typed):
                self.assertIn("Flüssigwürze", brands.products(typed))
        self.assertEqual([brands.products(x) for x in ("", "-", "Mag", "Würze")], [[]] * 4)

    def test_spelled_another_way_in_an_ingredient_line(self):
        for typed, line in (("Creme - fraiche", "200 g Creme fraiche"), ("rote  Bete", "2 rote Bete"),
                            ("Nutella", unicodedata.normalize("NFD", "2 c. à s. de pâte à tartiner"))):
            with self.subTest(typed=typed):
                entries = [("Anna", "allergy", m) for m in preferences._matchers(typed)]
                self.assertEqual(preferences.hits({"ingredients": [line], "steps": []}, entries)["allergy"], {"Anna"})

    def test_the_card_gets_the_names_and_an_unknown_kind_is_shown(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        k = mock.patch.object(preferences, "KEY", os.path.join(folder.name, "v.key"))
        k.start()
        self.addCleanup(k.stop)
        preferences.enter(A, "allergy", "Nutella")
        preferences.enter(A, "dislike", "Koriander")
        owned = preferences.listing(A)["owned"]
        self.assertEqual([bool(x.get("also")) for x in sorted(owned, key=lambda x: x["value"])], [False, True])
        db.run("UPDATE preferences SET kind='odd'")
        self.assertEqual({x["kind"] for x in preferences.listing(A)["unreadable"]}, {"allergy"})


class StepPictures(Base):
    def setUp(self):
        super().setUp()
        self.me = api.Caller(sidebar_who=A, sidebar_id="id-a", admin=True)
        os.makedirs(self.images)
        self.rid = self.recipe(steps=["Eins.", "Zwei.", "Drei."])
        versions = recipe_import.step_images_save(self.rid, [jpg("red"), None, jpg("blue")])
        db.run("UPDATE recipes SET step_images=? WHERE id=?", json.dumps(versions), self.rid)

    def edit(self, **what):
        self.assertEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % self.rid, {}, what)[0], 200)
        return [bool(v) for v in json.loads(db.one("SELECT step_images FROM recipes WHERE id=?", self.rid)["step_images"])]

    def colour(self, i):
        from PIL import Image
        with Image.open(os.path.join(self.images, "%d_s%d.jpg" % (self.rid, i))) as im:
            r, _g, b = im.convert("RGB").getpixel((50, 50))
        return "red" if r > b else "blue"

    def test_each_picture_goes_along_with_its_step(self):
        self.assertEqual(self.edit(title="Anders"), [True, False, True])
        self.assertEqual(self.edit(steps=["Eins.", "Zwei.", "Drei anders."]), [True, False, True])      # reworded
        self.assertEqual(self.edit(steps=["Neu.", "Eins.", "Zwei.", "Drei anders."]), [False, True, False, True])
        self.assertEqual((self.colour(1), self.colour(3)), ("red", "blue"))
        self.assertEqual(self.edit(steps=["Zwei.", "Drei anders."]), [False, True])                     # one is gone
        self.assertEqual(self.colour(1), "blue")

    def test_where_a_step_comes_from(self):
        for before, now, origin in (
                ("ABC", ["N", "A", "b", "C"], [None, 0, 1, 2]),                  # one added, another reworded
                ("ABC", ["C", "A", "b"], [2, 0, 1]), ("ABC", ["b", "A", "C"], [None, 0, 2]), ("AB", ["B", "A"], [1, 0]),
                (["A\nmore", "B"], ["A", "more", "B"], [0, None, 1]),
                (["A\nB", "A"], ["A", "B", "A"], [0, None, 1]), (["A\nB", "A"], ["A"], [1]),       # CodeRabbit: the same first line
                (["A\nB", "A"], ["A", "A\nB"], [1, 0]),
                ("MB", ["m", "B", "C", "B"], [0, 1, None, None]), ("UUS", ["u", "U", "S"], [0, 1, 2]),              # the same step twice
                (["A\nB", "A\nC"], ["A", "B", "A", "C"], [0, None, 1, None]),
                ("AA", ["A", "A", "A"], [0, 1, None]),
                ("ABCD", ["A", "x", "D"], [0, None, 3]), ("A", [], []), ("", ["A"], [None])):
            with self.subTest(before=before, now=now):
                self.assertEqual(api._step_origins(list(before), now), origin)

    def test_not_to_be_read_now_is_not_gone(self):
        before = db.one("SELECT steps, step_images FROM recipes WHERE id=?", self.rid)
        with mock.patch.object(recipe_import, "picture_data", side_effect=OSError("away")):
            status, _answer = api.handle(self.me, "POST", "/recipe/%d/edit" % self.rid, {}, {"steps": ["Neu.", "Eins."]})
        self.assertEqual((status, db.one("SELECT steps, step_images FROM recipes WHERE id=?", self.rid)), (503, before))

    def test_a_missing_picture_with_a_nas(self):
        """Perhaps the share is just away, whatever lies in its place (CodeRabbit on #238); without a NAS it is gone."""
        share = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, share, True)
        os.mkdir(os.path.join(share, "images"))
        with open(os.path.join(share, "images", "other.txt"), "wb"):
            pass
        os.remove(os.path.join(self.images, "%d_s0.jpg" % self.rid))
        before = db.one("SELECT steps, step_images FROM recipes WHERE id=?", self.rid)
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": share}):
            status, answer = api.handle(self.me, "POST", "/recipe/%d/edit" % self.rid, {}, {"steps": ["Neu.", "Eins.", "Zwei.", "Drei."]})
            self.assertEqual((status, "Schritt 1 " in answer["error"]), (503, True))
            self.assertEqual(db.one("SELECT steps, step_images FROM recipes WHERE id=?", self.rid), before)
            self.assertEqual(self.edit(steps=["Eins, anders.", "Zwei.", "Drei."]), [True, False, True])          # none moves
            self.assertEqual(self.edit(steps=["Zwei.", "Drei."]), [False, True])                 # lost for good: without its step it goes
            self.assertEqual(self.colour(1), "blue")

    def test_a_step_that_goes_while_its_picture_is_away(self):
        """Its old picture may still be on the share under the number another step gets: that one lies on the VM, looked at first."""
        for place in (False, True):                          # no picture folder at all, and the empty place of a share that is away
            with self.subTest(place=place):
                share = tempfile.mkdtemp()
                self.addCleanup(shutil.rmtree, share, True)
                there = os.path.join(share, "images")
                if place:
                    os.mkdir(there)
                rid = self.rid = self.recipe(steps=["Eins.", "Zwei."])
                first, second = ("%d_s%d.jpg" % (rid, i) for i in (0, 1))
                db.run("UPDATE recipes SET step_images='[7, 8]' WHERE id=?", rid)
                recipe_import.write_safely(os.path.join(self.images, second), jpg("blue"))
                before = db.one("SELECT steps, step_images FROM recipes WHERE id=?", rid)
                with mock.patch.dict(os.environ, {"FOOODIE_NAS": share}), mock.patch.object(recipe_import, "nas_needed", return_value=True):
                    with mock.patch.object(db, "save_recipe", side_effect=OSError("disk full")), mock.patch("traceback.print_exc"):
                        self.assertGreaterEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % rid, {}, {"steps": ["Zwei."]})[0], 500)
                    self.assertEqual(db.one("SELECT steps, step_images FROM recipes WHERE id=?", rid), before)
                    self.assertFalse(os.path.exists(os.path.join(self.images, first)))      # not left as the first step's picture
                    self.assertEqual(self.colour(1), "blue")
                    self.assertEqual(self.edit(steps=["Zwei."]), [True])
                    os.makedirs(there, exist_ok=True)                                       # the share is back, with its old one
                    with open(os.path.join(there, first), "wb") as f:
                        f.write(jpg("red"))
                    self.assertEqual(recipe_import.image_find(first), os.path.join(self.images, first))
                self.assertEqual(self.colour(0), "blue")

    def test_a_picture_not_to_be_read_for_a_moment_is_kept(self):
        """The share answers again before the save fails: the picture of the step that was to go is still there."""
        share = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, share, True)
        os.mkdir(os.path.join(share, "images"))
        first = "%d_s0.jpg" % self.rid
        os.replace(os.path.join(self.images, first), os.path.join(share, "images", first))
        read = recipe_import.picture_data

        def now(name):
            if name == first:
                raise OSError("input/output error")
            return read(name)

        with mock.patch.dict(os.environ, {"FOOODIE_NAS": share}):
            with mock.patch.object(recipe_import, "picture_data", side_effect=now), mock.patch("traceback.print_exc"), \
                    mock.patch.object(db, "save_recipe", side_effect=OSError("disk full")):
                self.assertGreaterEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % self.rid, {}, {"steps": ["Drei."]})[0], 500)
            self.assertEqual(recipe_import.image_find(first), os.path.join(share, "images", first))

    def test_a_failed_save_needs_no_room_to_put_the_pictures_back(self):
        """The old ones stay on the disk until the recipe is saved (CodeRabbit on #238): one file or several, on one place or
        with the old one at the other."""
        def full(*_a, **_k):
            stop.start()                                      # from here on nothing can be written any more
            raise OSError("disk full")

        share = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, share, True)
        there = os.path.join(share, "images")
        os.mkdir(there)
        for always in (False, True):
            for steps in (["Drei.", "Zwei.", "Eins."], ["Zwei.", "Drei."]):
                with self.subTest(always=always, steps=steps), mock.patch.dict(os.environ, {"FOOODIE_NAS": share}), \
                        mock.patch.object(recipe_import, "nas_needed", return_value=always):
                    stop = mock.patch.object(recipe_import, "write_safely", side_effect=OSError("disk full"))
                    before = db.one("SELECT steps, step_images FROM recipes WHERE id=?", self.rid)
                    with mock.patch.object(db, "save_recipe", side_effect=full), mock.patch("traceback.print_exc"):
                        self.assertGreaterEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % self.rid, {}, {"steps": steps})[0], 500)
                    stop.stop()
                    self.assertEqual(db.one("SELECT steps, step_images FROM recipes WHERE id=?", self.rid), before)
                    self.assertEqual((self.colour(0), self.colour(2)), ("red", "blue"))
                    self.assertEqual((sorted(os.listdir(self.images)), os.listdir(there)), (["%d_s%d.jpg" % (self.rid, i) for i in (0, 2)], []))

    def test_a_commit_that_fails_leaves_the_pictures_as_they_were(self):
        db.run("CREATE TABLE late_a (id INTEGER PRIMARY KEY)")
        db.run("CREATE TABLE late_b (a INTEGER REFERENCES late_a(id) DEFERRABLE INITIALLY DEFERRED)")
        db.run("PRAGMA foreign_keys=ON")
        self.addCleanup(db.run, "DROP TABLE late_a")
        self.addCleanup(db.run, "DROP TABLE late_b")
        self.addCleanup(db.run, "PRAGMA foreign_keys=OFF")
        save = db.save_recipe

        def refused_at_the_end(*a):
            db.run("INSERT INTO late_b VALUES (1)")           # looked at by the COMMIT only
            return save(*a)

        before = db.one("SELECT steps, step_images FROM recipes WHERE id=?", self.rid)
        with mock.patch.object(db, "save_recipe", side_effect=refused_at_the_end), mock.patch("traceback.print_exc"):
            self.assertGreaterEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % self.rid, {}, {"steps": ["Drei.", "Zwei.", "Eins."]})[0], 500)
        self.assertEqual(db.one("SELECT steps, step_images FROM recipes WHERE id=?", self.rid), before)
        self.assertEqual((self.colour(0), self.colour(2)), ("red", "blue"))

    def test_moved_pictures_leave_the_other_place(self):
        share = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, share, True)
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": share}), mock.patch.object(recipe_import, "nas_needed", return_value=True):
            os.mkdir(os.path.join(share, "images"))
            self.assertEqual(self.edit(steps=["Drei.", "Zwei.", "Eins."]), [True, False, True])
        self.assertEqual(os.listdir(self.images), [])          # an old one here would be the one shown
        self.images = os.path.join(share, "images")
        self.assertEqual((self.colour(0), self.colour(2)), ("blue", "red"))

    def test_a_missing_picture_without_a_nas(self):
        os.remove(os.path.join(self.images, "%d_s0.jpg" % self.rid))
        self.assertEqual(self.edit(steps=["Neu.", "Eins.", "Zwei.", "Drei."]), [False, False, False, True])

    def test_moved_within_one_second_it_has_a_new_address(self):
        before = json.loads(db.one("SELECT step_images FROM recipes WHERE id=?", self.rid)["step_images"])
        with mock.patch.object(api.time, "time", return_value=float(before[0])):
            self.edit(steps=["Drei.", "Zwei.", "Eins."])
        self.assertEqual(json.loads(db.one("SELECT step_images FROM recipes WHERE id=?", self.rid)["step_images"]),
                         [before[0] + 1, None, before[0] + 1])

    def test_a_save_that_fails_puts_the_pictures_back(self):
        full = sqlite3.OperationalError("database or disk is full")
        for steps in (["Drei.", "Zwei.", "Eins."], ["Eins.", "Zwei.", "Drei."]):
            with self.subTest(steps=steps), mock.patch.object(db, "save_recipe", side_effect=full):
                self.assertGreaterEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % self.rid, {}, {"steps": steps})[0], 500)
            self.assertEqual((self.colour(0), self.colour(2)), ("red", "blue"))
        # refused for another reason: a number no database takes
        self.assertGreaterEqual(api.handle(self.me, "POST", "/recipe/%d/edit" % self.rid, {}, {"steps": ["Drei.", "Zwei.", "Eins."],
                                                                                       "servings": 10 ** 30})[0], 400)
        self.assertEqual((self.colour(0), self.colour(2)), ("red", "blue"))

    def test_brand_names_stay_stored_when_something_else_is_edited(self):
        db.run("UPDATE recipes SET ingredients=? WHERE id=?", json.dumps(["2 EL Nutella"]), self.rid)
        self.edit(title="Neu")
        self.assertEqual(json.loads(db.one("SELECT ingredients FROM recipes WHERE id=?", self.rid)["ingredients"]), ["2 EL Nutella"])

    def test_pictures_fetched_for_the_steps_before_are_not_stored(self):
        db.run("UPDATE recipes SET step_images=NULL, source='https://www.example.org/a' WHERE id=?", self.rid)

        def fetch(*_a, **_k):
            db.run("UPDATE recipes SET steps='[\"Neu.\"]' WHERE id=?", self.rid)
            return [jpg("red")]
        with mock.patch("recipe_import.step_images_by_page", side_effect=fetch):
            self.assertEqual(api.step_images_once(wait=False), 5)
        self.assertIsNone(db.one("SELECT step_images FROM recipes WHERE id=?", self.rid)["step_images"])

    def test_files_cut_off_while_written_go_after_a_day(self):
        old = os.path.join(self.images, "7.jpg.12.0123abcd.tmp")
        for name in (old, os.path.join(self.images, "8.jpg.12.0123abcd.tmp"), os.path.join(self.images, "mine.tmp")):
            with open(name, "wb") as f:
                f.write(b"x")
        kept = old + ".old"                              # could not be put back: perhaps the only copy
        with open(kept, "wb") as f:
            f.write(b"x")
        for name in (old, kept, os.path.join(self.images, "mine.tmp")):
            os.utime(name, (time.time() - 90000,) * 2)
        self.assertEqual(recipe_import.left_overs_away(self.images), 1)
        self.assertEqual((os.path.exists(old), os.path.exists(kept)), (False, True))
        with open(old, "wb") as f:                       # the same where a folder cannot be held open
            f.write(b"x")
        os.utime(old, (time.time() - 90000,) * 2)
        with mock.patch.object(recipe_import, "target_folder", return_value=None):
            self.assertEqual(recipe_import.left_overs_away(self.images), 1)
        self.assertFalse(os.path.exists(old))
        self.assertEqual(len([x for x in os.listdir(self.images) if x.endswith(".tmp")]), 2)
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": self.tmp}), mock.patch.object(server, "_pictures_to_nas"), \
                mock.patch.object(server, "_backup"), mock.patch.object(recipe_import, "left_overs_away") as away, \
                mock.patch.object(recipe_import, "IMAGES", os.path.join(self.tmp, "none")), \
                mock.patch.object(server.time, "sleep", side_effect=SystemExit):
            self.assertRaises(SystemExit, server.nas_care)
            away.assert_called_once_with(os.path.join(self.tmp, "images"))      # (no local folder there)
            with mock.patch.dict(os.environ, {"FOOODIE_NAS": ""}), mock.patch.object(recipe_import, "IMAGES", self.images):
                self.assertRaises(SystemExit, server.nas_care)                  # CodeRabbit: without a NAS, too
            self.assertEqual(away.call_args_list[1:], [mock.call(self.images)])

    def test_a_site_that_wants_no_visits_is_left_alone_for_all_its_recipes(self):
        four = ["200 g Mehl", "1 Ei", "100 ml Milch", "1 Prise Salz"]
        for name in ("a", "b", "c"):
            self.recipe(name, source="https://www.example.org/" + name, ingredients=four)
        self.recipe("d", source="https://other.example/d", ingredients=four)
        db.run("DELETE FROM recipes WHERE id=?", self.rid)
        clock, marks = [1000.0], []

        def slept(s):
            clock[0] += s
            marks.append([r["groups_checked"] for r in db.rows("SELECT groups_checked FROM recipes ORDER BY id")])
            if len(marks) > 20:
                raise SystemExit

        def page(url, _lines):
            raise recipe_import.Locked("no") if url.startswith("https://www.example.org/") else RuntimeError("away")
        with mock.patch("time.sleep", side_effect=slept), mock.patch("time.monotonic", side_effect=lambda: clock[0]), \
                mock.patch.object(api, "_imports_busy", return_value=False), mock.patch("recipe_import.groups_by_page", side_effect=page):
            self.assertRaises(SystemExit, api.groups_catch_up)
        self.assertIn([3, None, None], [m[:3] for m in marks])         # one page alone: perhaps only that one costs money
        self.assertNotIn([3, 3, None], [m[:3] for m in marks])         # the second speaks for the site
        self.assertEqual((marks[-1][:3], marks[-1][3]), ([3, 3, 3], -1))


class Votes(unittest.TestCase):
    def test_no_vote_on_what_is_over_or_far_away(self):
        db.reconnect(":memory:")
        with mock.patch.dict(os.environ, {"FOOODIE_VOTERS": A}):
            for days in (-30, plan.MAX_DAYS + 40):
                with self.subTest(days=days), self.assertRaises(plan.Error):
                    plan.poll_create(A, (plan.today() + dt.timedelta(days=days)).isoformat(), 7)


class Fetched(unittest.TestCase):
    def test_a_page_cut_off_is_no_page(self):
        with mock.patch.object(net, "resolve", return_value=["93.184.215.14"]), mock.patch.object(net, "_FixedHTTPS") as c, \
                mock.patch.object(net.threading, "Timer"):
            r = c.return_value.getresponse.return_value
            r.status, r.read1.side_effect, r.length = 200, [b"half", b""], 7
            self.assertRaises(http.client.IncompleteRead, net.request, "https://a.example/")
            r.read1.side_effect = [b"who", b"le", TimeoutError("the server keeps the line open")]      # nothing more is asked for
            r.length = 5
            self.assertEqual(net.request("https://a.example/")[2], b"whole")

    def test_only_a_success_is_a_page(self):
        for status, good in ((200, True), (300, False), (304, False), (404, False)):
            with self.subTest(status=status), mock.patch.object(net, "request", return_value=(status, [], b"x")):
                if good:
                    net.fetch("https://a.example/")
                else:
                    self.assertRaises(urllib.error.HTTPError, net.fetch, "https://a.example/")


class Printing(Base):
    def test_a_resolution_nobody_can_draw(self):
        info = {"formats": ["image/pwg-raster", "image/urf"], "pwg_resolutions": [(9, 9)], "urf": ["RS300", "SRGB24"]}
        with mock.patch.object(printer, "_dpi", side_effect=[printer.Error("no"), 300]):
            self.assertEqual(printer.choose_format(info)[0], "image/urf")
        with mock.patch.object(printer, "_dpi", side_effect=printer.Error("no")):
            self.assertRaises(printer.Error, printer.choose_format, dict(info, formats=["image/pwg-raster"]))

    def test_a_printer_of_an_earlier_search_is_only_offered(self):
        found = [{"address": "192.168.1.21", "name": "Brother"}]
        with mock.patch.object(api, "_find_printers", return_value=found), mock.patch.object(api.settings, "apply") as kept:
            with mock.patch.dict(api._FOUND, {"ts": 0.0, "printers": found}):
                self.assertIsNone(api._printer_for({}, True)[0])
            kept.assert_not_called()
            with mock.patch.dict(api._FOUND, {"ts": time.time(), "printers": found}):
                self.assertEqual(api._printer_for({}, True), ("192.168.1.21", None))
            kept.assert_called_once()


class Reading(unittest.TestCase):
    def test_amounts(self):
        for line, amount in (("2bis3 kg Mehl", 3000), ("4 oder 2 Eier", 4), ("2-3 Eier", 3), ("2 bis 3 Eier", 3)):
            with self.subTest(line=line):
                self.assertEqual(ingredients.split(line)[0]["amount"], amount)

    def test_a_hint_with_something_to_do_stays_a_step(self):
        for text in ("Tipp: 5 Minütchen ruhen lassen", "Tip: use a 350-degree oven"):
            with self.subTest(text=text):
                self.assertTrue(ingredients._TO_DO.search(text))

    def test_each_time_belongs_to_its_kind(self):
        first = prep.lead(["Das Fleisch 1 Tag marinieren. Die Bohnen 3 Tage einweichen."])
        self.assertEqual((first["what"], first["max"]), ("soak", 3))
        self.assertEqual(prep.lead(["Die Marinade darüber gießen. 3 bis 5 Tage in den Kühlschrank stellen."])["what"], "marinate")

    def test_a_scan_without_a_picture_leaves_no_folder(self):
        folder = os.path.join(tempfile.mkdtemp(), "pdf_1")
        self.addCleanup(shutil.rmtree, os.path.dirname(folder), True)
        reader = mock.Mock(pages=[])
        for images, left in (([], False), (["1.jpg"], True)):
            os.makedirs(folder, exist_ok=True)
            with self.subTest(images=images), mock.patch.dict("sys.modules", {"pypdf": mock.Mock(PdfReader=lambda p: reader)}), \
                    mock.patch.object(read.tempfile, "mkdtemp", return_value=folder), \
                    mock.patch.object(read, "_pdf_images_pure", return_value=images):
                self.assertEqual(read._pdf_text_pure.__wrapped__("scan.pdf"), ("", images))
                self.assertEqual(os.path.isdir(folder), left)


class Retailers(unittest.TestCase):
    def test_only_the_ones_switched_on_are_looked_up(self):
        with mock.patch.object(retailers, "_services") as asked, mock.patch.object(retailers, "country", return_value="DE"):
            self.assertEqual(retailers.status({"retailers": []}, only_enabled=True), [])
            asked.assert_not_called()

    def test_the_settings_form_lends_its_answer(self):
        paths = []

        def ask(path):
            paths.append(path)
            return []
        self.assertEqual(retailers._services(ask), {})
        self.assertEqual(paths, ["/services"])


class Shopping(unittest.TestCase):
    def test_a_minimum_is_not_bought_twice_under_two_names(self):
        db.reconnect(":memory:")
        pantry.setup()
        parts = ingredients.split("200 g Philadelphia natur")
        low = [{"ingredient": pantry.key(parts[0]["name"]), "missing": 1, "unit": "stk"}]
        with mock.patch.object(pantry, "low", return_value=low), mock.patch.object(shopping, "sections_learn", return_value={}):
            res = shopping._finish(list(parts), remember=False)
        self.assertEqual(len(res["items"]), 1)


class Volume(unittest.TestCase):
    def heard(self, before, *while_speaking):
        """speak() at volume 0.6 with a speaker that reports these volumes -> the volumes set"""
        states = [{"state": "idle", "attributes": {"volume_level": before}}] * 2
        states += [{"state": "playing", "attributes": {"volume_level": v}} for v in while_speaking]
        states.append({"state": "idle", "attributes": {"volume_level": while_speaking[-1]}})
        rest, calls, clock = iter(states), [], iter(range(100))
        with mock.patch("ha.state", side_effect=lambda e: next(rest, states[-1])), \
                mock.patch("ha.call_service",
                           side_effect=lambda d, s, data=None, **_kw: calls.append(data.get("volume_level"))):
            announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google", sleep=lambda s: None, clock=lambda: next(clock))
        return [v for v in calls if v is not None]

    def test_turned_by_hand_meanwhile_it_stays(self):
        self.assertEqual(self.heard(0.2, 0.6, 0.6), [0.6, 0.2])
        self.assertEqual(self.heard(0.2, 0.6, 0.4), [0.6])
        self.assertEqual(self.heard(0.2, 0.2, 0.7), [0.6, 0.2])              # … and rounds: ours, not theirs
        self.assertEqual(self.heard(0.2, 0.2, 0.2), [0.6, 0.2])              # a speaker that reports late


if __name__ == "__main__":
    unittest.main()
