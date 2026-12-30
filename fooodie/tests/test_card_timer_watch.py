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
let calls = 0, poll = null;
const every = setInterval;
globalThis.setInterval = (f, ms) => (ms === 5000 ? (poll = f, 0) : every(f, ms));   // the 5-second question, run by hand
const a = make(async () => { calls++; await wait(50); return { timers: [{ id: 1, label: "Tee", rest: 100 }] }; });
a._timersWatch();                                     // asks at once
globalThis.setInterval = every;
await wait(10);
poll();                                               // the next round while the answer is not back: not asked
const during = calls;
await wait(80);
poll();                                               // answered: the next round asks again
const after = calls;
await wait(80);
a._timersUnwatch();
console.log(JSON.stringify({ during, after }));
""")
        self.assertEqual(r, {"during": 1, "after": 2})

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

    def test_a_found_timer_stays_shown_when_the_next_questions_fail(self):
        r = go(r"""
window.__fooodieTimerPages = {};
let n = 0, poll = null;
const every = setInterval;
globalThis.setInterval = (f, ms) => (ms === 5000 ? (poll = f, 0) : every(f, ms));
const a = make(async () => { if (n++) throw new Error("offline"); return { timers: [{ id: 3, label: "Brot", rest: 600 }] }; });
a._timersLook();                                      // found: the watcher starts – and its questions fail from now on
await wait(10);
globalThis.setInterval = every;
for (let i = 0; i < 3; i++) { poll(); await wait(0); }   // more failed questions: still shown (known), still asked
console.log(JSON.stringify({ watching: !!a._tw, list: a._tw.list.map((t) => [t.id, t.label, t.rest > 590]), calls: n }));
a._twWanted = false; a._timersUnwatch();
""")
        self.assertEqual(r, {"watching": True, "list": [[3, "Brot", True]], "calls": 5})

    def test_the_bar_ends_a_series_or_only_the_ringing(self):
        r = go(r"""
window.__fooodieTimerPages = {};
const sent = [];
const a = make(async (p, body) => { if (body) { sent.push([p, body]); return { timers: [], stopped: body.series ? [2, 3] : [4] }; } return { timers: [] }; });
const ended = [await a._timerStop(3, "1|0", true)];     // a running one: all of it
const left = a._timersFresh([{ id: 2 }, { id: 3 }, { id: 5 }]).map((t) => t.id);
ended.push(await a._timerStop(4, "1|0"));               // one that rings: only this ringing
console.log(JSON.stringify({ sent, left, ended }));
""")
        self.assertEqual(r["sent"], [["timers/3/stop", {"series": True}], ["timers/4/stop", {}]])
        self.assertEqual(r["ended"], [[2, 3], [4]])                     # cooking mode takes these off at once
        self.assertEqual(r["left"], [5])                                # an older list cannot bring the earlier ringing back

    def test_a_stop_that_never_gets_through_shows_the_timer_again_in_the_watching_card(self):
        r = go(r"""
window.__fooodieTimerPages = {};
const later = setTimeout;
globalThis.setTimeout = (f, ms) => later(f, ms === 5000 ? 0 : ms);   // the retries of the stop without the 5-second waits
const a = make(async (p) => ({ timers: [{ id: 9, label: "Ei", rest: 300 }, { id: 10, label: "Reis", rest: 900 }] }));
a._timersWatch();
await wait(10);
const b = make(async (p) => { throw new Error("offline"); });
b._timerPage().cards.add(b);
b.shadowRoot = { querySelector: () => ({}) };           // b shows cooking mode: no bar of its own
const stopped = b._timerStop(9, "1|0");
const hidden = a._tw.list.map((t) => t.id);
const ended = await stopped;
console.log(JSON.stringify({ hidden, ended, back: a._tw.list.map((t) => t.id).sort((x, y) => x - y), bOwn: !!b._tw }));
globalThis.setTimeout = later; a._twWanted = false; a._timersUnwatch();
""")
        self.assertEqual(r, {"hidden": [10], "ended": None, "back": [9, 10], "bOwn": False})

    def test_a_failed_stop_of_a_card_taken_out_goes_to_another_card_of_the_page(self):
        r = go(r"""
window.__fooodieTimerPages = {};
const later = setTimeout;
globalThis.setTimeout = (f, ms) => later(f, ms === 5000 ? 0 : ms);
const a = make(async () => { throw new Error("offline"); }), b = make(async () => { throw new Error("offline"); });
b._timerPage().cards.add(b);
a._twSeed = [{ id: 5, key: "1|0", label: "Ei", end: Date.now() + 300e3 }];
a._timersWatch();                                     // a watches its only timer
const stopped = a._timerStop(5, "1|0");               // tapped: hidden – then a is taken out
a.isConnected = false; a._twWanted = false; a._timersUnwatch();
await stopped;                                        // the stop never got through: b shows it again
console.log(JSON.stringify({ b: b._tw ? b._tw.list.map((t) => t.id) : null, owner: b._timerPage().owner === b }));
globalThis.setTimeout = later; b._twWanted = false; b._timersUnwatch();
""")
        self.assertEqual(r, {"b": [5], "owner": True})

    def test_an_older_look_answering_late_does_not_bring_a_timer_back(self):
        r = go(r"""
