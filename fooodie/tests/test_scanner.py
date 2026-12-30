# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Barcode scanner on the wall tablet (1.15.0): mapping, unknown code, double scan, pantry, list."""
import unittest
from unittest import mock

import db as db
import pantry
import scanner
import server

MILK, BISCUIT, NOTHING = "4008452011003", "4000000000017", "4000000000024"


def off(answer):
    """Stand-in for Open Food Facts: counts the requests."""
    fetches = []

    def search(ean):
        fetches.append(ean)
        name = answer.get(ean, "")
        return {"ean": ean, "name": name, "brand": "", "ingredient": pantry.ingredient_by(name) if name else "",
                "amount": 1, "unit": "stk", "shelf_life_days": None}
    return search, fetches


class Scanner(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        pantry.setup()
        scanner._last_used.clear()

    def test_mapping_becomes_remembered(self):
        search, fetches = off({MILK: "Weihenstephan H-Milch 3,5 %"})
        a = scanner.detect(MILK, search)
        self.assertEqual(a["text"], "Milch")          # ingredient from the catalogue instead of the brand name
        self.assertTrue(a["known"])
        b = scanner.detect(MILK, search)            # second time: from our own database, without internet
        self.assertEqual(b["text"], "Milch")
        self.assertEqual(fetches, [MILK])

    def test_product_name_if_no_ingredient(self):
        search, _ = off({BISCUIT: "Leibniz Butterkeks"})
        self.assertIn("Butterkeks", scanner.detect(BISCUIT, search)["text"])

    def test_unknown_code_and_rename_later(self):
        search, _ = off({})
        a = scanner.detect(NOTHING, search)
        self.assertFalse(a["known"])
        self.assertEqual(a["text"], "Unbekannter Artikel (EAN %s)" % NOTHING)
        self.assertEqual([u["ean"] for u in scanner.unknown()], [NOTHING])
        self.assertEqual(scanner.set_name(NOTHING, "Spülmaschinentabs"), "Spülmaschinentabs")
        self.assertEqual(scanner.unnamed_on(["Brot", a["text"]], NOTHING), a["text"])
        self.assertEqual(scanner.unknown(), [])
        self.assertTrue(scanner.detect(NOTHING, search)["known"])

    def test_unknown_article_stays_on_the_list_readable(self):
        t = "Unbekannter Artikel (EAN %s)" % NOTHING
        self.assertIn(t, scanner.new_list(["Brot"], t)["items"])

    def test_invalid_code(self):
        with self.assertRaises(ValueError):
            scanner.valid_code("12345")

    def test_duplicate_scan_counts_once(self):
        self.assertFalse(scanner.duplicate(MILK, 1000.0))
        self.assertTrue(scanner.duplicate(MILK, 1004.0))
        self.assertFalse(scanner.duplicate(BISCUIT, 1004.0))
        self.assertFalse(scanner.duplicate(MILK, 1000.0 + scanner.LOCK_S + 1))

    def test_a_failed_scan_forgets_only_itself(self):
        self.assertFalse(scanner.duplicate(MILK, 1000.0))
        scanner.forget(MILK, 1000.0)
        self.assertFalse(scanner.duplicate(MILK, 1001.0))                          # counts again at once
        self.assertFalse(scanner.duplicate(MILK, 1012.0))
        scanner.forget(MILK, 1001.0)                                               # slow, and failed only now
        self.assertTrue(scanner.duplicate(MILK, 1013.0))

    def test_not_duplicate_on_the_list(self):
        self.assertTrue(scanner.new_list(["2 l Milch", "Brot"], "Milch")["already_on_it"])
        n = scanner.new_list(["Brot"], "Milch")
        self.assertFalse(n["already_on_it"])
        self.assertEqual(sorted(n["items"]), ["Brot", "Milch"])

    def test_pantry_one_package_out(self):
        pantry.check_in({"ean": MILK, "name": "H-Milch", "ingredient": "milch", "amount": 1000, "unit": "ml", "count": 2}, "Alex Example")
        self.assertEqual(scanner.off_pantry(MILK, "milch"), "H-Milch")
        self.assertEqual(db.one("SELECT COUNT(*) n FROM stock")["n"], 1)
        self.assertIsNone(scanner.off_pantry(BISCUIT, "keks"))

    def test_scan_whole_without_ha_and_duplicate(self):
        search, _ = off({MILK: "H-Milch"})
        with mock.patch.object(pantry, "product", lambda ean, turn: search(ean)), mock.patch.object(server.ha, "available", return_value=False):
            r = server.api.barcode_scan(MILK, "kueche")
            self.assertEqual(r["text"], "Milch")
            self.assertIn("Milch", r["message"])
            self.assertTrue(server.api.barcode_scan(MILK, "kueche")["duplicate"])


if __name__ == "__main__":
    unittest.main()
