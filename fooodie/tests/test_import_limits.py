# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""What an import cannot take is said, never left out without a word."""
import threading
import unittest
from unittest import mock

import api
import db
import i18n
import ingredients
import mealie
import plan
import recipe_import


class LongRecipe(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        i18n.apply("en")
        self.addCleanup(i18n.apply, None)

    def imported(self, lines, steps, hint, **more):
        recipe = {"title": "Quibble pan", "ingredients": lines, "steps": steps, "source": None, "servings": 4,
                  "minutes": 5, "image": None, "hint": hint, **more}
        job = db.run("INSERT INTO imports (text, who, status, ts) VALUES ('text', 'Alex', 'open', 0)")
        with mock.patch.object(recipe_import, "off_pasted", return_value=recipe), \
                mock.patch.object(api.classify, "trigger"), mock.patch.object(api.filters, "trigger"):
            api._import_job(job, db.one("SELECT * FROM imports WHERE id=?", job))
        return db.recipe(db.one("SELECT MAX(id) i FROM recipes")["i"])

    def test_what_does_not_fit_is_said(self):
        for lines, steps, partly in ((201, 1, ["length"]), (1, 151, ["length"]), (200, 150, [])):
            with self.subTest(lines=lines, steps=steps):
                recipe = self.imported(["%d g quibble%d" % (i + 1, i) for i in range(lines)] + [" "],
                                       ["Stir %d." % i for i in range(steps)], "Checked.")
                self.assertEqual((len(recipe["ingredients"]), len(recipe["steps"])), (min(lines, 200), min(steps, 150)))
                self.assertEqual((recipe["read_partly"], recipe["hint"]), (partly, "Checked."))

    def test_a_shortened_ingredient_is_said(self):
        """What is cut off could be the allergen: also of a line joined from two."""
        long = "200 g " + "rice, " * 60 + "peanuts"
        for lines, partly in (([long], ["length"]), (["1 egg", long[:300]], []),
                              (["3 EL rote", "vegane " + "Paste " * 49], ["length"]),
                              (["1 Pck. Backin für den Teig, " + "fein gesiebt und " * 15 + "mit den Erdnüssen",
                                "200 g Mehl"], ["length"])):
            with self.subTest(lines=lines):
                recipe = self.imported(lines, ["Stir."], "Checked.")
                self.assertLessEqual(max(map(len, recipe["ingredients"])), ingredients.LINE_MAX)
                self.assertEqual(recipe["read_partly"], partly)

    def test_a_heading_that_grows_when_it_is_stored(self):
        """“#Sauce” is stored as “## Sauce”: two characters more, and the end of the line would be cut."""
        for start, fits in (("#", 298), ("##", 299), ("## ", 300)):
            sauce = start + "Sauce " * 60
            for length, partly in ((fits, []), (fits + 1, ["length"])):
                line = sauce[:length - 8] + " peanuts"
                with self.subTest(start=start, length=length):
                    recipe = self.imported([line, "1 egg"], ["Stir."], "Checked.")
                    self.assertEqual(recipe["read_partly"], partly)
                    typed = {"title": "Pan", "ingredients": [line, "1 egg"]}
                    if partly:
                        with self.assertRaisesRegex(plan.Error, "too long"):
                            api.recipe_new(typed)
                    else:
                        self.assertTrue(api.recipe_new(typed)["ingredients"][0].endswith(" peanuts"))

    def test_by_hand_it_is_refused(self):
        """… while the one who typed it is still there to shorten it."""
        long, many = ["200 g " + "rice, " * 60 + "peanuts"], ["1 egg"] * 201
        long_step = ["Stir. " * 4000 + "Add the peanuts."]
        self.assertEqual(api.recipe_new({"title": "Pan", "ingredients": ["1 egg"] * 199 + ["x" * 300]})["ingredients"][-1],
                         "x" * 300)
        rid = db.save_recipe({"title": "Quibble pan", "ingredients": ["1 egg"], "steps": ["Stir."], "status": "preview"})
        for kind, typed, said in (
                ("ingredients", long, "This ingredient is too long, at most 300 characters fit: 200 g rice"),
                ("ingredients", many, "at most 200 ingredients"),
                ("steps", long_step, "This step is too long, at most 20000 characters fit: Stir."),
                ("steps", ["Stir."] * 151, "at most 150 steps")):
            for path, data in (("/recipe/new", {"title": "Pan", "ingredients": ["1 egg"]}), ("/recipe/%d/edit" % rid, {}),
                               ("/recipe/%d/accept" % rid, {})):
                with self.subTest(path=path, said=said), mock.patch.object(api.plan, "check_who"):
                    status, answer = api.handle(api.Caller(safe_who="Alex"), "POST", path, {},
                                                {**data, kind: typed})
                    self.assertEqual(status, 400, answer)
                    self.assertIn(said, answer["error"])
        kept = db.recipe(rid)
        self.assertEqual((kept["ingredients"], kept["steps"], kept["status"]), (["1 egg"], ["Stir."], "preview"))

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

    def test_step_pictures_are_made_small_before_the_lock(self):
        """… of the pictures: whoever saves a recipe meanwhile does not wait for them."""
        free = []

        def small(images):
            other = threading.Thread(target=lambda: free.append(recipe_import.PICTURES.acquire(blocking=False)
                                                                and recipe_import.PICTURES.release() is None))
            other.start()
            other.join()
            return [None] * len(images)
        with mock.patch.object(recipe_import, "step_images_small", side_effect=small):
            self.imported(["1 egg"], ["Stir."], None, step_images=[b"x"])
            rid = db.save_recipe({"title": "Pan", "ingredients": ["1 egg"], "steps": ["Stir."],
                                  "source": "https://a.example/pan"})
            db.run("UPDATE recipes SET step_images='[]' WHERE id<>?", rid)
            with mock.patch.object(recipe_import, "step_images_by_page", return_value=[b"x"]):
                api.step_images_once()
        self.assertEqual(free, [True, True])

    def test_accepted_while_the_step_pictures_are_made_small(self):
        """… an entry from Mealie is no longer replaced: what was typed in would be lost."""
        url = "https://a.example/pan"
        rid = db.save_recipe({"title": "Pan", "ingredients": ["1 egg", "peanuts by hand"], "steps": ["Stir."],
                              "source": url, "mealie_slug": "pan", "status": "import_error"})
        recipe = {"title": "Pan", "ingredients": ["1 egg"], "steps": ["Stir."], "source": url, "image": None,
                  "step_images": [b"x"]}

        def small(images):
            db.run("UPDATE recipes SET status='ok' WHERE id=?", rid)
            return [None] * len(images)
        job = db.run("INSERT INTO imports (url, auto, who, status, ts) VALUES (?, 1, 'Alex', 'open', 0)", url)
        with mock.patch.object(recipe_import, "import_recipe", return_value=recipe), \
                mock.patch.object(recipe_import, "step_images_small", side_effect=small), \
                mock.patch.object(api.classify, "trigger"), mock.patch.object(api.filters, "trigger"):
            api._import_job(job, db.one("SELECT * FROM imports WHERE id=?", job))
        self.assertEqual(db.recipe(rid)["ingredients"], ["1 egg", "peanuts by hand"])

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
        self.assertEqual(db.one("SELECT read_partly FROM recipes WHERE mealie_slug='pan'")["read_partly"], "length")


if __name__ == "__main__":
    unittest.main()
