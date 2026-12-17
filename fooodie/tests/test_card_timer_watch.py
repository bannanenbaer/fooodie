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
const r = { owner: window.__fooodieTimerCard === a, bOwn: !!b._tw, aHas: a._tw.list.map((t) => t.id), asked: [...asked] };
b._timerAnswered(7);                                  // answered in the second card: gone from the page's bar too
r.afterAnswer = a._tw.list.map((t) => t.id);
a._timersUnwatch(); r.released = window.__fooodieTimerCard === null;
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
window.__fooodieTimerCard = null; window.__fooodieTimerLook = 0;
const calls = { a: 0, b: 0 };
const api = (who) => async () => { calls[who]++; return { timers: [{ id: 3, label: "Brot", rest: 600 }] }; };
const a = make(api("a")), b = make(api("b"));
a._timersLook(); b._timersLook();                     // the second card of the page does not ask as well
await wait(10);
const r = { calls: { ...calls }, watching: !!a._tw, owner: window.__fooodieTimerCard === a };
b._timersLook();                                      // later: the first card watches – the second still does not ask
document.hidden = true; window.__fooodieTimerLook = 0; a._timersUnwatch(); a._timersLook();   // hidden: no question
r.later = calls;
console.log(JSON.stringify(r));
""")
        # a: the look and the watcher's first question; b: none
        self.assertEqual(r, {"calls": {"a": 2, "b": 0}, "watching": True, "owner": True, "later": {"a": 2, "b": 0}})


if __name__ == "__main__":
    unittest.main()
