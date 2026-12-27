# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What an import cannot take is said, never left out without a word."""
import unittest
from unittest import mock

import api
import db
import i18n
import ingredients
import mealie
import recipe_import
from tests.test_card_cook_reconnect import go
from tests.test_card_startup import NODE


class LongRecipe(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        i18n.apply("en")
        self.addCleanup(i18n.apply, None)

    def imported(self, lines, steps, hint):
        recipe = {"title": "Quibble pan", "ingredients": lines, "steps": steps, "source": None, "servings": 4,
                  "minutes": 5, "image": None, "hint": hint}
        job = db.run("INSERT INTO imports (text, who, status, ts) VALUES ('text', 'Alex', 'open', 0)")
        with mock.patch.object(recipe_import, "off_pasted", return_value=recipe), \
                mock.patch.object(api.classify, "trigger"), mock.patch.object(api.filters, "trigger"):
            api._import_job(job, db.one("SELECT * FROM imports WHERE id=?", job))
        return db.recipe(db.one("SELECT MAX(id) i FROM recipes")["i"])

    def test_what_does_not_fit_is_said(self):
        said = "The recipe is very long, part of it is missing: at most 200 ingredients and 150 steps are kept."
        for lines, steps, hint, expected in ((201, 1, "Checked.", said + " Checked."), (1, 151, None, said),
                                             (200, 150, "Checked.", "Checked.")):
            with self.subTest(lines=lines, steps=steps):
                recipe = self.imported(["%d g quibble%d" % (i + 1, i) for i in range(lines)] + [" "],
                                       ["Stir %d." % i for i in range(steps)], hint)
                self.assertEqual((len(recipe["ingredients"]), len(recipe["steps"])), (min(lines, 200), min(steps, 150)))
                self.assertEqual(recipe["hint"], expected)

    def test_a_shortened_ingredient_is_said(self):
        """What is cut off could be the allergen: also of a line joined from two."""
        said = "A very long ingredient was shortened – please compare it with the original."
        long = "200 g " + "rice, " * 60 + "peanuts"
        for lines, expected in (([long], said + " Checked."), (["1 egg", long[:300]], "Checked."),
                                (["3 EL rote", "vegane " + "Paste " * 49], said + " Checked."),
                                (["1 Pck. Backin für den Teig, " + "fein gesiebt und " * 15 + "mit den Erdnüssen", "200 g Mehl"],
                                 said + " Checked.")):
            with self.subTest(lines=lines):
                recipe = self.imported(lines, ["Stir."], "Checked.")
                self.assertLessEqual(max(map(len, recipe["ingredients"])), ingredients.LINE_MAX)
                self.assertEqual(recipe["hint"], expected)

    def test_by_hand_it_is_refused(self):
        """… while the one who typed it is still there to shorten it."""
        long, many = ["200 g " + "rice, " * 60 + "peanuts"], ["1 egg"] * 201
        self.assertEqual(api.recipe_new({"title": "Pan", "ingredients": ["1 egg"] * 199 + ["x" * 300]})["ingredients"][-1],
                         "x" * 300)
        rid = db.save_recipe({"title": "Quibble pan", "ingredients": ["1 egg"], "steps": ["Stir."], "status": "preview"})
        for typed, said in ((long, "This ingredient is too long, at most 300 characters fit: 200 g rice"),
                            (many, "at most 200 ingredients")):
            for path, data in (("/recipe/new", {"title": "Pan"}), ("/recipe/%d/edit" % rid, {}),
                               ("/recipe/%d/accept" % rid, {})):
                with self.subTest(path=path, said=said), mock.patch.object(api.plan, "check_who"):
                    status, answer = api.handle(api.Caller(safe_who="Alex"), "POST", path, {}, dict(data, ingredients=typed))
                    self.assertEqual(status, 400, answer)
                    self.assertIn(said, answer["error"])
        kept = db.recipe(rid)
        self.assertEqual((kept["ingredients"], kept["status"]), (["1 egg"], "preview"))

    def test_accepted_as_it_is_stored(self):
        """… not as it is shown: “Backpulver” for “Backin” would push the end of the line out."""
        line = "1 Pck. Backin für den Teig, " + "fein gesiebt und " * 15 + "mit den Erdnüssen"
        rid = db.save_recipe({"title": "Quibble pan", "ingredients": [line, "200 g Mehl"], "steps": ["Rühren."],
                              "status": "preview"})
        self.assertGreater(len(db.recipe(rid)["ingredients"][0]), ingredients.LINE_MAX)
        with mock.patch.object(api.plan, "check_who"):
            status, answer = api.handle(api.Caller(safe_who="Alex"), "POST", "/recipe/%d/accept" % rid, {}, {})
        self.assertEqual(status, 200, answer)
        self.assertTrue(db.recipe(rid)["ingredients"][0].endswith("mit den Erdnüssen"))

    def test_a_picture_for_every_step(self):
        addresses = ["https://a.example/%d.jpg" % i for i in range(ingredients.STEPS_MAX + 1)]
        with mock.patch.object(recipe_import.net, "fetch", return_value=(b"x" * 1001, "image/jpeg", "")):
            pictures = recipe_import._step_images_load(None, addresses, "https://a.example/")
        self.assertEqual([bool(picture) for picture in pictures], [True] * ingredients.STEPS_MAX + [False])

    def test_slow_step_pictures_leave_time_for_the_main_picture(self):
        clock = [1000.0]

        def slow(*_args, until, **_more):
            if clock[0] >= until:
                raise OSError("too late")
            clock[0] += 5
            return b"x" * 1001, "image/jpeg", ""
        most = recipe_import.STEP_IMAGES_TIME
        for until, seconds in ((1300, most), (1050, 50), (None, most)):
            clock[0] = 1000.0
            with mock.patch.object(recipe_import.net, "fetch", side_effect=slow), \
                    mock.patch.object(recipe_import.time, "monotonic", side_effect=lambda: clock[0]):
                pictures = recipe_import._step_images_load(None, ["https://a.example/1.jpg"] * 150, "", until)
            self.assertEqual((clock[0] - 1000, len(pictures)), (seconds, 150))

    def test_a_long_recipe_from_mealie(self):
        class Mealie:
            def items(self):
                return ["pan"]

            def recipe(self, _slug):
                return {"name": "Pan", "ingredients": ["1 egg"] * 201, "steps": ["Stir."]}
        mealie._expiry(Mealie(), "Alex")
        self.assertIn("part of it is missing", db.one("SELECT hint FROM recipes WHERE mealie_slug='pan'")["hint"])


@unittest.skipUnless(NODE, "node not installed")
class ChosenFiles(unittest.TestCase):
    def test_more_than_can_be_taken_is_said(self):
        """… and chosen anew while the first files are still being read: only the last choice counts."""
        r = go("""const c = make("first"), info = {}, picked = { files: [], reading: false }; let failed = 0;
c._fileRead = (d) => new Promise((ok, no) => { d.ok = () => ok(d.name); d.no = () => no(new Error("broken")); });
c._message = () => { failed += 1; };
const files = (n, name) => Array.from({ length: n }, (_, j) => ({ name: name + j }));
const pick = async (chosen) => {
  const p = c._filesPick(chosen, picked, info); chosen.forEach((d) => d.ok && d.ok()); await p;
  return [info.textContent, picked.files.length, picked.reading]; };
out.one = await pick(files(1, "a")); out.ten = await pick(files(10, "b"));
const first = files(3, "c"), second = files(5, "d"), p = c._filesPick(first, picked, info);
out.anew = await pick(second); first[0].no(); await p; out.late = [info.textContent, picked.files[0], failed];
const bad = files(1, "e"), q = c._filesPick(bad, picked, info); bad[0].no(); await q;
out.bad = [info.textContent, picked.files, picked.reading, failed];""")
        self.assertEqual(r, {
            "one": ["1 file selected – tap “Import”", 1, False],
            "ten": ["At most 8 photos/PDFs at once: only the first 8 of 10 are imported. Tap “Import”", 8, False],
            "anew": ["5 files selected – tap “Import”", 5, False],
            "late": ["5 files selected – tap “Import”", "d0", 0],
            "bad": ["", [], False, 1]})


if __name__ == "__main__":
    unittest.main()
