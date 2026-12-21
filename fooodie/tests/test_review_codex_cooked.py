# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, finding 4): “Cooked” is one step – pressed twice at the same time it takes the
dish out of the stock once (the second is told the day is done), and a failure half-way leaves the stock as it was."""
import sqlite3
import threading
import time
import unittest
from unittest import mock

import db
import pantry
import plan
from tests.test_pantry_more import A


class CookedOnce(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        pantry.setup()
        self.day = plan.today().isoformat()
        rid = db.save_recipe({"title": "Reispfanne", "ingredients": ["100 g Reis", "200 ml Milch"], "steps": ["Kochen."]})
        pantry.check_in({"ingredient": "reis", "amount": 1000, "unit": "g"}, A)
        pantry.check_in({"ingredient": "milch", "amount": 1000, "unit": "ml"}, A)
        plan.suggest(self.day, rid, A)

    def stock(self, name):
        return db.one("SELECT SUM(amount) s FROM stock WHERE ingredient=?", name)["s"]

    def test_pressed_twice_at_once_deducts_once(self):
        real = plan.winner_recipe

        def slow(date):          # both requests are past the “already cooked?” check before either is done
            time.sleep(0.3)
            return real(date)
        results = []

        def press():
            try:
                results.append(pantry.cooked(self.day, A))
            except (plan.Error, sqlite3.Error) as e:     # a database error shows up in the result too
                results.append(e)
        with mock.patch.object(plan, "winner_recipe", side_effect=slow):
            threads = [threading.Thread(target=press) for _ in range(2)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(10)
                self.assertFalse(t.is_alive())
        self.assertEqual(self.stock("reis"), 900)
        self.assertEqual(self.stock("milch"), 800)
        self.assertEqual(sorted(type(r).__name__ for r in results), ["Error", "dict"])    # the second: a clear message

    def test_the_language_is_read_before_the_lock(self):
        import i18n
        seen = []
        with mock.patch.object(i18n, "default", side_effect=lambda: seen.append(db._lock._is_owned()) or "de"):
            pantry.cooked(self.day, A)
        self.assertEqual(seen, [False])  # found once (may ask HA), before the transaction; inside it the language is fixed

    def test_a_failure_half_way_takes_nothing(self):
        real = pantry._paprika
        calls = []

        def second_fails(name, text, spice):
            calls.append(name)
            if len(calls) == 2:
                raise RuntimeError("broken")
            return real(name, text, spice)
        with mock.patch.object(pantry, "_paprika", side_effect=second_fails), self.assertRaises(RuntimeError):
            pantry.cooked(self.day, A)
        self.assertEqual((self.stock("reis"), self.stock("milch")), (1000, 1000))     # the rice is back too
        self.assertIsNone(db.one("SELECT 1 FROM cooked"))
        self.assertTrue(pantry.cooked(self.day, A)["deducted"])                        # and it can be pressed again
        self.assertEqual((self.stock("reis"), self.stock("milch")), (900, 800))
