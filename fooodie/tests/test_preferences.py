# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ratings, allergies/“I don't like” (encrypted) and duplicate recipes (1.14.0)."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["FOOODIE_VOTERS"] = "Alex Example,Sam Example,Kim Example"

import plan  # noqa: E402
import db as db  # noqa: E402
import preferences  # noqa: E402

try:
    import cryptography  # noqa: F401
    CRYPTO = True
except ImportError:
    CRYPTO = False

B, S, W = "Alex Example", "Sam Example", "Kim Example"


def recipe(title, ingr, source=None):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."], "source": source})


class Rating(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_stars(self):
        r = recipe("Gulasch", ["1 kg Rind"])
        preferences.rate(r, B, "2026-11-18", 5)
        preferences.rate(r, S, "2026-11-18", 3)
        self.assertEqual(preferences.rating(r), {"average": 4.0, "count": 2})
        preferences.rate(r, B, "2026-11-18", 0)                 # withdraw
        self.assertEqual(preferences.sections(), {r: 3.0})
        with self.assertRaises(ValueError):
            preferences.rate(r, B, "2026-11-18", 7)

    def test_duplicates_and_merge(self):
        a = recipe("Omas Gulasch", ["1 kg Rind"], "https://x.de/gulasch")
        b = recipe("Gulasch – schnell und einfach", ["1 kg Rind"], "https://x.de/gulasch")
        c = recipe("Linsensuppe", ["Linsen"])
        p = preferences.duplicates()
        self.assertEqual([(x["a"]["id"], x["b"]["id"], x["reason"]) for x in p], [(a, b, "gleiche Quelle")])
        d = (plan.today() + dt.timedelta(days=2)).isoformat()
        plan.suggest(d, b, B)
        preferences.rate(b, S, "2026-11-01", 4)
        preferences.merge(a, b)
        self.assertEqual(plan.winner_recipe(d), a)
        self.assertEqual(preferences.sections(), {a: 4.0})
        self.assertIsNone(db.one("SELECT 1 FROM recipes WHERE id=?", b))
        self.assertTrue(db.one("SELECT 1 FROM recipes WHERE id=?", c))


@unittest.skipUnless(CRYPTO, "cryptography fehlt")
class Preferences(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.k = mock.patch.object(preferences, "KEY", os.path.join(tempfile.mkdtemp(), "v.key"))
        self.k.start()

    def tearDown(self):
        self.k.stop()

    def test_encrypted_and_only_own(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        preferences.enter(W, "dislike", "Koriander")
        raw = db.all("SELECT value FROM preferences")
        self.assertFalse(any("nüsse" in r["value"].lower() or "korian" in r["value"].lower() for r in raw))
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertEqual(preferences.owned(B), [])
        with self.assertRaises(ValueError):
            preferences.enter(S, "allergy", "x")

    def test_hits(self):
        preferences.enter(S, "allergy", "Nüsse")
        t = preferences.hits({"ingredients": ["100 g gehackte Walnüsse", "1 Apfel"]})
        self.assertEqual(t["allergy"], {S})
        self.assertEqual(preferences.hits({"ingredients": ["1 Apfel"]})["allergy"], set())

    def test_ai_plan_lets_allergy_away(self):
        nut = recipe("Nusskuchen", ["200 g Haselnüsse", "3 Eier"])
        recipe("Linsensuppe", ["250 g Linsen", "1 Zwiebel"])
        recipe("Kartoffelsuppe", ["1 kg Kartoffeln", "1 Zwiebel"])
        preferences.enter(W, "allergy", "Haselnuss")
        start = (plan.today() + dt.timedelta(days=30)).isoformat()
        info = plan.ai_plan(B, start, 2)
        self.assertNotIn(nut, [t["recipe_id"] for t in info["days"]])
        u = plan.overview(start, 2)
        self.assertTrue(all(not v.get("fits_not") for t in u["days"] for v in t["suggestions"]))


if __name__ == "__main__":
    unittest.main()
