# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the plan kept on this device for an offline start (run in node with a stand-in localStorage)."""
import unittest

from tests.test_card_startup import NODE
from tests.test_card_startup import run as run_card

# the window's events (node has EventTarget and CustomEvent, the window of the stand-in has none)
EVENTS = r"""
const events = new EventTarget();
globalThis.addEventListener = events.addEventListener.bind(events);
globalThis.removeEventListener = events.removeEventListener.bind(events);
globalThis.dispatchEvent = events.dispatchEvent.bind(events);
globalThis.CustomEvent = globalThis.CustomEvent || class extends Event {   // node 18 has it only behind a flag
  constructor(type, o = {}) { super(type); this.detail = o.detail; }
};
"""


def run(script):
    return run_card(EVENTS + script)


@unittest.skipUnless(NODE, "node not installed")
class Snapshot(unittest.TestCase):
    def test_an_older_load_finishing_later_keeps_the_newer_plan(self):
        r = run(r"""
const c = card({ _h: { user: { name: "Anna" } } });
const key = "fooodie_snapshot:Anna:x:days";
c._snapshot(key, "new", 200);                 // the newer load is saved first …
c._snapshot(key, "old", 100);                 // … the older one finishing later does not replace it
const kept = JSON.parse(localStorage.getItem(key)).state;
c._snapshot(key, "newest", 300);              // a newer one still does
const after = JSON.parse(localStorage.getItem(key)).state;
localStorage.setItem(key, "{");               // an unreadable entry is replaced
c._snapshot(key, "fixed", 50);
console.log(JSON.stringify({ kept, after, fixed: JSON.parse(localStorage.getItem(key)).state }));
""")
        self.assertEqual(r, {"kept": "new", "after": "newest", "fixed": "fixed"})

    def test_a_refused_pantry_leaves_the_screen_and_the_saved_copy_even_when_the_plan_fails(self):
        r = run(r"""
const src = "fooodie_snapshot:Anna:src:";
localStorage.setItem(src + "days", JSON.stringify({ at: Date.now(), began: 1, state: JSON.stringify([{ days: [] }, {}, { items: [1] }]) }));
const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
  _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, classList: { toggle() {} },
  _api: async (p) => {
    if (p === "stock") throw Object.assign(new Error("no"), { status: 403 });
    if (p === "status") return {};
    throw Object.assign(new Error("away"), { status: 500 });        // the plan fails this time
  } });
await c._load();
console.log(JSON.stringify({ pantry: c._pantry, plan: !!c._plan, saved: !!localStorage.getItem(src + "days") }));
""")
        self.assertEqual(r, {"pantry": None, "plan": True, "saved": False})

    def test_too_many_requests_at_once_are_asked_again_in_a_moment(self):
        r = run(r"""
globalThis.document = { hidden: false }; const real = globalThis.setTimeout, clocks = []; let asked = 0;
const load = async (status, isConnected) => {
  asked = 0; clocks.length = 0;
  const c = card({ _h: {}, _days: () => 7, isConnected, _deviceConfirm: async () => {}, _render() {}, _searchSoon() {},
    _api: async (p) => {
      asked += p === "status";
      if (asked > 1) return new Promise(() => {});               // the second time: no answer yet
      throw Object.assign(new Error("no"), { status });
    } });
  globalThis.setTimeout = (f, ms) => { clocks.push([f, ms]); return clocks.length; };
  await c._load(); globalThis.setTimeout = real;
  const waits = clocks.map((x) => x[1]); for (const [f] of [...clocks]) f();
  await new Promise((ok) => real(ok, 5)); return [waits, asked];
};
console.log(JSON.stringify([await load(429, true), await load(429, false), await load(500, true)]));
""")
        self.assertEqual(r, [[[3000], 2], [[3000], 1], [[], 1]])

    def test_only_the_pantry_was_too_much_at_once(self):
        """The plan is there, the pantry was refused: it is asked for again soon, at most three times in a row."""
        r = run(r"""
const real = setTimeout; let answer = 429, off = false; const waits = [];
globalThis.setTimeout = (f, ms) => { if (ms) waits.push(ms); return 0; };
const c = card({ _h: {}, _days: () => 7, _deviceConfirm: async () => {}, _render() {}, _searchSoon() {},
  classList: { toggle() {} }, _trLoad() {}, _welcomeCheck: async () => {},
  _newsCheck() {}, _tapCheck() {}, _votesCheck() {},
  _api: async (p) => {
    if (p === "stock") { if (answer) throw Object.assign(new Error("no"), { status: answer }); return { items: [] }; }
    return p === "status" ? { pantry: !off } : { days: [] };
  } });
const out = [], look = async (n = 1) => { while (n--) await c._load(); out.push(waits.splice(0).length); };
await look(); await look(4); answer = 0; await look(); answer = 429; await look();      // read once: counted anew
answer = 500; await look(); answer = 429; off = true; await look();
globalThis.setTimeout = real; console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [1, 2, 0, 1, 0, 0])

    def test_a_refused_pantry_leaves_the_saved_copy_even_when_none_is_on_screen(self):
        r = run(r"""
const src = "fooodie_snapshot:Anna:src:";
// the saved copy still holds the pantry; the screen has none (the last load could not reach it)
localStorage.setItem(src + "days", JSON.stringify({ at: Date.now(), began: 1, state: JSON.stringify([{ days: [] }, {}, { items: [1] }]) }));
const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
  _plan: { days: [] }, _pantry: null, _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {},
  classList: { toggle() {} },
  _api: async (p) => {
    if (p === "stock") throw Object.assign(new Error("no"), { status: 403 });
    if (p === "status") return {};
    throw Object.assign(new Error("away"), { status: 500 });
  } });
