# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The allergies in the family on the printed recipe, in the PDF and from the voice assistant: at the ingredient and the
step, never whose; what could not be checked is said as clearly as in the app."""
import datetime
import os
import tempfile
import unittest
from unittest import mock

import api
import assist
import db
import i18n
import preferences
import recipe_print

MORE = ", and maybe something else."
MARK = " ⚠\u00a0allergy"
UNCHECKED = "Allergies cannot be fully checked right now – please check the ingredients yourself."
FITS_NOT = "Attention, this dish is not suitable for everyone because of an allergy."


class Base(unittest.TestCase):
    INGREDIENTS = ["## Sauce", "200 g tomatoes", "50 g parmesan"]
    STEPS = ["Cook the tomatoes.", "Add the parmesan.", "Sprinkle with peanuts.", "Eat. Info: Kiwi goes with it."]

    def setUp(self):
        db.reconnect(":memory:")
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        key = mock.patch.object(preferences, "KEY", os.path.join(folder.name, "v.key"))
        key.start()
        self.addCleanup(key.stop)
        assist._cook.clear()
        i18n.apply("en")
        self.addCleanup(i18n.apply, None)

    def recipe(self, ingredients=INGREDIENTS, steps=STEPS):
        return db.save_recipe({"title": "Quibble pan", "ingredients": ingredients, "steps": steps, "servings": 2})

    def allergies(self, *values):
        for value in values:
            preferences.enter("Quibbelanna", "allergy", value)


class Printed(Base):
    def sheet(self, recipe_id):
        return api._recipe_document(recipe_id, None)[0]

    def test_marked_at_the_ingredient_and_the_step(self):
        self.allergies("parmesan", "peanuts", "kiwi")
        sheet = self.sheet(self.recipe())
        self.assertEqual(sheet["marked"], {"ingredients": [2], "steps": [1, 2], "info": [0]})
        self.assertEqual(sheet["step_needs"][1], ["50 g parmesan" + MARK])
        html = recipe_print.html(sheet, "en")
        marked = '<b> <span class="sign">' + recipe_print._SIGN + "\u00a0allergy</span></b>"     # never apart
        for line in ("50 g parmesan", "Add the parmesan.", "Sprinkle with peanuts.", "Kiwi goes with it."):
            self.assertIn(line + marked, html)
        self.assertIn("<li>200 g tomatoes</li>", html)
        self.assertNotIn("Quibbelanna", html)
        self.assertNotIn("⚠", html)                                                # drawn, as a font may lack the sign

    def test_the_date_is_always_there(self):
        """Also without any allergy: one entered later is not on the paper. But then nothing sounds like a warning."""
        recipe_id, today = self.recipe(), "04.03.2027"
        clock = mock.patch.object(recipe_print, "datetime", wraps=datetime)
        clock.start().date.today.return_value = datetime.date(2027, 3, 4)
        self.addCleanup(clock.stop)
        [(note, warns)] = self.sheet(recipe_id)["allergy_notes"]
        self.assertTrue(note.startswith("Allergies as of %s – " % today))
        self.assertFalse(warns)
        self.allergies("parmesan")
        [(note, warns)] = self.sheet(recipe_id)["allergy_notes"]
        self.assertTrue(note.startswith("⚠ allergy: someone in the family must not eat this. As of %s – " % today))

    def test_what_could_not_be_checked_or_placed(self):
        self.allergies("parmesan")
        recipe_id = self.recipe()
        with mock.patch.object(preferences, "marks", side_effect=RuntimeError("odd")), \
                mock.patch("traceback.print_exc"):
            sheet = self.sheet(recipe_id)
        self.assertEqual(sheet["allergy_notes"][0], ("⚠ " + UNCHECKED, True))
        self.assertIn("<b><span", recipe_print.html(sheet))
        self.assertIn(UNCHECKED.removeprefix("Allergies"), recipe_print.html(sheet))
        sheet = recipe_print.sheet({**db.recipe(recipe_id), "allergy": {"more": True}})
        self.assertEqual(sheet["allergy_notes"][0], ("⚠ not suitable for everyone (allergy)", True))
        # a sheet made without the check does not look as if all were well
        self.assertEqual(recipe_print.sheet(db.recipe(recipe_id))["allergy_notes"][0], ("⚠ " + UNCHECKED, True))

    def test_the_drawn_pages(self):
        self.allergies("tomatoes", "sauce", "kiwi")
        recipe_id, written = self.recipe(), []
        real = recipe_print._write

        def write(draw, x, y, text, font, color):
            written.append(text)
            real(draw, x, y, text, font, color)
        with mock.patch.object(recipe_print, "_write", side_effect=write), \
                mock.patch.object(recipe_print, "_column", wraps=recipe_print._column) as column:
            recipe_print.pages(self.sheet(recipe_id), 60)
        blocks = [block for call in column.call_args_list for block in call.args[4]]
        self.assertEqual([bold for text, _size, bold, *_rest in blocks if str(text).startswith(("200 g", "50 g"))],
                         [True, False])
        drawn = " ".join(written)
        for line in ("Sauce", "200 g tomatoes", "Cook the tomatoes.", "Kiwi goes with it."):
            self.assertIn(line + MARK, drawn)
        self.assertIn("As of ", drawn)

    def test_the_sign_is_drawn(self):
        from PIL import Image, ImageDraw
        page = Image.new("L", (60, 40), 255)
        font = recipe_print._font(24)
        with mock.patch.object(ImageDraw.ImageDraw, "text") as text:
            recipe_print._write(ImageDraw.Draw(page), 0, 0, "⚠", font, "#000000")
        self.assertEqual([call.args[1] for call in text.call_args_list], ["", ""])        # never asked of the font
        left, top, right, foot = page.point(lambda value: 255 - value).getbbox()
        self.assertLessEqual(right, font.getlength("⚠") + 1)                              # as wide as it was measured
        self.assertGreater(min(right - left, foot - top), 8)
        with mock.patch.object(ImageDraw.ImageDraw, "text") as text:                      # and the word stands behind it
            recipe_print._write(ImageDraw.Draw(page), 0, 0, "a⚠\u00a0b", font, "#000000")
        (first, _a), (second, word) = (call.args for call in text.call_args_list)
        self.assertEqual((first[0], word), (0, " b"))
        self.assertAlmostEqual(second[0], font.getlength("a") + font.getlength("⚠"), 3)

    def test_what_stands_behind_a_sign_is_escaped(self):
        self.assertIn("&lt;b&gt;&amp;", recipe_print._with_sign("⚠<b>&"))


class Spoken(Base):
    def ask(self, intent, speaker=("person", "Quibbelbert"), **more):
        return assist.answer({"intent": intent, "language": "en", "device": "kitchen", **more}, None, speaker)["answer"]

    def test_as_cooking_starts_and_at_the_step(self):
        self.allergies("parmesan", "peanuts", "kiwi")
        self.recipe()
        start = self.ask("cook", dish="Quibble pan")
        dish = "Attention, allergy: 50 grams parmesan" + MORE + " " + FITS_NOT
        self.assertIn(dish + " Step 1 of 4: Cook the tomatoes.", start)
        self.assertTrue(start.endswith("Cook the tomatoes."))                      # nothing of it in the first step
        self.assertEqual(self.ask("next"), "Step 2 of 4: Add the parmesan. "
                                           "Attention, allergy: 50 grams parmesan" + MORE)
        self.assertEqual(self.ask("next"), "Step 3 of 4: Sprinkle with peanuts. Attention, allergy in this step.")
        self.assertTrue(self.ask("next").endswith("Kiwi goes with it. Attention, allergy in this step."))
        self.assertNotIn("Quibbelanna", start)

    def test_the_named_ingredients_never_pass_for_all(self):
        """A step can name more than the list: what is said must not sound complete."""
        self.allergies("fish", "peanuts")
        self.recipe(["2 tbsp fish sauce"], ["Stir.", "Add the fish, the fish sauce and peanuts."])
        said = "Attention, allergy: 2 tablespoons fish sauce, and maybe something else."
        self.assertIn(said, self.ask("cook", dish="Quibble pan"))
        self.assertTrue(self.ask("next").endswith(said))

    def test_what_stands_in_brackets_is_said(self):
        self.allergies("peanuts")
        self.recipe(["1 bag muesli (with peanuts)", "(peanuts)"], ["Stir."])
        start = self.ask("cook", dish="Quibble pan")
        self.assertIn("Attention, allergy: 1 bag muesli, with peanuts and peanuts" + MORE, start)
        with mock.patch.object(assist, "_ingredient_speak", return_value=None):
            self.assertIn(FITS_NOT, self.ask("cook", dish="Quibble pan"))

    def test_no_place_to_name(self):
        recipe_id = self.recipe()
        with mock.patch.object(preferences, "marks", return_value={"more": True}):
            self.assertIn(" " + FITS_NOT + " Step 1", self.ask("cook", dish="Quibble pan"))
        db.run("DELETE FROM recipes WHERE id=?", recipe_id)                 # deleted while cooking
        self.assertIn("Nothing is being cooked right now", self.ask("next"))

    def test_the_dish_of_the_speaker_is_deleted(self):
        """Another one is open on the screen: the voice goes on with that one, and warns."""
        self.allergies("parmesan")
        gone = self.recipe(["1 carrot"], ["Stir.", "Bake."])
        self.ask("cook", dish="Quibble pan")
        page = {"recipe_id": self.recipe(), "step": 0, "action": "open"}
        assist.ui_cooking("Quibbelbert", page)
        db.run("DELETE FROM recipes WHERE id=?", gone)
        self.assertTrue(self.ask("next").startswith("Attention, allergy: 50 grams parmesan" + MORE + " Step 2 of 4"))

    def test_a_heading_is_named_and_nothing_is_said_without_an_allergy(self):
        self.recipe(["## Kiwi sauce", "1 apple"], ["Stir."])
        self.assertNotIn("Attention", self.ask("cook", dish="Quibble pan"))
        self.allergies("kiwi")
        self.assertIn("Attention, allergy: Kiwi sauce" + MORE, self.ask("cook", dish="Quibble pan"))

    def test_started_on_the_screen_said_once(self):
        self.allergies("parmesan")
        recipe_id = self.recipe()
        page = {"recipe_id": recipe_id, "step": 0}
        assist.ui_cooking("Quibbelbert", {**page, "action": "open"})
        self.assertTrue(self.ask("retry").startswith("Attention, allergy: 50 grams parmesan" + MORE + " Step 1 of 4"))
        # the page says where it is: no new start
        assist.ui_cooking("Quibbelbert", {**page, "action": "step"})
        self.assertTrue(self.ask("retry").startswith("Step 1 of 4"))
        # opened again: another cook may stand there
        assist.ui_cooking("Quibbelbert", {**page, "action": "open"})
        self.assertTrue(self.ask("retry").startswith("Attention"))

    def test_said_again_for_another_dish_and_after_hours(self):
        self.allergies("parmesan")
        first, second = self.recipe(), self.recipe()
        for recipe_id, later in ((second, 0), (first, assist.COOK_APPLIES + 60)):
            with self.subTest(later=later):
                assist.ui_cooking("Quibbelbert", {"recipe_id": first, "step": 0, "action": "open"})
                self.ask("retry")
                now = assist.time.time()
                with mock.patch.object(assist.time, "time", return_value=now + later):
                    assist.ui_cooking("Quibbelbert", {"recipe_id": recipe_id, "step": 0, "action": "step"})
                    said = self.ask("retry")
                self.assertTrue(said.startswith("Attention, allergy: 50 grams parmesan" + MORE + " Step 1"))

    def test_started_by_voice_with_the_page_open(self):
        self.allergies("parmesan")
        recipe_id = self.recipe()
        self.ask("cook", dish="Quibble pan")
        assist.ui_cooking("Quibbelbert", {"recipe_id": recipe_id, "step": 0, "action": "open"})
        self.assertTrue(self.ask("next").startswith("Step 2 of 4"))

    def test_what_the_kitchen_heard_is_said_again_on_a_phone(self):
        """The page of the person with the phone moved along, but they have not heard the warning."""
        self.allergies("parmesan")
        page = {"recipe_id": self.recipe(), "step": 0, "action": "open"}
        kitchen, phone = ("household", None), {"speaker": ("read", "Quibbelbert"), "device": "phone"}
        self.ask("cook", kitchen, dish="Quibble pan")
        assist.ui_cooking("Quibbelbert", page)
        self.assertTrue(self.ask("next", kitchen).startswith("Step 2 of 4"))
        self.assertTrue(self.ask("next", **phone).startswith("Attention, allergy: 50 grams parmesan" + MORE + " Step 3"))
        self.assertTrue(self.ask("retry", **phone).startswith("Step 3 of 4"))

    def test_every_speaker_that_knows_nobody_says_it(self):
        self.allergies("parmesan")
        assist.ui_cooking("Quibbelbert", {"recipe_id": self.recipe(), "step": 0, "action": "open"})
        household = {"speaker": ("household", None)}
        for device, step in (("kitchen", 2), ("living room", 3)):
            said = self.ask("next", device=device, **household)
            self.assertTrue(said.startswith("Attention, allergy: 50 grams parmesan" + MORE + " Step %d" % step), said)
            self.assertTrue(self.ask("retry", device=device, **household).startswith("Step %d" % step))

    def test_a_warning_given_in_part_is_completed(self):
        self.allergies("parmesan", "tomatoes")
        self.recipe()
        whole = preferences.marks_or_unknown
        with mock.patch.object(preferences, "marks_or_unknown", side_effect=lambda r: {"ingredients": [2], "unknown": True}):
            start = self.ask("cook", dish="Quibble pan")
            self.assertIn("Attention, allergy: 50 grams parmesan" + MORE + " " + UNCHECKED, start)
            self.assertTrue(self.ask("retry").startswith("Step 1"))
        self.assertIs(preferences.marks_or_unknown, whole)
        self.assertTrue(self.ask("retry").startswith("Attention, allergy: 200 grams tomatoes and 50 grams parmesan" + MORE + " Step 1"))
        self.assertTrue(self.ask("retry").startswith("Step 1"))

    def test_what_is_found_while_the_check_is_still_incomplete(self):
        self.allergies("parmesan")
        self.recipe()
        for marks, said in (({"unknown": True}, UNCHECKED + " Step 1"),
                            ({"ingredients": [2], "unknown": True}, "Attention, allergy: 50 grams parmesan" + MORE + " Step 1"),
                            ({"ingredients": [2], "unknown": True}, "Step 1")):
            with mock.patch.object(preferences, "marks_or_unknown", return_value=marks):
                if not assist._cook:
                    self.assertIn(said, self.ask("cook", dish="Quibble pan"))
                else:
                    self.assertTrue(self.ask("retry").startswith(said))

    def test_not_said_again_once_the_page_is_closed(self):
        self.allergies("parmesan")
        page, kitchen = {"recipe_id": self.recipe(), "step": 0}, ("household", None)
        with mock.patch.object(preferences, "_snapshot", side_effect=OSError("no key")):
            self.assertIn(UNCHECKED, self.ask("cook", kitchen, dish="Quibble pan"))
        assist.ui_cooking("Quibbelbert", {**page, "action": "open"})
        self.assertTrue(self.ask("next", kitchen).startswith("Attention, allergy: 50 grams parmesan"))
        assist.ui_cooking("Quibbelbert", {**page, "action": "close"})
        self.assertTrue(self.ask("retry", kitchen).startswith("Step 2 of 4"))

    def test_not_fully_checked_is_said_once(self):
        self.allergies("parmesan")
        self.recipe()
        with mock.patch.object(preferences, "_snapshot", side_effect=OSError("no key")):
            self.assertIn(" " + UNCHECKED + " Step 1", self.ask("cook", dish="Quibble pan"))
            self.assertEqual(self.ask("next"), "Step 2 of 4: Add the parmesan.")
        self.ask("cook", dish="Quibble pan")
        with mock.patch.object(preferences, "_snapshot", side_effect=OSError("no key")):         # fails only later on
            self.assertEqual(self.ask("next"), UNCHECKED + " Step 2 of 4: Add the parmesan.")
            self.assertTrue(self.ask("next").startswith("Step 3 of 4"))
        self.assertTrue(self.ask("next").startswith("Step 4 of 4"))        # the dish was named at the start

    def test_not_fully_checked_is_not_said_at_every_step_of_the_page(self):
        self.allergies("parmesan")
        page = {"recipe_id": self.recipe(), "step": 0}
        assist.ui_cooking("Quibbelbert", {**page, "action": "open"})
        with mock.patch.object(preferences, "_snapshot", side_effect=OSError("no key")):
            self.assertTrue(self.ask("retry").startswith(UNCHECKED))
            assist.ui_cooking("Quibbelbert", {**page, "action": "step"})
            self.assertTrue(self.ask("retry").startswith("Step 1 of 4"))

    def test_what_the_kitchen_heard_is_said_again_on_a_phone(self):
        """The page of the person with the phone moved along, but they have not heard the warning."""
        self.allergies("parmesan")
        page = {"recipe_id": self.recipe(), "step": 0, "action": "open"}
        kitchen, phone = ("household", None), {"speaker": ("read", "Quibbelbert"), "device": "phone"}
        self.ask("cook", kitchen, dish="Quibble pan")
        assist.ui_cooking("Quibbelbert", page)
        self.assertTrue(self.ask("next", kitchen).startswith("Step 2 of 4"))
        self.assertTrue(self.ask("next", **phone).startswith("Attention, allergy: 50 grams parmesan" + MORE + " Step 3"))
        self.assertTrue(self.ask("retry", **phone).startswith("Step 3 of 4"))

    def test_every_speaker_that_knows_nobody_says_it(self):
        self.allergies("parmesan")
        assist.ui_cooking("Quibbelbert", {"recipe_id": self.recipe(), "step": 0, "action": "open"})
        household = {"speaker": ("household", None)}
        for device, step in (("kitchen", 2), ("living room", 3)):
            said = self.ask("next", device=device, **household)
            self.assertTrue(said.startswith("Attention, allergy: 50 grams parmesan" + MORE + " Step %d" % step), said)
            self.assertTrue(self.ask("retry", device=device, **household).startswith("Step %d" % step))

    def test_a_warning_given_in_part_is_completed(self):
        self.allergies("parmesan", "tomatoes")
        self.recipe()
        in_part = {"ingredients": [2], "unknown": True}
        with mock.patch.object(preferences, "marks_or_unknown", return_value=in_part):
            start = self.ask("cook", dish="Quibble pan")
            self.assertIn("Attention, allergy: 50 grams parmesan" + MORE + " " + UNCHECKED, start)
            self.assertTrue(self.ask("retry").startswith("Step 1"))
        both = "Attention, allergy: 200 grams tomatoes and 50 grams parmesan" + MORE
        self.assertTrue(self.ask("retry").startswith(both + " Step 1"))
        self.assertTrue(self.ask("retry").startswith("Step 1"))

    def test_what_is_found_while_the_check_is_still_incomplete(self):
        self.allergies("parmesan")
        self.recipe()
        found = "Attention, allergy: 50 grams parmesan" + MORE
        for marks, said in (({"unknown": True}, UNCHECKED + " Step 1"),
                            ({"ingredients": [2], "unknown": True}, found + " Step 1"),
                            ({"ingredients": [2], "unknown": True}, "Step 1")):
            with mock.patch.object(preferences, "marks_or_unknown", return_value=marks):
                if not assist._cook:
                    self.assertIn(said, self.ask("cook", dish="Quibble pan"))
                else:
                    self.assertTrue(self.ask("retry").startswith(said))

    def test_not_said_again_once_the_page_is_closed(self):
        self.allergies("parmesan")
        page, kitchen = {"recipe_id": self.recipe(), "step": 0}, ("household", None)
        with mock.patch.object(preferences, "_snapshot", side_effect=OSError("no key")):
            self.assertIn(UNCHECKED, self.ask("cook", kitchen, dish="Quibble pan"))
        assist.ui_cooking("Quibbelbert", {**page, "action": "open"})
        self.assertTrue(self.ask("next", kitchen).startswith("Attention, allergy: 50 grams parmesan"))
        assist.ui_cooking("Quibbelbert", {**page, "action": "close"})
        self.assertTrue(self.ask("retry", kitchen).startswith("Step 2 of 4"))

    def test_a_check_that_fails_anew_is_said_anew(self):
        self.allergies("parmesan")
        self.recipe()
        self.ask("cook", dish="Quibble pan")
        for _time in range(2):
            with mock.patch.object(preferences, "_snapshot", side_effect=OSError("no key")):
                self.assertTrue(self.ask("retry").startswith(UNCHECKED + " Step 1"))
                self.assertTrue(self.ask("retry").startswith("Step 1"))
            self.assertTrue(self.ask("retry").startswith("Step 1"))

    def test_turned_on_the_screen_while_the_voice_still_checks(self):
        self.allergies("parmesan")
        page = {"recipe_id": self.recipe(), "step": 0}
        assist.ui_cooking("Quibbelbert", {**page, "action": "open"})
        check = preferences.marks_or_unknown

        def turned(recipe):
            assist.ui_cooking("Quibbelbert", {**page, "action": "step"})
            return check(recipe)
        with mock.patch.object(preferences, "marks_or_unknown", side_effect=turned):
            self.assertTrue(self.ask("retry").startswith("Attention"))
        self.assertTrue(self.ask("retry").startswith("Step 1 of 4"))

    def test_what_could_not_be_checked_as_cooking_started_is_said_later(self):
        self.allergies("parmesan")
        self.recipe(["## Parmesan crust", "1 apple"], ["Stir.", "Bake."])
        with mock.patch.object(preferences, "_snapshot", side_effect=OSError("no key")):
            self.assertNotIn("Attention", self.ask("cook", dish="Quibble pan"))
        self.assertTrue(self.ask("next").startswith("Attention, allergy: Parmesan crust" + MORE))
        self.assertTrue(self.ask("back").startswith("Step 1"))
