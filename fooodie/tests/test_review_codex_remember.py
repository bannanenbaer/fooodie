# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, finding 16): a remembered setting is stored whole or not at all – a value cut
off at 4000 characters made every setting of the person unreadable (HTTP 400). Such old values are left out; the card
keeps the servings it remembers small."""
import json
import os
import unittest

import api
import db
import plan
from tests import test_card_startup as card_test

WHO = os.environ["FOOODIE_VOTERS"].split(",")[0]


class Remember(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def call(self, method, d=None):
        return api.route(api.Caller(None, None, WHO), method, "/remember", {}, dict(d or {}))

    def test_too_much_is_refused_not_cut_off(self):
        self.call("POST", {"name": "language", "value": "de"})
        big = {str(i): 4 for i in range(500)}                                  # 500 recipes with servings: > 4000
        self.assertGreater(len(json.dumps(big)), api.REMEMBER_MAX)
        with self.assertRaises(plan.Error):
            self.call("POST", {"name": "servings", "value": big})
        self.assertEqual(self.call("GET"), {"language": "de"})                # nothing half stored, the rest readable

    def test_a_value_cut_off_before_is_left_out(self):
        self.call("POST", {"name": "language", "value": "fr"})
        db.run("INSERT OR REPLACE INTO remembered VALUES (?,?,?)", WHO, "servings", json.dumps({"1": 4, "2": 6})[:9])
        self.assertEqual(self.call("GET"), {"language": "fr"})


@unittest.skipUnless(card_test.NODE, "node not installed")
class CardServings(unittest.TestCase):
    def test_the_card_keeps_only_what_differs_and_at_most_150(self):
        r = card_test.run("""
let all = {};
for (let i = 1; i <= 200; i++) all = Card.servingsKept(all, i, 6, 4);
const big = all;
const back = Card.servingsKept({ 7: 6 }, 7, 4, 4);                 // back to the recipe's own number: not remembered
console.log(JSON.stringify({ n: Object.keys(big).length, first: Object.keys(big)[0], last: big[200], back,
                             none: Card.servingsKept(undefined, 3, 2, 4), length: JSON.stringify(big).length }));""")
        self.assertEqual((r["n"], r["first"], r["last"]), (150, "51", 6))
        self.assertEqual((r["back"], r["none"]), ({}, {"3": 2}))
        self.assertLess(r["length"], api.REMEMBER_MAX)

    def test_the_one_just_changed_always_stays(self):
        # review: integer keys come in numeric order – a low id changed last must not be the one cut
        r = card_test.run("""
let all = {};
for (let i = 100; i < 250; i++) all[i] = 6;
const after = Card.servingsKept(all, 5, 7, 4);
const shrunk = Card.servingsKept(Object.fromEntries(Array.from({ length: 400 }, (_, i) => [i + 1, 3])), null);
console.log(JSON.stringify({ five: after[5], n: Object.keys(after).length, gone: 100 in after, shrunk: Object.keys(shrunk).length }));""")
        self.assertEqual(r, {"five": 7, "n": 150, "gone": False, "shrunk": 150})