localStorage.setItem(src + "3days", JSON.stringify({ at: Date.now(), began: 1, state: JSON.stringify([{ days: [] }, {}, { items: [1] }]) }));
await c._load();
console.log(JSON.stringify({ saved: !!localStorage.getItem(src + "days"), other: !!localStorage.getItem(src + "3days") }));
""")
        self.assertEqual(r, {"saved": False, "other": False})   # the saved copies of the other periods go too

    def test_a_pantry_refused_to_this_device_is_no_refusal_of_the_plan(self):
        r = run(r"""
const out = [];
for (const status of [403, 500]) {
  for (const k of Object.keys(store)) delete store[k];
  window.__fooodieRefused = {};                // the page forgets too (a new page)
  const src = "fooodie_snapshot:Anna:src:";
  const before = JSON.stringify({ at: Date.now(), began: 1, state: JSON.stringify([{ days: ["old"] }, {}, { items: [1] }]) });
  localStorage.setItem(src + "days", before);
  const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
    _plan: {}, _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, _trLoad: async () => {},
    _welcomeCheck: async () => {}, _newsCheck() {}, _tapCheck() {}, _votesCheck() {}, classList: { toggle() {} },
    _api: async (p) => { if (p === "stock") throw Object.assign(new Error("no"), { status }); return p === "status" ? {} : { days: [] }; } });
  await c._load();
  const saved = localStorage.getItem(src + "days"), [days, , pantry] = JSON.parse(JSON.parse(saved).state);
  out.push({ status, kept: saved === before ? "as before" : [days.days, pantry], refused: !!localStorage.getItem("fooodie_refused:" + src), error: c._error,
             plan: !!(c._plan && c._plan.days), pantry: c._pantry });
}
console.log(JSON.stringify(out));
""")
        # not allowed for this device (“listed users only”, not confirmed yet): the plan is shown, without pantry, and saved
        self.assertEqual(r[0], {"status": 403, "kept": [[], None], "refused": False, "error": None, "plan": True, "pantry": None})
        # pantry away a moment: the plan is shown, the saved copy kept as it was (this load is incomplete)
        self.assertEqual(r[1], {"status": 500, "kept": "as before", "refused": False, "error": None, "plan": True, "pantry": None})

    def test_an_empty_pantry_answer_keeps_the_saved_copy(self):
        r = run(r"""
