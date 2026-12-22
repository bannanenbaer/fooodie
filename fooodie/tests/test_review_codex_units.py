# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, finding 17): with mixed units (800 g of rice and 3 packages) the shopping list
and the pantry view compare the same – what is there in the minimum's unit."""
import unittest

import db
import pantry
from tests.test_pantry_more import A


class MixedUnits(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        pantry.setup()
        pantry.check_in({"ingredient": "reis", "amount": 800, "unit": "g"}, A)
        pantry.check_in({"ingredient": "reis", "amount": 1, "unit": "stk", "count": 3}, A)

    def view(self):
        return next(g for g in pantry.overview()["pantry"] if g["ingredient"] == "reis")

    def test_packages_minimum_counts_packages(self):
        pantry.min_set("reis", 5, "stk", A)                           # 3 packages there, 5 wanted
        self.assertEqual(pantry.low(), [{"ingredient": "reis", "missing": 2, "unit": "stk"}])
        g = self.view()
        self.assertTrue(g["low"])                                     # the view says so too (it said “enough” before)
        self.assertEqual(g["total"], {"amount": 3, "unit": "stk"})   # shown in the minimum's unit

    def test_grams_minimum_counts_grams(self):
        pantry.min_set("reis", 500, "g", A)
        self.assertEqual(pantry.low(), [])
        self.assertFalse(self.view()["low"])
        self.assertEqual(self.view()["total"], {"amount": 800, "unit": "g"})

    def test_no_minimum_and_a_missing_unit(self):
        self.assertEqual(self.view()["total"], {"amount": 800, "unit": "g"})    # the larger amount, as before
        pantry.min_set("reis", 1000, "ml", A)                                    # nothing in ml at all
        self.assertEqual(pantry.low(), [{"ingredient": "reis", "missing": 1000, "unit": "ml"}])
        self.assertTrue(self.view()["low"])
        self.assertEqual(self.view()["total"], {"amount": 800, "unit": "g"})

    def test_half_a_package_missing_buys_a_whole_one(self):
        import shopping
        pantry.min_set("reis", 5.5, "stk", A)                         # 3 there: 2.5 missing -> 3 packages
        res = shopping._finish([], remember=False)
        self.assertTrue(any(t.startswith("3") for t in res["items"]), res["items"])

    def test_an_unknown_unit_never_wins_the_display(self):
        db.run("INSERT INTO stock (ingredient, amount, unit) VALUES ('reis', 1000, NULL)")  # from old data, more than 800
        self.assertEqual(self.view()["total"], {"amount": 800, "unit": "g"})
