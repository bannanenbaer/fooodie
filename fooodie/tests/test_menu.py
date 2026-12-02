# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Menu: starter, side, dessert for the day's dish – in the plan and on the shopping list."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["FOOODIE_VOTERS"] = "Alex Example,Sam Example,Kim Example"

import shopping  # noqa: E402
import plan  # noqa: E402
import db as db  # noqa: E402

B = "Alex Example"


def recipe(title, ingr):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."]})


class Menu(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        self.d = (plan.today() + dt.timedelta(days=1)).isoformat()
        self.main = recipe("Gulasch", ["500 g Rindergulasch"])
        self.dessert = recipe("Tiramisu", ["250 g Mascarpone"])
        plan.suggest(self.d, self.main, B)

    def test_courses_in_day(self):
        plan.course_add(self.d, "dessert", B, recipe_id=self.dessert)
        plan.course_add(self.d, "side", B, text="Reis")
        plan.course_add(self.d, "starter", B, text="Salat")
        g = plan.day(self.d)["courses"]
        self.assertEqual([(x["kind"], x["title"]) for x in g], [("starter", "Salat"), ("side", "Reis"), ("dessert", "Tiramisu")])
        plan.course_add(self.d, "dessert", B, text="Obst")        # dessert: only one, it is replaced
        self.assertEqual([x["title"] for x in plan.courses(self.d) if x["kind"] == "dessert"], ["Obst"])
        plan.course_remove(plan.courses(self.d)[0]["id"], B)
        self.assertEqual(len(plan.courses(self.d)), 2)

    def test_checks(self):
        with self.assertRaises(plan.Error):
            plan.course_add(self.d, "hauptgang", B, text="x")
        with self.assertRaises(plan.Error):
            plan.course_add(self.d, "side", B)
        with self.assertRaises(plan.Error):
            plan.course_add(self.d, "side", "Kiosk", text="Reis")

    def test_shopping_list_with_menu(self):
        plan.course_add(self.d, "dessert", B, recipe_id=self.dessert)
        plan.course_add(self.d, "side", B, text="200 g Reis")
        found = shopping.compute([], days=3)["items"]
        self.assertTrue(any("Mascarpone" in x for x in found), found)
        self.assertTrue(any("Reis" in x for x in found), found)
        # added later: goes on next time, known items not twice
        plan.course_add(self.d, "starter", B, text="1 Gurke")
        l2 = shopping.compute([], days=3)["items"]
        self.assertTrue(any("Gurke" in x for x in l2), l2)
        self.assertFalse(any("Mascarpone" in x for x in l2), l2)


if __name__ == "__main__":
    unittest.main()