const src = "fooodie_snapshot:Anna:src:", out = [];
const before = JSON.stringify({ at: Date.now(), began: 1, state: JSON.stringify([{ days: [] }, {}, { items: [1] }]) });
for (const [answer, wasOff] of [[null], [""], ["<html>", true], [{ items: [2] }]]) {      // (or switched on just now)
  localStorage.setItem(src + "days", before);
  const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
    _plan: {}, _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, _trLoad: async () => {},
    _welcomeCheck: async () => {}, _newsCheck() {}, _tapCheck() {}, _votesCheck() {}, classList: { toggle() {} },
    _status: wasOff ? { pantry: false } : null,
    _api: async (p) => p === "stock" ? answer : p === "status" ? {} : { days: [] } });
  await c._load();
  out.push([localStorage.getItem(src + "days") === before, c._pantry]);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [[True, None], [True, None], [True, None], [False, {"items": [2]}]])

    def test_the_saved_plan_is_the_one_of_the_day_where_fooodie_runs(self):
        r = run(r"""
const NOW = Date.UTC(2026, 11, 11, 23, 30);         // half past eleven in the evening (UTC)
Date.now = () => NOW;
const out = [];
const make = (day, offset) => card({
  _h: { user: { name: "Anna" } }, _snapSource: () => "fooodie_snapshot:Anna:src:", _days: () => 7,
  _plan: {}, _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, _trLoad: async () => {},
  _welcomeCheck: async () => {}, _newsCheck() {}, _tapCheck() {}, _votesCheck() {}, classList: { toggle() {} },
  _api: async (p) => p === "stock" ? { items: [] } : p === "status" ? {}
    : { days: [{ date: day }], utc_offset: offset } });
const saved = () => Object.keys(store).filter((k) => k.startsWith("fooodie_snapshot:")).map((k) => k.split(":")[4]);
localStorage.setItem("fooodie_utc_offset", "0");
await make("2026-12-12", 60)._load();               // this browser took it for the 11th: not saved under that day …
out.push(saved(), make("", 0)._todayThere());       // … and now it knows that it is the 12th there
await make("2026-12-12", 60)._load();
out.push(saved());
const chosen = make("2026-12-20", 60); chosen._start = "2026-12-20"; await chosen._load(); out.push(saved());
await make("2026-12-12")._load();                   // an older Fooodie does not say it
for (const left of [localStorage.getItem("fooodie_utc_offset"), "{", "1e300"]) {      // this browser's own day
  localStorage.setItem("fooodie_utc_offset", left);
  out.push(make("", 0)._todayThere() === make("", 0)._iso(new Date()));
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [[], "2026-12-12", ["2026-12-12"], ["2026-12-12", "2026-12-20"], True, True, True])

    def test_a_language_changed_while_loading_saves_nothing(self):
        r = run(r"""
let lang = "en";
const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => "fooodie_snapshot:Anna:src:" + lang, _snapSource: () => "fooodie_snapshot:Anna:src:",
  _days: () => 7, _plan: {}, _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, _trLoad: async () => {},
  _welcomeCheck: async () => {}, _newsCheck() {}, _tapCheck() {}, _votesCheck() {}, classList: { toggle() {} },
  _api: async (p) => { lang = "de"; return p === "status" ? {} : { days: [] }; } });
await c._load();
console.log(JSON.stringify({ en: localStorage.getItem("fooodie_snapshot:Anna:src:en"), de: localStorage.getItem("fooodie_snapshot:Anna:src:de") }));
""")
        self.assertEqual(r, {"en": None, "de": None})

    def test_a_refusal_after_another_request_failed_still_forgets_the_saved_plans(self):
        r = run(r"""
const src = "fooodie_snapshot:Anna:src:";
localStorage.setItem(src + "days", JSON.stringify({ at: Date.now(), began: 1, state: "[]" }));
let refuse; const renders = [];
const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
  _plan: {}, _deviceConfirm: async () => {}, _render() { renders.push(this._plan); }, _searchSoon() {}, _loadSoon() {},
  classList: { toggle() {} },
  _api: (p) => p === "plan?days=7&who=Anna" ? Promise.reject(new Error("offline"))
    : p === "status" ? new Promise((ok, no) => { refuse = () => no(Object.assign(new Error("no"), { status: 403 })); }) : Promise.resolve({}) });
c._fromSnap = true;                                // the saved plan is shown
await c._load();                                   // the plan failed first: the load is over …
const before = !!localStorage.getItem(src + "days");
refuse(); await new Promise((ok) => setTimeout(ok, 0));   // … then the status is refused
console.log(JSON.stringify({ before, after: !!localStorage.getItem(src + "days"), refused: !!localStorage.getItem("fooodie_refused:" + src),
  shown: renders[renders.length - 1] }));
