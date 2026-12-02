# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Translating a recipe on request: amounts stay, the number of lines stays, otherwise ask once more and then an error."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "en")

import recipe_translate as RU  # noqa: E402

RECIPE = {"title": "Chicken curry", "ingredients": ["## For the sauce", "500 g chicken", "1.5 tbsp curry powder", "salt"],
          "steps": ["Fry the chicken for 5 minutes.", "Add curry and simmer at 180 °C for 20 minutes."]}
GOOD = {"title": "Curry de pollo", "ingredients": ["## Para la salsa", "500 g de pollo", "1,5 cucharadas de curry en polvo", "sal"],
       "steps": ["Fríe el pollo 5 minutos.", "Añade el curry y cuece a 180 °C durante 20 minutos."]}


class Translate(unittest.TestCase):
    def test_good_answer(self):
        ask = []
        x = RU.translate(RECIPE, "es", question=lambda p: ask.append(p) or GOOD)
        self.assertEqual(x["title"], "Curry de pollo")
        self.assertEqual(x["ingredients"][2], "1,5 cucharadas de curry en polvo")
        self.assertEqual(len(ask), 1)
        self.assertIn("Spanish", ask[0])

    def test_wrong_amount_becomes_asked(self):
        bad = dict(GOOD, ingredients=["## Para la salsa", "0,5 kg de pollo", "1,5 cucharadas de curry", "sal"])
        answer = [bad, GOOD]
        ask = []
        x = RU.translate(RECIPE, "es", question=lambda p: ask.append(p) or answer.pop(0))
        self.assertEqual(x["ingredients"][1], "500 g de pollo")
        self.assertIn("previous answer", ask[1])

    def test_twice_wrong_gives_error(self):
        short = dict(GOOD, steps=["Fríe y cuece."])
        with self.assertRaises(RU.Error):
            RU.translate(RECIPE, "es", question=lambda p: short)

    def test_subheading_stays(self):
        without = dict(GOOD, ingredients=["Para la salsa"] + GOOD["ingredients"][1:])
        self.assertTrue(RU.verify(RECIPE, without))

    def test_unknown_language(self):
        with self.assertRaises(RU.Error):
            RU.translate(RECIPE, "xx", question=lambda p: GOOD)

    def test_ai_error(self):
        def broken(p):
            raise RuntimeError("offline")
        with self.assertRaises(RU.Error):
            RU.translate(RECIPE, "de", question=broken)


if __name__ == "__main__":
    unittest.main()
