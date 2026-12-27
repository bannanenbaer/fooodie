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


# two cards on a page; the answer to GET remember is given later (answer), what is sent is collected
PAGE = '''
const sent = [], shown = [], timers = [];
let answer, asked = 0;
globalThis.setTimeout = (f) => { timers.push(f); return timers.length; };
globalThis.clearTimeout = (n) => { if (n) timers[n - 1] = null; };
const due = async () => { for (const f of timers.splice(0)) if (f) await f(); for (let i = 0; i < 9; i++) await null; };
let refuse = null;
const api = (path, d) => {
  if (d) { sent.push(JSON.parse(JSON.stringify(d))); return refuse ? Promise.reject(refuse) : Promise.resolve({ ok: true }); }
  asked++; return new Promise((ok, no) => { answer = { ok, no }; });
};
const make = () => card({ _h: { user: { name: "Anna" } }, _api: api, _message: (t) => shown.push(t), _rememberApply() {}, isConnected: true,
  _rcache: {} });
const settle = async () => { for (let i = 0; i < 9; i++) await null; };
const one = { id: 1, servings: 4 }, two = { id: 2, servings: 4 };
const a = make(), b = make();
'''


@unittest.skipUnless(card_test.NODE, "node not installed")
class ServerNotAnswering(unittest.TestCase):
    def test_changed_before_the_answer(self):
        # review: a change made before the answer replaced what other devices had saved, or another card's change
        r = card_test.run(PAGE + '''
(async () => {
  const load = Promise.all([a._rememberLoad(), b._rememberLoad()]);
  a._servingsChange(one, 1); b._servingsChange(two, 2); b._servingsChange({ id: 3, servings: 4 }, 0);
  await due();
  const before = sent.length;
  answer.ok({ language: "de", servings: { 3: 9, 9: 6 } });
  await load; await due();
  a._servingsChange(one, 1); await due();
  console.log(JSON.stringify({ asked, before, sent: sent.map((x) => x.value), same: a._servingsMap() === b._servingsMap() }));
})();''')
        self.assertEqual(r, {"asked": 1, "before": 0, "same": True,
                             "sent": [{"1": 5, "2": 6, "9": 6}, {"1": 6, "2": 6, "9": 6}]})

    def test_asked_again_after_a_failure(self):
        r = card_test.run(PAGE + '''
(async () => {
  const load = Promise.all([a._rememberLoad(), b._rememberLoad()]);
  answer.no(new Error("starting")); await load;
  a._servingsChange(one, 1); b._servingsChange(two, 2);
  const again = due(); await settle();
  answer.ok({}); await again; await settle(); await due();
  console.log(JSON.stringify({ asked, sent: sent.filter((x) => x.name === "servings").map((x) => x.value).pop() }));
})();''')
        self.assertEqual(r, {"asked": 2, "sent": {"1": 5, "2": 6}})

    def test_a_refused_setting_is_said(self):
        r = card_test.run(PAGE + '''
(async () => {
  window.__fooodieRemembered = {};
  refuse = Object.assign(new Error("too much"), { status: 400 });
  a._servingsChange(one, 1); await due();
  refuse = new Error("offline");
  a._servingsChange(one, 1); await due();
  console.log(JSON.stringify({ shown, sent: sent.length }));
})();''')
        self.assertEqual(r, {"shown": ["too much"], "sent": 2})

    def test_saves_go_one_after_the_other(self):
        # Copilot: a slow first save arrived after the second one – the older value stayed on the server
        r = card_test.run(PAGE + '''
(async () => {
  window.__fooodieRemembered = {};
  const waits = [], open = [];
  globalThis.setTimeout = (f, ms) => { timers.push(f); waits.push(ms); return timers.length; };
  const got = [];
  a._api = b._api = (path, d) => { got.push(JSON.parse(JSON.stringify(d.value))); return new Promise((ok, no) => open.push({ ok, no })); };
  a._servingsChange(one, 1); due(); await settle();
  b._servingsChange(one, 1); b._servingsChange(one, 1); due(); await settle();
  const during = got.length;
  open[0].ok({}); await settle(); due(); await settle();
  open[1].no(new Error("offline")); await settle(); due(); await settle();          // not reached: once more, later
  open[2].no(Object.assign(new Error("no"), { status: 403 })); await settle(); due(); await settle();
  console.log(JSON.stringify({ during, got, later: waits.filter((x) => x === 30000).length }));
})();''')
        self.assertEqual(r, {"during": 1, "got": [{"1": 5}, {"1": 7}, {"1": 7}], "later": 1})

    def test_a_server_that_stays_away_is_not_asked_for_ever(self):
        r = card_test.run(PAGE + '''
(async () => {
  window.__fooodieRemembered = {};
  refuse = new Error("offline");
  a._servingsChange(one, 1);
  for (let i = 0; i < 40; i++) { await due(); await settle(); }
  console.log(JSON.stringify(sent.length));
})();''')
        self.assertEqual(r, 10)

    def test_a_view_chosen_before_the_answer_stays(self):
        # review: the answer, now asked for again after a failure, put the card back to the view saved before
        r = card_test.run(PAGE + '''
(async () => {
  const load = a._rememberLoad();
  refuse = new Error("starting");
  a._mem("view", "recipes"); await due();
  refuse = null;
  answer.ok({ view: "week", sorting: "new" }); await load; await due();
  console.log(JSON.stringify({ now: window.__fooodieRemembered, last: (({ name, value }) => ({ name, value }))(sent.pop()) }));
})();''')
        self.assertEqual(r, {"now": {"view": "recipes", "sorting": "new"}, "last": {"name": "view", "value": "recipes"}})

    def test_only_recipes_shown_now_are_exempt(self):
        # review: every recipe ever opened was – a wall panel never reloaded grew past what the server takes
        r = card_test.run(PAGE + '''
window.__fooodieRemembered = {};
const open = window.__fooodieServingsOpen = new Map();
const first = { isConnected: true, _refresh() {} };
open.set(first, "1");
for (let i = 1; i <= 400; i++) {
  const z = { isConnected: true, _refresh() {} };
  open.set(z, String(i));
  a._servingsChange({ id: i, servings: 4 }, 1);
  z.isConnected = false;
}
const map = a._servingsMap();
console.log(JSON.stringify({ n: Object.keys(map).length, one: map[1], two: map[2] === undefined, last: map[400] }));''')
        self.assertEqual(r, {"n": 150, "one": 5, "two": True, "last": 5})

    def test_every_card_gets_them_after_a_failure(self):
        # review: another card read them meanwhile – the waiting ones never applied language, sorting and view
        r = card_test.run(PAGE + """
(async () => {
  const applied = [], again = [a, b];
  a._rememberApply = () => applied.push("a"); b._rememberApply = () => applied.push("b");
  const load = Promise.all(again.map((c) => c._rememberLoad()));
  answer.no(new Error("starting")); await load;
  b.isConnected = false;                                     // taken off the page while waiting
  window.__fooodieRemembered = {};
  await due();
  const waiting = b._memMissed;
  b.isConnected = true; b._rememberAgain();
  console.log(JSON.stringify({ applied, waiting, missed: b._memMissed, asked }));
})();""")
        self.assertEqual(r, {"applied": ["a", "b"], "waiting": True, "missed": False, "asked": 1})

    def test_every_open_view_follows(self):
        # Copilot: another card showing the recipe kept the old number and amounts – but printed by the new ones; so did
        # one open when the server's answer arrived
        r = card_test.run(PAGE + """
const node = () => ({ isConnected: true, append() {}, textContent: "" });
const views = [];
const open = (c, recipe) => { const v = { f: [] }; c._el = node; c._button = (t, f) => { v[t] = f; return node(); };
  v.z = c._portionsChoice(recipe, (f) => v.f.push(f)); views.push(v); return v; };
(async () => {
  const load = a._rememberLoad();
  const first = open(a, one), second = open(b, one), other = open(b, two), closed = open(b, one);
  closed.z.isConnected = false;
  first["+"]();
  const before = views.map((v) => v.f.splice(0));
  answer.ok({ servings: { 2: 8 } }); await load;
  // review: unchanged numbers draw nothing anew (the cooking mode would lose a note); a card back on the page works again
  const after = views.map((v) => v.f.splice(0));
  first.z.isConnected = false; Card.servingsOpen(); first.z.isConnected = true;
  first["+"]();
  console.log(JSON.stringify({ before, after: [...after, first.f] }));
})();""")
        self.assertEqual(r, {"before": [[1.25], [1.25], [], []], "after": [[], [], [2], [], [1.5]]})

    def test_a_note_being_typed_stays(self):
        # Copilot: the cooking mode drawn anew by another card's change made a new, empty field; a saved note must not stay
        r = card_test.run(PAGE + """
const el = (tag, cls, text) => ({ tag, value: "", kids: [], append(...k) { this.kids.push(...k); }, focus() {} });
a._el = el; a._plan = { voters: ["Anna"] }; a._message = () => {}; a._run = (f) => f(); a._api = async () => ({ id: 5 });
let save; a._button = (t, f) => { save = f; return el(); };
const field = (w) => w.kids.find((x) => x.tag === "textarea");
(async () => {
  const typed = field(a._notes(one, 0, () => {}));
  typed.value = "less salt";
  const again = a._notes(one, 0, () => {}, typed);
  const kept = field(again) === typed && typed.value;
  const first = save();
  a._notes(one, 0, () => {}, typed);            // drawn anew while it is being saved: a second tap sends nothing
  await save(); await first;
  console.log(JSON.stringify({ kept, after: typed.value, saved: one.comments.map((x) => x.text) }));
})();""")
        self.assertEqual(r, {"kept": "less salt", "after": "", "saved": ["less salt"]})

    def test_many_changes_before_the_answer(self):
        # Copilot: put in one by one, the one set back freed its place too late, and the last one changed was cut again
        r = card_test.run("""
const full = (from) => Object.fromEntries(Array.from({ length: 150 }, (_, i) => [from + i, 6]));
const back = Card.servingsMerge(full(2), new Map([["1", 5], ["100", null]]));
const late = Card.servingsMerge(full(100), new Map([["300", 5], ["5", 7]]));
// no answer for long, 500 recipes changed: the latest 150, one open now always among them – the server refuses more
window.__fooodieServingsOpen = new Map([[{ isConnected: true }, "900"]]);
const many = Card.servingsMerge({ 900: 3, 901: 3 }, new Map(Array.from({ length: 500 }, (_, i) => [String(500 - i), 6])));
console.log(JSON.stringify({ back: [Object.keys(back).length, back[1], back[2], 100 in back],
                             late: [Object.keys(late).length, late[5], late[300], 100 in late],
                             many: [Object.keys(many).length, many[900], 901 in many, many[1], many[149], 150 in many] }));""")
        self.assertEqual(r, {"back": [150, 5, 6, False], "late": [150, 7, 5, False], "many": [150, 3, False, 6, 6, False]})
