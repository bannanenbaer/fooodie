# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Findings of the full review (1.17.8) – so that they do not come back."""
import os
import sys
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
import ingredients as z  # noqa: E402
import plan  # noqa: E402


class Amounts(unittest.TestCase):
    def test_amounts(self):
        for t, amount, unit in [("ca. 200 g Mehl", 200, "g"), ("1.000 g Mehl", 1000, "g"), ("2 x 200 g Tofu", 400, "g"),
                                  ("1 1/2 TL Salz", 1.5, "TL"), ("Ca. 1 Liter Wasser", 1000, "ml")]:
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
            with self.assertRaises(plan.Error):
                h._api("GET", "/recipe/%d/%s" % (rid, act), {"who": "Alex Example"}, {})
        self.assertIsNotNone(db.one("SELECT id FROM recipes WHERE id=?", rid))


if __name__ == "__main__":
    unittest.main()
