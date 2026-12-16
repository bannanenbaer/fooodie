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
  get classList() { const c = this.className.split(" "); return { contains: (x) => c.includes(x), toggle() {}, add() {} }; }
  get lastChild() { return this.children[this.children.length - 1]; }
  get isConnected() { let e = this; while (e.parent) e = e.parent; return e === root.top; }
  append(...k) { for (const x of k) { if (x.parent) x.remove(); x.parent = this; this.children.push(x); } }
  remove() { if (this.parent) this.parent.children = this.parent.children.filter((x) => x !== this); this.parent = null; }
  replaceChildren() { for (const x of [...this.children]) x.remove(); }
  all() { return this.children.flatMap((x) => [x, ...x.all()]); }
  matches(sel) { return sel.split(",").some((s) => { s = s.trim(); return s.startsWith(".") ? this.classList.contains(s.slice(1)) : s === this.tagName; }); }
  querySelector(sel) { return this.all().find((x) => x.matches(sel)) || null; }
  querySelectorAll(sel) { return this.all().filter((x) => x.matches(sel)); }
  contains(x) { while (x) { if (x === this) return true; x = x.parent; } return false; }
  setAttribute(k, v) { this.attrs[k] = v; }
  addEventListener(k, f) { this.on[k] = f; }
  focus() { root.activeElement = this; }
}
const el = (t, c, x) => new El(t, c, x);
const top = el("div", "top"); root.top = top;
const timers = (o) => card(Object.assign({
  shadowRoot: { get activeElement() { return root.activeElement; }, contains: (x) => top.contains(x) },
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
const open = { inert: [back.inert, step.inert, sheet.inert], role: box.attrs.role, modal: box.attrs["aria-modal"],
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
  cooking: top.contains(k), after: [back.inert, step.inert], focusBack: root.activeElement === back }));
""")
        self.assertEqual(r["open"], {"inert": [True, True, False], "role": "dialog", "modal": "true", "name": "⏱ Timers", "focus": True})
        self.assertTrue(r["boxBack"])
        self.assertTrue(r["toFirst"])
        self.assertTrue(r["toLast"])
        self.assertTrue(r["stopped"])                                   # Escape does not reach cooking mode
        self.assertTrue(r["gone"])
        self.assertTrue(r["cooking"])                                   # cooking mode stays open
        self.assertEqual(r["after"], [False, False])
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

    def test_a_stop_answered_late_tells_cooking_mode_which_timer_ended(self):
        r = go(r"""
const { k } = cooking();
let release; const told = [];
const c = timers({ _api: (p, body) => body ? new Promise((ok) => { release = ok; })
                                           : Promise.resolve({ timers: [{ id: 3, label: "Nudeln", rest: 60 }], people: [] }),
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
