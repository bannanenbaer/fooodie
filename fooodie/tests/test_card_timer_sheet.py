# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: the timer sheet on top of cooking mode (run in node with a small stand-in DOM)."""
import unittest

from tests.test_card_startup import NODE, run

DOM = r"""
globalThis.T = (s, ...v) => (Array.isArray(s) ? s.reduce((a, x, i) => a + x + (i < v.length ? v[i] : ""), "") : s);
const root = { activeElement: null };
class El {
  constructor(tag, cls, text) {
    this.tagName = tag; this.className = cls || ""; this.textContent = text == null ? "" : String(text);
    this.children = []; this.parent = null; this.dataset = {}; this.attrs = {}; this.on = {}; this.hidden = false; this.inert = false; this.value = "";
  }
  get classList() { const c = this.className.split(" "); return { contains: (x) => c.includes(x),
    remove: (x) => { this.className = c.filter((y) => y !== x).join(" "); },
    add: (x) => { if (!c.includes(x)) this.className = [...c, x].join(" "); },
    toggle: (x, on) => { this.className = [...c.filter((y) => y !== x), ...(on ? [x] : [])].join(" "); } }; }
  get lastChild() { return this.children[this.children.length - 1]; }
  get isConnected() { let e = this; while (e.parent) e = e.parent; return e === root.top; }
  append(...k) { for (const x of k) { if (x.parent) x.remove(); x.parent = this; this.children.push(x); } }
  remove() { if (this.parent) this.parent.children = this.parent.children.filter((x) => x !== this); this.parent = null; }
  replaceChildren(...k) { for (const x of [...this.children]) x.remove(); this.append(...k); }
  all() { return this.children.flatMap((x) => [x, ...x.all()]); }
  matches(sel) { return sel.split(",").some((s) => { s = s.trim().split(" ").pop(); return s.startsWith(".") ? this.classList.contains(s.slice(1))
    : s === "[data-timer]" ? "timer" in this.dataset : s === this.tagName; }); }
  querySelector(sel) { return this.all().find((x) => x.matches(sel)) || null; }
  querySelectorAll(sel) { return this.all().filter((x) => x.matches(sel)); }
  contains(x) { while (x) { if (x === this) return true; x = x.parent; } return false; }
  setAttribute(k, v) { this.attrs[k] = v; }
  addEventListener(k, f) { this.on[k] = f; }
  focus() { root.activeElement = this; }
}
const el = (t, c, x) => new El(t, c, x);
const top = el("div", "top"); root.top = top;
const behind = el("div", "card");            // the page behind cooking mode
const timers = (o) => card(Object.assign({ _c: {},
  shadowRoot: { get activeElement() { return root.activeElement; }, contains: (x) => top.contains(x),
    querySelectorAll: () => [behind] },
  _el: el, _button: (text, act, cls) => Object.assign(el("button", cls, text), { act }),
  _gselect: () => Object.assign(el("div", "gsel"), { value: "once" }),
  _timerSound: () => ({ unlock() {} }), _timersWatch() {}, _message() {}, _load() {}, _timerAnswered(id) { (this.answered = this.answered || []).push(id); },
  _run: (f) => f(),
}, o));
const key = (k, shift) => { let stopped = false, prevented = false;
  return { e: { key: k, shiftKey: !!shift, stopPropagation() { stopped = true; }, preventDefault() { prevented = true; } },
           get stopped() { return stopped; }, get prevented() { return prevented; } }; };
// cooking mode: its content and its ⏱ button
const cooking = () => { const k = el("div", "cook"); const back = el("button", "button cook-timer"); const step = el("div", "step");
  k.append(back, step); top.replaceChildren(); top.append(k); return { k, back, step }; };
"""


def go(script):
    return run(DOM + script)