window.__fooodieTimerPages = {};
let slow;
const a = make(() => new Promise((ok) => { slow = ok; }));
a._timersLook();                                      // the first look: its answer is late
const page = a._timerPage(); page.look = 0; await wait(5);
const b = make(async () => ({ timers: [] }));
b._timersLook(); await wait(10);                      // a newer look: no timer runs
slow({ timers: [{ id: 9, label: "Ei", rest: 10 }] }); await wait(10);
console.log(JSON.stringify({ a: !!a._tw, b: !!b._tw }));
for (const c of [a, b]) { c._twWanted = false; c._timersUnwatch(); }
""")
        self.assertEqual(r, {"a": False, "b": False})

    def test_a_look_older_than_the_bar_list_does_not_bring_a_timer_back(self):
        r = go(r"""
window.__fooodieTimerPages = {};
let slow;
const a = make(() => new Promise((ok) => { slow = ok; }));
a._timersLook();                                      // a look: its answer is late
await wait(5);
const b = make(async () => ({ timers: [{ id: 2, label: "Tee", rest: 100 }] }));
b._twSeed = [{ id: 2, key: "1|0", label: "Tee", end: Date.now() + 100e3 }];
b._timersWatch(); await wait(10);                     // meanwhile a bar watches: its list is newer
slow({ timers: [{ id: 9, label: "Ei", rest: 10 }] }); await wait(10);
console.log(JSON.stringify({ list: b._tw.list.map((t) => t.id), aOwn: !!a._tw }));
b._twWanted = false; b._timersUnwatch();
""")
        self.assertEqual(r, {"list": [2], "aOwn": False})

    def test_a_look_older_than_a_handed_over_list_does_not_bring_a_timer_back(self):
        r = go(r"""
window.__fooodieTimerPages = {};
let slow;
const a = make(() => (slow ? new Promise(() => {}) : new Promise((ok) => { slow = ok; })));   // only the look answers (late)
a._timersLook(); await wait(5);                       // a look: its answer is late
const b = make(async () => ({ timers: [{ id: 2, label: "Tee", rest: 100 }] }));
const c = make(async () => { throw new Error("offline"); });
b._timersWatch(); await wait(10);                     // b's newer list: only timer 2
c._timerPage().cards.add(c);
b.isConnected = false; b._timersUnwatch();            // b taken out: c goes on – and gets no list of its own
slow({ timers: [{ id: 9, label: "Ei", rest: 10 }] }); await wait(10);
const o = c._timerPage().owner;                         // the card that goes on (a or c)
console.log(JSON.stringify({ list: o._tw.list.map((t) => t.id) }));
o._twWanted = false; o._timersUnwatch();
""")
        self.assertEqual(r, {"list": [2]})

    def test_a_look_still_counts_while_the_bar_has_no_list_of_its_own_yet(self):
        r = go(r"""
window.__fooodieTimerPages = {};
let slow;
const a = make(() => new Promise((ok) => { slow = ok; }));
a._timersLook();                                      // a look: its answer is late
await wait(5);
const b = make(async () => { throw new Error("offline"); });
b._twSeed = [{ id: 2, key: "1|0", label: "Tee", end: Date.now() + 100e3 }];
b._timersWatch(); await wait(10);                     // a bar started meanwhile – its questions do not get through
slow({ timers: [{ id: 9, label: "Ei", rest: 600 }] }); await wait(10);
console.log(JSON.stringify({ list: b._tw.list.map((t) => t.id).sort((x, y) => x - y) }));
b._twWanted = false; b._timersUnwatch();
""")
        self.assertEqual(r, {"list": [2, 9]})

    def test_a_second_stop_of_the_same_timer_waits_for_the_first(self):
        r = go(r"""
window.__fooodieTimerPages = {};
let calls = 0;
const a = make(async (p) => { if (p !== "timers") { calls++; await wait(20); } return { timers: [], stopped: [4] }; });
const one = a._timerStop(4, "1|0"), two = a._timerStop(4, "1|0");
await one;
console.log(JSON.stringify({ same: one === two, calls }));
""")
        self.assertEqual(r, {"same": True, "calls": 1})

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
release({ stopped: [] }); await p;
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
release({ stopped: [] }); await p;
console.log(JSON.stringify({ hidden, done: !b._timerPage().stopping.has(7) }));
""")
        self.assertEqual(r, {"hidden": True, "done": True})


if __name__ == "__main__":
    unittest.main()
