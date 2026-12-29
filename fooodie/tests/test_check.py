# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Findings of the full review (1.17.8) – so that they do not come back."""
import unittest

import ingredients as z
import plan


class Amounts(unittest.TestCase):
    def test_amounts(self):
        for t, amount, unit in [("ca. 200 g Mehl", 200, "g"), ("1.000 g Mehl", 1000, "g"), ("2 x 200 g Tofu", 400, "g"),
                                  ("1,5 x 200 g Tofu", 300, "g"), ("1½ × 200 g Tofu", 300, "g"),
                                  ("1/2 x 400 g Tofu", 200, "g"), ("2 X 200 g Tofu", 400, "g"),
                                  ("2 x 5 cm piece ginger", 2, "Stück"), ("1,5 x 2,5 cm Ingwer", 1.5, None),
                                  ("2 x 5 centímetros de jengibre", 2, None), ("2 x 5 milímetros jengibre", 2, None),
                                  ("2 x 5 Zentimeter Ingwer", 2, None), ("2 x 5 cms piece ginger", 2, "Stück"),
                                  ('2 x 5" piece ginger', 2, "Stück"), ("2 x 5-inch piece ginger", 2, "Stück"),
                                  ('2 x 6 "Bio" Eier', 12, None),
                                  ("2 x 5-6 cm Ingwer", 2, None), ("2 x 5 bis 6 cm Ingwer", 2, None),
                                  ("2 x 5 cm x 3 cm Ingwer", 2, None), ("2 x 3 x 4 cm Ingwer", 2, None),
                                  ("2 x 5 cl Rum", 100, "ml"), ("1/0 x 400 g Tofu", 400, "g"),
                                  ("1 1/0 x 400 g Tofu", None, None),
                                  ("0 x 400 g Tofu", 0, "g"),
                                  ("1 1/2 TL Salz", 1.5, "TL"), ("Ca. 1 Liter Wasser", 1000, "ml")]:
            with self.subTest(t):
                d = z.split(t)[0]
                self.assertEqual((d["amount"], d["unit"]), (amount, unit), t)


class DishKinds(unittest.TestCase):
    def test_word_bounds(self):
        # there used to be an invisible backspace character instead of \\b here – “Dal” and “Wok” were never recognised
        pattern = dict(plan.DISH_KINDS)
        import re
        self.assertTrue(re.search(pattern["Curry"], "linsen-dal", re.I))
        self.assertTrue(re.search(pattern["Pfanne/Wok"], "hähnchen im wok", re.I))
        with open(plan.__file__, "rb") as f:
            self.assertNotIn(b"\x08", f.read())


class OnlyPost(unittest.TestCase):
    def test_get_deletes_not(self):
        import db as db
        import server
        db.reconnect(":memory:")
        rid = db.run("INSERT INTO recipes (title, status) VALUES (?,?)", "Bleibt", "ok")
        cls = [c for c in vars(server).values() if isinstance(c, type) and hasattr(c, "_api")][0]
        h = cls.__new__(cls)
        for act in ("delete", "discard", "accept", "new_import"):
            with self.subTest(act):
                with self.assertRaises(plan.Error):
                    h._api("GET", "/recipe/%d/%s" % (rid, act), {"who": "Alex Example"}, {})
        self.assertIsNotNone(db.one("SELECT id FROM recipes WHERE id=?", rid))


if __name__ == "__main__":
    unittest.main()