@unittest.skipUnless(NODE, "node not installed")
class TimerSheet(unittest.TestCase):
    def test_the_sheet_holds_the_keyboard_and_escape_closes_only_it(self):
        r = go(r"""
const { k, back, step } = cooking();
const c = timers({ _api: async () => ({ timers: [], people: [] }) });
await c._f_timers({ within: k });
const sheet = k.querySelector(".cook-sheet"), box = sheet.children[0];
const open = { inert: [back.inert, step.inert, behind.inert, sheet.inert],
               role: box.attrs.role, modal: box.attrs["aria-modal"],
               name: box.attrs["aria-label"], focus: root.activeElement === box };
// Tab from the last field goes round to the first; Shift+Tab from the first to the last
const fields = box.querySelectorAll("button, input");
const fromBox = key("Tab", true); sheet.on.keydown(fromBox.e);      // Shift+Tab on the sheet itself: its last field
const boxBack = fromBox.prevented && root.activeElement === fields[fields.length - 1];
fields[fields.length - 1].focus(); const tab = key("Tab"); sheet.on.keydown(tab.e);
const toFirst = tab.prevented && root.activeElement === fields[0];
const shiftTab = key("Tab", true); sheet.on.keydown(shiftTab.e);
const toLast = shiftTab.prevented && root.activeElement === fields[fields.length - 1];
const esc = key("Escape"); sheet.on.keydown(esc.e);
clearInterval(c._timerDialogTick);
console.log(JSON.stringify({ open, boxBack, toFirst, toLast, stopped: esc.stopped, gone: !k.querySelector(".cook-sheet"),
  cooking: top.contains(k), after: [back.inert, step.inert, behind.inert], focusBack: root.activeElement === back }));
""")
        self.assertEqual(r["open"], {"inert": [True, True, True, False],
                                     "role": "dialog", "modal": "true", "name": "⏱ Timers", "focus": True})
        self.assertTrue(r["boxBack"])
        self.assertTrue(r["toFirst"])
        self.assertTrue(r["toLast"])
        self.assertTrue(r["stopped"])                                   # Escape does not reach cooking mode
        self.assertTrue(r["gone"])
        self.assertTrue(r["cooking"])                                   # cooking mode stays open
        self.assertEqual(r["after"], [False, False, False])
        self.assertTrue(r["focusBack"])                                 # the keyboard is back on ⏱

    def test_a_start_answered_after_the_sheet_closed_still_reaches_cooking_mode(self):
        r = go(r"""
const { k, back } = cooking();
let release; const told = [];
const c = timers({ _api: (p, body) => body ? new Promise((ok) => { release = ok; }) : Promise.resolve({ timers: [], people: [] }) });
await c._f_timers({ within: k, started: (list, asked, change) => told.push({ n: list.length, change }) });
const sheet = k.querySelector(".cook-sheet");
const start = sheet.querySelector(".blue").act();               // ask to start …
sheet.on.keydown(key("Escape").e);                              // … and close the sheet before the answer
const other = el("div", "cook-sheet"); k.append(other);         // a new sheet opened meanwhile
release({ timer: { id: 5, label: "Timer", rest: 600, seconds: 600 }, timers: [{ id: 5, rest: 600 }] }); await start;
clearInterval(c._timerDialogTick);
console.log(JSON.stringify({ told, otherStays: k.contains(other), seed: c._twSeed.map((t) => t.id) }));
""")
        self.assertEqual(r["told"], [{"n": 1, "change": {"added": {"id": 5, "label": "Timer", "rest": 600, "seconds": 600}}}])
        self.assertTrue(r["otherStays"])                                # only its own sheet is closed
        self.assertEqual(r["seed"], [5])                                # the bar shows it at once

    # the clock and the waits of the page, turned by hand
    CLOCK = r"""
let now = 1e12; Date.now = () => now; const waits = new Map(); let nr = 0;
globalThis.setTimeout = (f, ms) => { waits.set(++nr, { f, at: now + ms }); return nr; };
globalThis.clearTimeout = (n) => waits.delete(n);
globalThis.setInterval = () => 0; globalThis.clearInterval = () => {};
const later = (ms) => { now += ms; for (const [n, w] of [...waits]) if (w.at <= now) { waits.delete(n); w.f(); } };
"""

    def test_a_running_timer_ends_in_cooking_mode_only_with_a_second_tap(self):
        r = go(self.CLOCK + r"""
const c = timers({}); const ended = [], seen = [];
const a = { step: 1, label: "Curry" }, b = { step: null, label: "Tee" };
const paint = () => { for (const t of [a, b]) c._timerChip(t, sure, (x) => ended.push(x.label), "9:05"); };
const sure = c._twoTaps(paint); paint();
const see = (what) => seen.push([what, a.chip.textContent, a.chip.className, b.chip.textContent, ended.length]);
const tap = (t) => { t.chip.act(); paint(); };
see("start"); const title = a.chip.title;
tap(a); see("one tap");
later(100); tap(a); later(300); tap(a); see("double tap, key held");
later(5000); see("left alone");
tap(a); now += 6000; paint(); see("the browser calls back late"); tap(a); see("too late: asks again"); later(5000);
tap(a); later(1000); tap(b); see("another one");
later(1000); tap(a); see("back to the first");
later(1000); tap(a); see("second tap");
a.alarm = true; paint(); see("rings"); const ringing = a.chip.title;
later(1000); tap(a); see("one tap while it rings");
console.log(JSON.stringify({ seen, title, ringing, ended }));
""")
        plain, red = "button c-chip", "button c-chip red"
        self.assertEqual(r["seen"], [
            ["start", "⏱ 2 · 9:05", plain, "⏱ Tee · 9:05", 0],
            ["one tap", "⏱ 2 · Stop?", red, "⏱ Tee · 9:05", 0],
            ["double tap, key held", "⏱ 2 · Stop?", red, "⏱ Tee · 9:05", 0],
            ["left alone", "⏱ 2 · 9:05", plain, "⏱ Tee · 9:05", 0],
            ["the browser calls back late", "⏱ 2 · 9:05", plain, "⏱ Tee · 9:05", 0],
            ["too late: asks again", "⏱ 2 · Stop?", red, "⏱ Tee · 9:05", 0],
            ["another one", "⏱ 2 · 9:05", plain, "⏱ Tee · Stop?", 0],
            ["back to the first", "⏱ 2 · Stop?", red, "⏱ Tee · 9:05", 0],
            ["second tap", "⏱ 2 · 9:05", plain, "⏱ Tee · 9:05", 1],
            ["rings", "⏰ 2 · 9:05", "button c-chip alarm", "⏱ Tee · 9:05", 1],
            ["one tap while it rings", "⏰ 2 · 9:05", "button c-chip alarm", "⏱ Tee · 9:05", 2]])
        self.assertEqual((r["title"], r["ringing"]), ("Timer for step 2 – tap twice to stop", "Timer for step 2 – tap to stop"))

    COOKING = r"""
Object.assign(El.prototype, { getClientRects: () => [1], style: { setProperty() {} } });
globalThis.document = { documentElement: { style: {} }, body: { style: {} }, addEventListener() {}, removeEventListener() {} };
globalThis.addEventListener = globalThis.removeEventListener = () => {};
globalThis.getComputedStyle = () => ({ flexDirection: "column" });
const level = el("div", "level"); top.append(level); const posts = [];
const list = () => ({ timers: [{ id: 3, recipe_id: 7, step: 0, label: "Dal", rest: Math.round((1e12 + 600e3 - real) / 1000), seconds: 600 }] });
let real = 1e12, asked = 0;                                           // the time on the server
const recipe = { id: 7, title: "Dal", ingredients: [], steps: ["Rühren.", "Kochen."] };
const c = timers({ isConnected: true,
  _rcache: {}, _awakeOn() {}, _awakeOff() {}, _cookOpened: () => () => {}, _swipeLater() {}, _factor: () => 1, _remembered: (n, d) => d,
  _to() {}, _portionsChoice: () => el("span"), _stepTips: () => [], _scaleText: (x) => x, _timersFresh: (l) => l,
  _recipeSteps: (x) => ({ steps: x.steps, origin: [0, 1], mapping: [], components: [], tips: [] }),
  _notes: (x, step, after, field) => { const w = el("div", "notes"); w.append(field || el("textarea")); return w; },
  _api: async (p, body) => { if (body && p.startsWith("timers")) posts.push(p); if (p === "timers") asked++;
    return p === "timers" ? list() : p.startsWith("recipe") ? recipe : {}; } });
c.shadowRoot.querySelector = (s) => top.querySelector(s);
const settle = () => new Promise((ok) => setImmediate(ok)); const beats = [];
globalThis.setInterval = (f) => beats.push(f); const beat = async () => { for (const f of [...beats]) f(); await settle(); };
"""

    def test_the_whole_cooking_mode(self):
        """Its bar asks, too; a clock that jumped ahead lets no running timer ring on; a note not saved yet stays when paging."""
        r = go(self.CLOCK + self.COOKING + r"""
await c._cooking_mode({ id: 7 }, "", null); await settle();
const chip = () => top.querySelector(".c-chip"), out = { start: chip().textContent };
now += 3600e3; beats.at(-1)(); out.jumped = chip().textContent;     // only this device's clock
await beat(); await beat(); out.corrected = [chip().textContent, chip().className];
const page = async (n) => { const b = top.querySelector(".c-bottom").querySelectorAll(".c-large")[n]; b.act(); await settle(); };
const field = () => top.querySelector("textarea");
field().value = "mehr Salz"; await page(1); out.next = field().value; await page(0); out.back = field().value;
await chip().act(); out.asks = [chip().textContent, posts.length];
let held = 0; chip().on.keydown({ key: "Enter", repeat: true, preventDefault() { held++; } });
chip().on.keydown({ key: "Enter", preventDefault() { held += 10; } });
out.held = held;
now += 1000; const stopped = []; c._timerStop = async (id, _key, series) => { stopped.push([id, series]); };
const before = asked; await chip().act(); await settle(); out.stopped = [stopped, asked - before];
real = now + 600e3; await beat(); await beat(); await beat(); await beat(); await beat();
await chip().act(); out.rung = stopped.at(-1);             // rings: one tap, only this ringing
console.log(JSON.stringify(out));
""")
        self.assertEqual(r["start"], "⏱ 1 · 10:00")
        self.assertEqual(r["jumped"], "⏰ 1 · 0:00")
        self.assertEqual(r["corrected"], ["⏱ 1 · 10:00", "button c-chip"])
        self.assertEqual((r["next"], r["back"]), ("", "mehr Salz"))
        self.assertEqual(r["asks"], ["⏱ 1 · Stop?", 0])
        self.assertEqual(r["held"], 1)                                  # only the repeats of a key held down
        self.assertEqual(r["stopped"], [[[3, True], [3, False]], 1])    # the whole of it, and the list is asked for at once
        self.assertEqual(r["rung"], [3, False])

    def test_cooking_mode_that_ends_with_the_sheet_open_leaves_the_page_in_reach(self):
        r = go(self.CLOCK + self.COOKING + r"""
await c._cooking_mode({ id: 7 }, "", null); await settle();
await c._f_timers({ within: top.querySelector(".cook-timer").parent.parent }); const during = behind.inert;
c._cookCleanup(); console.log(JSON.stringify([during, behind.inert]));
""")
        self.assertEqual(r, [True, False])

    def test_a_timer_that_is_due_ends_alone_and_a_series_with_what_still_rings(self):
        r = go(self.CLOCK + self.COOKING + r"""
await c._cooking_mode({ id: 7 }, "", null); await settle();
const chips = () => top.querySelectorAll(".c-chip"), stopped = [], out = {};
let ends = []; c._timerStop = async (id, _key, series) => { stopped.push([id, series]); return ends; };
now += 599e3; chips()[0].act(); now += 1500; chips()[0].act(); await settle();       // due between the taps, not seen by the clock yet
out.due = stopped.at(-1);
const both = [{ id: 5, recipe_id: null, step: null, label: "Tee", rest: 0, seconds: 60 },
  { id: 6, recipe_id: null, step: null, label: "Tee", rest: 50, seconds: 60 },
  { id: 8, recipe_id: null, step: null, label: "Ei", rest: 0, seconds: 60 }];
c._api = async () => ({ timers: both }); for (const f of [...beats]) f(); await settle(); for (const f of [...beats]) f();
out.before = chips().map((x) => x.textContent);
c._api = () => new Promise(() => {}); ends = [5, 6];                                 // the next list never comes
const running = chips().find((x) => x.textContent.startsWith("⏱")); running.act(); now += 1000; running.act(); await settle();
out.after = chips().map((x) => x.textContent); out.series = stopped.at(-1);
console.log(JSON.stringify(out));
""")
        self.assertEqual(r["due"], [3, False])                          # only this ringing: its next times stay
        self.assertEqual(r["before"], ["⏰ Tee · 0:00", "⏱ Tee · 0:50", "⏰ Ei · 0:00"])
        self.assertEqual((r["series"], r["after"]), ([6, True], ["⏰ Ei · 0:00"]))

    def test_a_key_held_down_in_the_sheet_starts_none(self):
        r = go("""
const { k } = cooking(), c = timers({ _api: async () => ({ timers: [], people: [] }) });
await c._f_timers({ within: k });
let held = 0; k.querySelector(".blue").on.keydown({ key: "Enter", repeat: true, preventDefault() { held++; } });
clearInterval(c._timerDialogTick);
console.log(held);
""")
        self.assertEqual(r, 1)

    def test_and_in_the_timer_sheet(self):
        r = go(self.CLOCK + r"""
const { k } = cooking(); const stopped = [], seen = [];
const list = [{ id: 3, label: "Nudeln", rest: 60, every: 60, times: 2 }, { id: 4, label: "Tee", rest: 0, every: 60, times: 2 }];
const c = timers({ _api: async (p, body) => { if (body) stopped.push([p, body.series]); return { timers: list, people: [] }; },
                   _timersFresh: (l) => l, _timerClock: (s) => String(s) });
await c._f_timers({ within: k });
const buttons = () => k.querySelector(".list").querySelectorAll("button");
const see = () => seen.push([buttons().map((b) => b.textContent), stopped.length]);
await buttons()[0].act(); see();
now += 1000; await buttons()[0].act(); see();          // the list is drawn again after it: asks no more
await buttons()[1].act(); see();                       // rings: one tap
console.log(JSON.stringify({ seen, stopped }));
""")
        self.assertEqual(r["seen"], [[["Stop?", "Stop"], 0], [["Stop", "Stop"], 1], [["Stop", "Stop"], 2]])
        # the running one ends as a whole, of the ringing one only this time
        self.assertEqual(r["stopped"], [["timers/3/stop", True], ["timers/4/stop", False]])

    def test_a_stop_answered_late_tells_cooking_mode_which_timer_ended(self):
        r = go(r"""
const { k } = cooking();
let release; const told = [];
const c = timers({ _api: (p, body) => body ? new Promise((ok) => { release = ok; })
                                           : Promise.resolve({ timers: [{ id: 3, label: "Nudeln", rest: 0 }], people: [] }),
                   _timersFresh: (l) => l, _timerClock: (s) => String(s) });
await c._f_timers({ within: k, started: (list, asked, change) => told.push(change) });
const button = k.querySelector(".list").querySelector("button"); button.focus();   // the keyboard on Stop
const stop = button.act();
release({ timers: [], stopped: [3, 4] }); await stop;   // a series: its next time ended too
clearInterval(c._timerDialogTick);
console.log(JSON.stringify({ told, left: k.querySelector(".list").children.length, onStart: root.activeElement === k.querySelector(".blue"),
  answered: c.answered }));
""")
        self.assertEqual(r["told"], [{"stopped": [3, 4]}])
        self.assertEqual(r["left"], 0)
        self.assertTrue(r["onStart"])                                   # the keyboard stays in the sheet
        self.assertEqual(r["answered"], [3, 4])                         # a late list cannot bring either back