""")
        self.assertEqual(r, {"before": True, "after": False, "refused": True, "shown": None})   # drawn again without it

    def test_a_refusal_takes_the_saved_plan_off_every_card_of_that_person_and_source(self):
        r = run(r"""
globalThis.document = { hidden: true };
const make = (who, source) => card({ _h: { user: { name: who } }, _snapSource: () => source, _fromSnap: true, _snapRefusals: 0, _plan: { days: [] },
  _render() { this.drawn = true; }, _searchSoon() {}, _timersWatch() {}, shadowRoot: null });
const same = make("Anna", "s:Anna:"), other = make("Ben", "s:Ben:"), elsewhere = make("Anna", "s:Anna:");
for (const c of [same, other, elsewhere]) { c.connectedCallback(); clearInterval(c._clock); clearInterval(c._tlook); }
dispatchEvent(new CustomEvent("fooodie-refused", { detail: "s:Anna:" }));           // a card of this tab
const tab = { gone: same._plan === null, other: !!other._plan };
same._fromSnap = true; same._plan = {};
const storage = new Event("storage"); storage.key = "fooodie_refused:s:Anna:";      // another tab
dispatchEvent(storage);
const afterTab = same._plan === null;
same.disconnectedCallback(); clearTimeout(same._goneTimer);
same._fromSnap = true; same._plan = {};
dispatchEvent(new CustomEvent("fooodie-refused", { detail: "s:Anna:" }));
console.log(JSON.stringify({ tab, afterTab, away: !!same._plan, elsewhere: elsewhere._plan === null }));
""")
        self.assertEqual(r["tab"], {"gone": True, "other": True})      # only this person and source
        self.assertTrue(r["afterTab"])
        self.assertTrue(r["away"])                                     # a card taken away listens no more
        self.assertTrue(r["elsewhere"])

    def test_an_answer_asked_before_a_refusal_elsewhere_is_not_shown(self):
        r = run(r"""
const src = "fooodie_snapshot:Anna:src:";
const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
  _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, classList: { toggle() {} },
  _api: async (p) => { localStorage.setItem("fooodie_refused:" + src, String(Date.now() + 1)); return p === "status" ? {} : { days: [] }; } });
await c._load();
console.log(JSON.stringify({ plan: c._plan || null, saved: localStorage.getItem(src + "days"), loading: c._loading, again: c._loadAgain }));
""")
        self.assertEqual(r, {"plan": None, "saved": None, "loading": False, "again": True})   # asked again at once

    def test_a_refusal_counts_on_the_page_when_local_storage_is_refused(self):
        r = run(r"""
const src = "fooodie_snapshot:Anna:src:";
const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
  _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, classList: { toggle() {} },
  // another card's 403 arrives while this load is under way – and this browser refuses localStorage
  _api: async (p) => { fooodieRefusedNow(src); return p === "status" ? {} : { days: [] }; } });
localStorage.getItem = () => { throw new Error("denied"); }; localStorage.setItem = () => { throw new Error("denied"); };
await c._load();
console.log(JSON.stringify({ plan: c._plan || null, again: c._loadAgain, at: fooodieRefusedAt(src) > 0 }));
""")
        self.assertEqual(r, {"plan": None, "again": True, "at": True})   # the answer is discarded, asked again

    def test_a_refusal_stamp_after_now_does_not_count(self):
        r = run(r"""
window.__fooodieRefused = {};
localStorage.setItem("fooodie_refused:s:", String(Date.now() + 3600e3));   // the clock was set back an hour since
const future = fooodieRefusedAt("s:");
localStorage.setItem("fooodie_refused:s:", String(Date.now() - 1000));
console.log(JSON.stringify({ future, past: fooodieRefusedAt("s:") > 0 }));
""")
        self.assertEqual(r, {"future": 0, "past": True})

    def test_a_refusal_on_this_page_counts_whatever_the_clock_did(self):
        r = run(r"""
