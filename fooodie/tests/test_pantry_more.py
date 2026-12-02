# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""pantry: product lookup without network or with package text, checking in and taking out by id/barcode/ingredient,
deducting what was cooked, minimum stock and the overview. Open Food Facts is mocked."""
import datetime as dt
import io
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")
NAMES = os.environ.get("FOOODIE_VOTERS") or "Alex Example,Sam Example,Kim Example"
os.environ["FOOODIE_VOTERS"] = NAMES

import db  # noqa: E402
import pantry  # noqa: E402
import plan  # noqa: E402

A = NAMES.split(",")[0]


class Answer(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Pantry(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        pantry.setup()

    def test_product(self):
        self.assertRaises(plan.Error, pantry.product, "123")
        off = {"status": 1, "product": {"product_name": "Hafermilch", "brands": "Oatly, X", "quantity": "1 l"}}
        with mock.patch("urllib.request.urlopen", return_value=Answer(json.dumps(off).encode())):
            p = pantry.product("4006381333931")
        self.assertEqual((p["amount"], p["unit"], p["brand"]), (1000, "ml", "Oatly"))
        with mock.patch("urllib.request.urlopen", side_effect=OSError("offline")):
            p = pantry.product("4006381333948")
        self.assertEqual((p["name"], p["source"]), ("", None))

    def test_check_in_and_use_up(self):
        self.assertRaises(plan.Error, pantry.check_in, {"name": ""}, A)
        self.assertRaises(plan.Error, pantry.check_in, {"ingredient": "milch", "unit": "kg"}, A)
        expiry = (dt.date.today() + dt.timedelta(days=5)).isoformat()
        pantry.check_in({"ingredient": "milch", "ean": "4006381333931", "amount": 1000, "unit": "ml", "expiry": expiry, "count": 2}, A)
        sid = db.one("SELECT id FROM stock")["id"]
        self.assertEqual(pantry.use_up(A, sid, amount=200), "milch")
        self.assertEqual(db.one("SELECT amount FROM stock WHERE id=?", sid)["amount"], 800)
        self.assertEqual(pantry.use_up(A, ean="4006381333931"), "milch")
        self.assertEqual(pantry.use_up(A, ingredient="Milch"), "milch")
        self.assertRaises(plan.Error, pantry.use_up, A, ingredient="milch")

    def test_cooked_deducts(self):
        rid = db.save_recipe({"title": "Pfannkuchen", "ingredients": ["500 ml Milch", "3 Eier", "Salz"], "steps": ["Backen."]})
        pantry.check_in({"ingredient": "milch", "amount": 300, "unit": "ml"}, A)
        pantry.check_in({"ingredient": "milch", "amount": 1000, "unit": "ml"}, A)
        self.assertRaises(plan.Error, pantry.cooked, plan.today().isoformat(), A)       # nothing planned
        plan.suggest(plan.today().isoformat(), rid, A)
        r = pantry.cooked(plan.today().isoformat(), A)
        self.assertTrue(any("Milch" in x for x in r["deducted"]))
        self.assertEqual(db.one("SELECT SUM(amount) s FROM stock")["s"], 800)
        self.assertRaises(plan.Error, pantry.cooked, plan.today().isoformat(), A)       # only once

    def test_minimum_and_overview(self):
        self.assertRaises(plan.Error, pantry.min_set, "milch", 2, "kg", A)
        self.assertRaises(plan.Error, pantry.min_set, "milch", "viel", "ml", A)
        self.assertRaises(plan.Error, pantry.min_set, "milch", "inf", "ml", A)
        pantry.min_set("butter", 2, "stk", A)
        pantry.min_set("milch", 1000, "ml", A)
        pantry.check_in({"ingredient": "milch", "amount": 500, "unit": "ml",
                         "expiry": (dt.date.today() + dt.timedelta(days=1)).isoformat()}, A)
        o = pantry.overview()
        by = {g["ingredient"]: g for g in o["pantry"]}
        self.assertTrue(by["butter"]["low"] and by["milch"]["low"])
        self.assertEqual(by["milch"]["earliest"], 1)
        self.assertEqual(len(o["soon"]), 1)
        pantry.min_set("butter", 0, None, A)
        self.assertNotIn("butter", {m["ingredient"] for m in pantry.low()})
        rid = db.save_recipe({"title": "Milchreis", "ingredients": ["1 l Milch"], "steps": ["x"]})
        self.assertEqual([r["id"] for r in pantry.recipes_for("milch")], [rid])


if __name__ == "__main__":
    unittest.main()
