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


@unittest.skipUnless(card_test.NODE, "node not installed")
class SharedServings(unittest.TestCase):
    def test_two_cards_change_the_same_map(self):
        # Copilot: two cards hold the same remembered map – a change in one must not be lost by a save of the other
        r = card_test.run("""
const shared = { 1: 6 };
const first = shared, second = shared;                       // both cards' this._servings
Card.servingsInto(first, Card.servingsKept(first, 1, 8, 4));
Card.servingsInto(second, Card.servingsKept(second, 2, 3, 4));
Card.servingsInto(second, Card.servingsKept(second, 1, 4, 4));   // back to the recipe's own: not kept
console.log(JSON.stringify({ same: first === shared, map: shared }));""")
        self.assertEqual(r, {"same": True, "map": {"2": 3}})


    def test_cards_without_remembered_servings_share_one_map(self):
        # review on #210: nothing remembered yet – each card took a map of its own and saved over the others
        r = card_test.run("""
window.__fooodieRemembered = { language: "de" };                 // loaded, no servings yet
const make = () => card({ _remembered: () => ({}), _mem: (n, v) => { window.__fooodieRemembered[n] = v; } });
const a = make(), b = make(), recipe = { id: 1, servings: 4 };
a._factor(recipe); b._factor(recipe);
a._servings[1] = 8; b._servings[2] = 3;
console.log(JSON.stringify({ same: a._servings === b._servings && a._servings === window.__fooodieRemembered.servings,
                             map: window.__fooodieRemembered.servings }));""")
        self.assertEqual(r, {"same": True, "map": {"1": 8, "2": 3}})


    def test_a_recipe_open_elsewhere_is_never_cut(self):
        # Copilot on #210: 150 kept, a 151st changed – recipe 1 is open in another card and keeps its servings
        r = card_test.run("""
let all = {};
for (let i = 1; i <= 150; i++) all[i] = 6;
const kept = Card.servingsKept(all, 151, 8, 4, new Set(["1"]));
console.log(JSON.stringify({ one: kept[1], two: kept[2] === undefined, last: kept[151], n: Object.keys(kept).length }));""")
        self.assertEqual(r, {"one": 6, "two": True, "last": 8, "n": 150})
