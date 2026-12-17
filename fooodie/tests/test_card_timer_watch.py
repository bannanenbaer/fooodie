# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the kitchen-timer bar outside cooking mode – one per page, one question at a time, timers of other
devices found (run in node with stand-ins)."""
import unittest

from tests.test_card_startup import NODE, run

STANDINS = r"""
globalThis.T = (s) => s; globalThis.document = { hidden: false };
const el = () => ({ classList: { toggle() {} }, addEventListener() {}, remove() { this.on = false; }, get isConnected() { return !!this.on; } });
const make = (api, o) => card(Object.assign({ isConnected: true, _h: {}, _status: {}, _el: el, _api: api,
  shadowRoot: { querySelector: () => null, append: (b) => { b.on = true; } }, _timerSound: () => ({ ring() {}, silence() {} }) }, o));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
"""


def go(script):
    return run(STANDINS + script)


@unittest.skipUnless(NODE, "node not installed")
class TimerWatch(unittest.TestCase):
    def test_one_card_per_page_watches_and_gets_what_the_other_knows(self):
        r = go(r"""
const asked = [];
const api = (who) => async (p) => { asked.push(who); return { timers: [] }; };
const a = make(api("a")), b = make(api("b"));
a._timersWatch();
b._twSeed = [{ id: 7, key: "1|0", label: "Pasta", end: Date.now() + 60e3 }];
b._timersWatch();                                     // the second card: no own bar, its timer goes to the first
const r = { owner: a._timerPage().owner === a, bOwn: !!b._tw, aHas: a._tw.list.map((t) => t.id), asked: [...asked] };
b._timerAnswered(7);                                  // answered in the second card: gone from the page's bar too
r.afterAnswer = a._tw.list.map((t) => t.id);
a._twWanted = false; a._timersUnwatch(); r.released = a._timerPage().owner === null;
console.log(JSON.stringify(r));
""")
        self.assertEqual(r, {"owner": True, "bOwn": False, "aHas": [7], "asked": ["a"], "afterAnswer": [], "released": True})

    def test_a_slow_answer_is_not_asked_for_twice(self):
        r = go(r"""
let calls = 0;
const a = make(async () => { calls++; await wait(50); return { timers: [{ id: 1, label: "Tee", rest: 100 }] }; });
a._timersWatch();                                     // asks at once
const w = a._tw; clearInterval(w.ask);
await wait(10);
const again = () => { const asking = w.asking; return asking; };
const before = again();
await wait(80);
const after = again();
a._timersUnwatch();
console.log(JSON.stringify({ calls, before, after }));
""")
        self.assertEqual(r, {"calls": 1, "before": True, "after": False})

    def test_a_timer_of_another_device_is_found_by_one_card(self):
        r = go(r"""
window.__fooodieTimerPages = {};
const calls = { a: 0, b: 0 };
const api = (who) => async () => { calls[who]++; return { timers: [{ id: 3, label: "Brot", rest: 600 }] }; };
const a = make(api("a")), b = make(api("b"));
a._timersLook(); b._timersLook();                     // the second card of the page does not ask as well
await wait(10);
const r = { calls: { ...calls }, watching: !!a._tw, owner: a._timerPage().owner === a };
b._timersLook();                                      // later: the first card watches – the second still does not ask
document.hidden = true; a._timerPage().look = 0; a._twWanted = false; a._timersUnwatch(); a._timersLook();   // hidden: no question
r.later = calls;
console.log(JSON.stringify(r));
""")
        # a: the look and the watcher's first question; b: none
        self.assertEqual(r, {"calls": {"a": 2, "b": 0}, "watching": True, "owner": True, "later": {"a": 2, "b": 0}})

    def test_the_other_card_goes_on_when_the_watching_one_is_taken_out(self):
        r = go(r"""
window.__fooodieTimerPages = {};
const a = make(async () => { throw new Error("offline"); }), b = make(async () => { throw new Error("offline"); });
b._timerPage().cards.add(b);
a._twSeed = [{ id: 4, key: "1|2", label: "Reis", end: Date.now() + 300e3 }];
a._timersWatch();
a.isConnected = false; a._timersUnwatch();            // taken out while offline: what it knows goes to the other card
const r = { owner: b._timerPage().owner === b, bHas: b._tw ? b._tw.list.map((t) => t.id) : null, aSeed: a._twSeed };
b._twWanted = false; b._timersUnwatch();
console.log(JSON.stringify(r));
""")
        self.assertEqual(r, {"owner": True, "bHas": [4], "aSeed": None})

    def test_cards_of_another_fooodie_keep_their_own_bar(self):
        r = go(r"""
window.__fooodieTimerPages = {};
const api = async () => ({ timers: [] });
const a = make(api, { _c: { direct: "http://one" } }), b = make(api, { _c: { direct: "http://two" } });
a._timersWatch(); b._timersWatch();
const r = { a: !!a._tw, b: !!b._tw };
a._twWanted = b._twWanted = false; a._timersUnwatch(); b._timersUnwatch();
console.log(JSON.stringify(r));
""")
        self.assertEqual(r, {"a": True, "b": True})

    def test_a_stop_on_its_way_in_another_card_keeps_the_timer_hidden_in_the_bar(self):
        r = go(r"""
window.__fooodieTimerPages = {};
let release;
const a = make(async () => ({ timers: [] }));
const b = make((p) => (p.endsWith("/stop") ? new Promise((ok) => { release = ok; }) : Promise.resolve({ timers: [] })));
a._timersWatch();
const p = b._timerStop(9, "1|0");                     // B's stop hangs
a._timerPage().answered.set(9, Date.now() - 120e3);               // long past the minute an answered timer is hidden
const hidden = a._timersFresh([{ id: 9 }]).length === 0;
release({}); await p;
const after = a._timerPage().stopping.has(9);
a._twWanted = false; a._timersUnwatch();
console.log(JSON.stringify({ hidden, after }));
""")
        self.assertEqual(r, {"hidden": True, "after": False})

    def test_the_card_taking_over_knows_a_stop_still_on_its_way(self):
        r = go(r"""
window.__fooodieTimerPages = {};
let release;
const a = make((p) => (p.endsWith("/stop") ? new Promise((ok) => { release = ok; }) : Promise.resolve({ timers: [] })));
const b = make(async () => ({ timers: [] }));
b._timerPage().cards.add(b);
a._timersWatch();
const p = a._timerStop(7, "1|0");                     // A stops timer 7 – the stop hangs – then A is taken out
a.isConnected = false; a._timersUnwatch();
b._timerPage().answered.set(7, Date.now() - 120e3);   // long past the minute
const hidden = b._timersFresh([{ id: 7 }]).length === 0;   // B still hides it: the stop is on its way
release({}); await p;
console.log(JSON.stringify({ hidden, done: !b._timerPage().stopping.has(7) }));
""")
        self.assertEqual(r, {"hidden": True, "done": True})


if __name__ == "__main__":
    unittest.main()