window.__fooodieRefused = {}; window.__fooodieRefusals = {};
// a broken stamp in storage that lies an hour ahead; writing refused: the refusal now is kept on the page only
localStorage.setItem("fooodie_refused:s:", String(Date.now() + 3600e3));
const write = localStorage.setItem; localStorage.setItem = () => { throw new Error("full"); };
fooodieRefusedNow("s:");
const kept = fooodieRefusedAt("s:") > 0;             // the page's stamp still counts
localStorage.setItem = write;
const src = "fooodie_snapshot:Anna:src:";
const realNow = Date.now;
const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
  _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, classList: { toggle() {} },
  // another card's 403 while this load is under way – and the clock is set back an hour meanwhile
  _api: async (p) => { if (p === "status") { fooodieRefusedNow(src); Date.now = () => realNow() - 3600e3; } return p === "status" ? {} : { days: [] }; } });
await c._load();
Date.now = realNow;
console.log(JSON.stringify({ kept, plan: c._plan || null, again: c._loadAgain }));
""")
        self.assertEqual(r, {"kept": True, "plan": None, "again": True})

    def test_a_fresh_plan_without_the_pantry_is_no_longer_the_saved_copy(self):
        r = run(r"""
const src = "fooodie_snapshot:Anna:src:";
const c = card({ _h: { user: { name: "Anna" } }, _snapKey: () => src + "days", _snapSource: () => src, _days: () => 7,
  _plan: { days: ["saved"] }, _fromSnap: 1000, _snapTried: true,
  _deviceConfirm: async () => {}, _render() {}, _searchSoon() {}, _loadSoon() {}, _trLoad: async () => {},
  _welcomeCheck: async () => {}, _newsCheck() {}, _tapCheck() {}, _votesCheck() {}, classList: { toggle() {} },
  _api: async (p) => { if (p === "stock") throw new Error("offline"); return p === "status" ? {} : { days: ["fresh"] }; } });
await c._load();
const flag = c._fromSnap;
dispatchEvent(new CustomEvent("fooodie-refused", { detail: src }));     // a refusal elsewhere afterwards
console.log(JSON.stringify({ flag, plan: c._plan && c._plan.days[0], saved: localStorage.getItem(src + "days") }));
""")
        self.assertEqual(r, {"flag": False, "plan": "fresh", "saved": None})   # shown, kept, but not saved (incomplete)

    def test_a_card_coming_back_after_a_refusal_drops_its_saved_plan(self):
        r = run(r"""
globalThis.document = { hidden: true };
const c = card({ _h: { user: { name: "Anna" } }, _snapSource: () => "s:Anna:", _plan: { days: [] }, _fromSnap: 1000,
  _snapRefusals: 0, _render() {}, _searchSoon() {}, shadowRoot: null });
localStorage.setItem("fooodie_refused:s:Anna:", "500");                     // refused before it was shown: stays
c.connectedCallback(); clearInterval(c._clock); clearInterval(c._tlook);
const kept = !!c._plan;
localStorage.setItem("fooodie_refused:s:Anna:", "2000");                    // refused while it was away: goes
c.connectedCallback(); clearInterval(c._clock); clearInterval(c._tlook);
console.log(JSON.stringify({ kept, gone: c._plan === null }));
""")
        self.assertEqual(r, {"kept": True, "gone": True})

    def test_a_card_coming_back_drops_its_saved_plan_after_a_refusal_on_the_page_whatever_the_clock_did(self):
        r = run(r"""
globalThis.document = { hidden: true };
window.__fooodieRefused = {}; window.__fooodieRefusals = {};
const c = card({ _h: { user: { name: "Anna" } }, _snapSource: () => "s:Anna:", _plan: { days: [] }, _fromSnap: Date.now(),
  _snapRefusals: 0, _render() {}, _searchSoon() {}, shadowRoot: null });
c.connectedCallback(); clearInterval(c._clock); clearInterval(c._tlook);
const kept = !!c._plan;
// another card is refused while this one is away; then the clock goes back an hour: the stamps lie ahead and no longer count
fooodieRefusedNow("s:Anna:");
const now = Date.now; Date.now = () => now() - 3600e3;
c.connectedCallback(); clearInterval(c._clock); clearInterval(c._tlook);
const stamp = fooodieRefusedAt("s:Anna:");
Date.now = now;
console.log(JSON.stringify({ kept, stamp, gone: c._plan === null }));
""")
        self.assertEqual(r, {"kept": True, "stamp": 0, "gone": True})
