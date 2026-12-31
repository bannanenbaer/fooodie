# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js: cooking mode outlives a lost connection (Home Assistant builds its page anew) and a reload of the page
(Benno, 25.12.2026: the kitchen tablet left it at every short cut). Run in node with a small stand-in page."""
import unittest

from tests.test_card_startup import NODE, run
from tests.test_card_timer_sheet import DOM

PAGE = DOM + r"""
let now = 1e12, clockMoved = 0; Date.now = () => now + clockMoved; performance.now = () => now - 1e12;
let jobs = [], no = 0;
globalThis.setTimeout = (f, ms = 0, ...a) => { jobs.push({ no: ++no, at: now + ms, f: () => f(...a) }); return no; };
globalThis.setInterval = (f, ms) => { const j = { no: ++no, every: ms, at: now + ms, f }; jobs.push(j); return j.no; };
globalThis.clearTimeout = globalThis.clearInterval = (n) => { jobs = jobs.filter((j) => j.no !== n); };
const settle = async () => { for (let n = 0; n < 4; n++) await new Promise((ok) => setImmediate(ok)); };
const pass = async (ms) => {                                          // time goes by, in order
  const end = now + ms;
  for (;;) {
    const j = jobs.filter((x) => x.at <= end).sort((a, b) => a.at - b.at || a.no - b.no)[0];
    if (!j) break;
    now = Math.max(now, j.at);
    if (j.every) j.at = now + j.every; else jobs = jobs.filter((x) => x !== j);
    j.f(); await settle();
  }
  now = end;
};
let on = {}; const said = [], awake = [], session = {};
globalThis.CustomEvent = class { constructor(type, o) { this.type = type; this.detail = o.detail; } };
globalThis.addEventListener = (n, f) => { (on[n] = on[n] || new Set()).add(f); };
globalThis.removeEventListener = (n, f) => { if (on[n]) on[n].delete(f); };
globalThis.dispatchEvent = (e) => { if (e.type === "fooodie-cooking") said.push([e.detail.active, e.detail.recipe_id]); };
const fire = (n, e = {}) => [...(on[n] || [])].forEach((f) => f(e));
globalThis.parent = globalThis; globalThis.location = { pathname: "/home/kitchen" };
globalThis.sessionStorage = { getItem: (k) => (k in session ? session[k] : null), setItem: (k, v) => { session[k] = v; } };
globalThis.getComputedStyle = () => ({ flexDirection: "column" });
Object.assign(El.prototype, { getClientRects: () => [1], style: { setProperty() {} }, closest: () => null });
// the page: boxes with cards in them (their callbacks as in the browser)
class Box {
  constructor(shown) { this.shown = shown; this.kids = []; }
  leave(x) { const was = x.parentNode; if (!was) return;
    was.kids = was.kids.filter((y) => y !== x); x.parentNode = null; if (was.shown && x.disconnectedCallback) x.disconnectedCallback(); }
  append(x) { this.leave(x); x.parentNode = this; this.kids.push(x); if (this.shown && x.connectedCallback) x.connectedCallback(); }
  replaceChild(x, old) { this.leave(x); this.leave(old); this.append(x); }
  show(v) { this.shown = v; for (const x of [...this.kids]) if (x.connectedCallback) { if (v) x.connectedCallback(); else x.disconnectedCallback(); } }
}
Object.defineProperty(HTMLElement.prototype, "isConnected", { get() { return !!(this.parentNode && this.parentNode.shown); } });
HTMLElement.prototype.remove = function () { this.parentNode.leave(this); };
let body = new Box(true), dash = new Box(true);
globalThis.document = { documentElement: { style: {} }, body, addEventListener() {}, removeEventListener() {}, createComment: () => ({}) };
body.style = {};
let ready = new Set(), offline = false, refuse = 0;
const connection = { addEventListener: (n, f) => ready.add(f), removeEventListener: (n, f) => ready.delete(f) };
const recipe = { id: 7, title: "Dal", ingredients: ["1 Zwiebel"], steps: ["Rühren.", "Kochen.", "Essen."] };
let list = [{ id: 3, recipe_id: 7, step: 0, label: "Dal", rest: 600, seconds: 600 }], listAt = now; const posts = [];
const api = async (p, b) => {
  if (b && p.startsWith("assist")) posts.push([b.action, b.step, offline ? "lost" : "there"]);
  if (offline) throw new Error("no network");
  if (p.startsWith("assist/cooking?")) return { on: false };           // no voice assistant
  if (refuse && p.startsWith("recipe/")) throw Object.assign(new Error("no"), { status: refuse });
  return p === "timers" ? { timers: list.map((t) => ({ ...t, rest: t.rest - (now - listAt) / 1000 })) } : p.startsWith("recipe/") ? recipe : {};
};
const loads = [];
const make = (name, o = {}) => {                                      // as Home Assistant makes one: configured, with hass, put in its place
  const tree = el("div", "tree"), level = el("div", "level"), names = new Set(); tree.append(level); top.append(tree);
  const c = card({ name, _c: { size: "calendar" }, parentNode: null, _el: el, tree, _rcache: {},
    shadowRoot: { get activeElement() { return root.activeElement; }, contains: (x) => tree.contains(x), querySelector: (s) => tree.querySelector(s),
      querySelectorAll: (s) => tree.querySelectorAll(s), append: (x) => tree.append(x) },
    _button: (text, act, cls) => Object.assign(el("button", cls, text), { act }), _timerSound: () => ({ unlock() {}, silence() {}, ring() {}, close() {} }),
    _awakeOn() { this._awake = true; this._awakeFetch = () => {}; awake.push("on"); },          // as a script on the tablet hooks in
    _awakeOff() { if (this._awake) { this._awake = false; awake.push("off"); } },
    _message() {}, _load() { loads.push(name); }, _rememberLoad() {}, _tapLater() {},
    _factor: () => 1, _remembered: (n, d) => d, _to() {},
    _portionsChoice: () => el("span"), _stepTips: () => [], _scaleText: (x) => x, _scale: (x) => x,
    _zLi: (x) => el("li", "", x), _sheetInert() {},
    _recipeSteps: (x) => ({ steps: x.steps, origin: x.steps.map((_, j) => j), mapping: [], components: [], tips: [] }),
    _notes: () => el("div", "notes"), _api: api, ...o });
  Object.defineProperty(c, "classList", { value: { add: (x) => names.add(x), remove: (x) => names.delete(x),
    contains: (x) => names.has(x) } });
  c.hass = { user: { name: o.who || "Kiosk" }, language: "en", connection };
  return c;
};
const see = (c) => { const k = c.tree.querySelector(".cook"); if (!k) return null;
  const chip = k.querySelector(".c-chip"); return [k.querySelector(".c-number").textContent, chip && chip.textContent]; };
const tap = async (c, text) => {
  c._cookTouched = now; c.tree.querySelector(".cook").all().find((b) => b.act && b.textContent.startsWith(text)).act(); await settle();
};
const reload = async (o) => {                                         // the page goes and comes: only the browser's storage stays
  fire("pagehide", { persisted: false });
  if (o && o.tab) delete session.fooodie_tab;
  jobs = []; on = {}; ready = new Set(); top.replaceChildren(); body = document.body = new Box(true); body.style = {}; dash = new Box(true);
  window.__fooodieCook = undefined; window.__fooodieTimerPages = undefined; said.push("reload");
  if (o && o.after) now += o.after;
  const c = make("after the reload", o && o.card); dash.append(c); await settle(); return c;
};
const start = async () => {
  const c = make("first"); dash.append(c); await settle(); await c._cooking_mode({ id: 7 }, "2026-12-25", null); await settle(); return c;
};
const out = {};
"""


def go(script):
    return run(PAGE + script + "\nconsole.log(JSON.stringify(out));")


@unittest.skipUnless(NODE, "node not installed")
class LostConnection(unittest.TestCase):
    def test_a_short_cut(self):
        """Home Assistant puts a new card in place of the old one: cooking mode stays, to be used without a connection."""
        r = go(r"""
const c = await start(); await tap(c, "Next"); out.start = see(c);
offline = true; await pass(10e3); offline = false;
c.remove(); const next = make("second"); dash.append(next);                   // the dashboard is built anew after the reconnect
await pass(10e3); out.after = see(c); out.second = see(next);
out.held = [c.isConnected, c.parentNode === body, c.classList.contains("cook-held")];
out.said = [...said]; out.awake = [...awake];
offline = true; await tap(c, "Next"); await pass(60e3); out.offline = see(c); offline = false;
for (const f of ready) f(); await settle();
out.again = said.at(-1); out.step = posts.at(-1); loads.length = 0;
await tap(c, "✕"); await pass(5e3);
out.end = [see(c), c.isConnected, body.kids.length, said.at(-1), awake.at(-1), loads];
""")
        self.assertEqual(r["start"], ["Step 2 of 3", "⏱ 1 · 10:00"])
        self.assertEqual((r["after"], r["second"]), (["Step 2 of 3", "⏱ 1 · 9:40"], None))
        self.assertEqual(r["held"], [True, True, True])
        self.assertEqual((r["said"], r["awake"]), ([[False, None], [True, 7]], ["on"]))          # never “ended”
        self.assertEqual(r["offline"], ["Step 3 of 3", "⏱ 1 · 8:40"])
        self.assertEqual((r["again"], r["step"]), ([True, 7], ["open", 2, "there"]))             # said once more, with the step
        self.assertEqual(r["end"], [None, False, 0, [False, 7], "off", ["second"]])

    def test_a_long_cut(self):
        """The dashboard is gone for half an hour (an error instead of it) and comes back: the card returns to its place."""
        r = go(r"""
const c = await start(); await tap(c, "Next");
offline = true; dash.show(false); await pass(30 * 60e3);
out.during = [see(c), c.isConnected, dash.kids.length]; out.said = [...said]; out.awake = [...awake];
offline = false; list = []; dash.show(true); await pass(6e3); out.back = see(c);
await tap(c, "✕"); await pass(5e3);
out.end = [see(c), dash.kids[0] === c, dash.kids.length, body.kids.length, c.classList.contains("cook-held"), said.at(-1)];
""")
        self.assertEqual(r["during"], [["Step 2 of 3", "⏰ 1 · 0:00"], True, 1])                  # the timer rang meanwhile
        self.assertEqual((r["said"], r["awake"]), ([[False, None], [True, 7]], ["on"]))
        self.assertEqual(r["back"], ["Step 2 of 3", None])                                      # answered elsewhere
        self.assertEqual(r["end"], [None, True, 1, 0, False, [False, 7]])

    def test_put_right_back_by_home_assistant(self):
        r = go(r"""
const c = await start(); const part = { scrollTop: 0 }; c._cookTops = new Map([[part, 120]]);
c.remove(); await pass(1); out.held = c.parentNode === body;
dash.append(c); await pass(5e3);
out.there = [see(c)[0], c.parentNode === dash, c.classList.contains("cook-held"), part.scrollTop];
fire("location-changed"); await pass(5e3); out.after = [see(c)[0], said.at(-1)];
""")
        self.assertEqual(r, {"held": True, "there": ["Step 1 of 3", True, False, 120], "after": ["Step 1 of 3", [True, 7]]})

    def test_another_page_ends_it(self):
        r = go(r"""
const c = await start(); location.pathname = "/home/start"; c.remove(); await pass(1); out.soon = see(c)[0]; await pass(4e3);
out.left = [see(c), said.at(-1), awake.at(-1), Object.keys(store).filter((k) => k.includes("cooking:")).length];
location.pathname = "/home/kitchen"; const d = make("later"); dash.append(d); await settle(); await d._cooking_mode({ id: 7 }, "", null); await settle();
d.remove(); await pass(10); fire("popstate"); await pass(10); out.same = see(d)[0];
location.pathname = "/home/start"; fire("location-changed"); await pass(10);
out.held = [see(d), said.at(-1), body.kids.length];
""")
        self.assertEqual(r, {"soon": "Step 1 of 3", "left": [None, [False, 7], "off", 0], "same": "Step 1 of 3", "held": [None, [False, 7], 0]})

    def test_ended_without_a_connection(self):
        """Said again once it is back (a script passes it on to Home Assistant), and Fooodie hears of it."""
        r = go(r"""
const c = await start(); offline = true; await tap(c, "✕"); out.end = [see(c), said.at(-1), posts.at(-1)];
said.length = 0; offline = false; for (const f of ready) f(); out.again = [...said];
await pass(31e3); out.server = posts.at(-1); const n = posts.length; await pass(120e3); out.once = posts.length === n;
""")
        self.assertEqual(r, {"end": [None, [False, 7], ["close", 0, "lost"]], "again": [[False, 7]], "server": ["close", 0, "there"], "once": True})


@unittest.skipUnless(NODE, "node not installed")
class Reload(unittest.TestCase):
    def test_in_the_middle_of_a_recipe(self):
        r = go(r"""
const c = await start(); await tap(c, "Next"); await tap(c, "All ingredients"); await pass(20e3);
const d = await reload({ after: 5e3 }); out.see = see(d); out.all = d.tree.all().some((x) => x.textContent === "Ingredients for this step");
out.said = [...said]; out.awake = [...awake]; await tap(d, "✕"); await pass(5e3); out.end = said.at(-1);
const e = await reload(); out.none = [see(e), said.at(-1)];
""")
        self.assertEqual((r["see"], r["all"]), (["Step 2 of 3", "⏱ 1 · 9:35"], True))
        self.assertEqual((r["said"], r["awake"]), ([[False, None], [True, 7], "reload", [True, 7]], ["on", "on"]))
        self.assertEqual((r["end"], r["none"]), ([False, 7], [None, [False, None]]))            # ended: not opened again, and said so

    def test_while_fooodie_cannot_be_reached(self):
        r = go(r"""
const c = await start(); await tap(c, "Next"); offline = true;
let d = await reload({ after: 5e3 }); await pass(1e3); out.down = see(d);
offline = false; d = await reload({ card: { _api: (p) => (p.startsWith("recipe/") ? new Promise(() => {}) : api(p)) } });
out.waits = see(d); await pass(4e3); out.silent = see(d)[0];
""")
        self.assertEqual(r, {"down": ["Step 2 of 3", "⏱ 1 · 9:54"], "waits": None, "silent": "Step 2 of 3"})

    def test_only_where_it_was(self):
        r = go(r"""
await start(); let d = await reload({ card: { who: "Anna" } }); out.other_person = see(d);
location.pathname = "/home/start"; d = await reload(); out.other_page = see(d);
location.pathname = "/home/kitchen"; d = await reload({ card: { _c: { size: "week" } } }); out.other_card = see(d);
d = await reload(); out.here = see(d)[0];
const second = make("another"); dash.append(second); await settle(); out.one = see(second);
// another tab: not while this one is there, but when it was closed
const mine = Object.keys(store).find((k) => k.includes("cooking:")), open = store[mine];
d = await reload({ tab: true }); out.closed = see(d)[0];
out.keys = Object.keys(store).filter((k) => k.includes("cooking:")).length;
await tap(d, "✕"); store[mine] = JSON.stringify({ ...JSON.parse(open), left: false, at: now }); d = await reload(); out.other_tab = see(d);
""")
        self.assertEqual(r, {"other_person": None, "other_page": None, "other_card": None, "here": "Step 1 of 3", "one": None,
                             "closed": "Step 1 of 3", "keys": 1, "other_tab": None})

    def test_not_after_90_minutes_nor_without_access(self):
        r = go(r"""
await start(); let d = await reload({ after: 91 * 60e3 }); out.late = [see(d), Object.keys(store).filter((k) => k.includes("cooking:")).length];
await d._cooking_mode({ id: 7 }, "", null); await settle(); refuse = 403;
d = await reload(); out.refused = [see(d), said.at(-1), window.__fooodieCook.card, Object.keys(store).filter((k) => k.includes("cooking:")).length];
refuse = 0; now += 1000; await d._cooking_mode({ id: 7 }, "", null); await settle(); recipe.steps = ["Nur noch einer."];
await tap(d, "Next"); await tap(d, "Next");
d = await reload(); out.shorter = see(d)[0];
""")
        self.assertEqual(r, {"late": [None, 0], "refused": [None, [False, 7], None, 0], "shorter": "Done!"})

    def test_the_card_replaced_while_it_loads(self):
        r = go(r"""
const c = await start(); await tap(c, "Next");
const d = await reload({ card: { _api: () => new Promise(() => {}) } }); d.remove(); await pass(5e3);
const e = make("next"); dash.append(e); await settle(); out.see = [see(d), see(e)[0]]; out.said = [...said];
""")
        self.assertEqual(r["see"], [None, "Step 2 of 3"])
        self.assertEqual(r["said"], [[False, None], [True, 7], "reload", [True, 7]])

    def test_the_card_taken_out_while_it_loads(self):
        r = go(r"""
const c = make("c", { _api: (p, b) => (p.startsWith("recipe/") ? new Promise((ok) => setTimeout(ok, 1500, recipe)) : api(p, b)) });
dash.append(c); await settle(); c._cooking_mode({ id: 7 }, "", null); c.remove(); await pass(10e3); out.see = [see(c)[0], c.parentNode === body];
""")
        self.assertEqual(r["see"], ["Step 1 of 3", True])


@unittest.skipUnless(NODE, "node not installed")
class Details(unittest.TestCase):
    """What an independent review found or missed a test for."""

    def test_two_cards_never_cook_at_once(self):
        r = go(r"""
const slow = (ms) => ({ _api: (p, b) => (p.startsWith("recipe/") ? new Promise((ok) => setTimeout(ok, ms, recipe)) : api(p, b)) });
await start();
const a = await reload({ card: slow(1500) }); a.remove(); const b = make("b", slow(1000)); dash.append(b); await pass(5e3);
out.reload = [see(a), see(b)[0], body.kids.length]; await tap(b, "✕"); await pass(5e3);
out.closed = [see(a), see(b), said.at(-1)[0], Object.keys(store).filter((k) => k.includes("cooking:")).length];
const c = make("c", slow(1500)); dash.append(c); await settle(); c._cooking_mode({ id: 7 }, "", null); c.remove();   // a start replaced
const d = make("d", slow(1000)); dash.append(d); await settle(); d._cooking_mode({ id: 7 }, "", null); await pass(5e3);
out.start = [see(c), see(d)[0], body.kids.length];
const e = make("e"); dash.append(e); await settle(); await e._cooking_mode({ id: 7 }, "", null); await settle(); out.next = [see(d), see(e)[0]];
""")
        self.assertEqual(r, {"reload": [None, "Step 1 of 3", 0], "closed": [None, None, False, 0], "start": [None, "Step 1 of 3", 0],
                             "next": [None, "Step 1 of 3"]})

    def test_the_end_is_passed_on_however_long_it_takes(self):
        r = go(r"""
let c = await start(); offline = true; await tap(c, "✕"); await pass(20 * 60e3); offline = false; posts.length = 0;
for (const f of ready) f(); await settle(); out.long = [...posts]; posts.length = 0; await pass(5 * 60e3); out.once = posts.length;
c = await start(); offline = true; await tap(c, "✕"); posts.length = 0; const d = await reload(); await pass(1e3); offline = false; await pass(60e3);
out.reload = posts.filter((x) => x[2] === "there"); out.kept = Object.keys(store).filter((k) => k.includes("cookend")).length;
c = d; await c._cooking_mode({ id: 7 }, "", null); await settle(); offline = true; await tap(c, "✕"); offline = false; posts.length = 0;
await c._cooking_mode({ id: 7 }, "", null); await settle(); await pass(2 * 60e3); out.again = posts;      // cooked again: no end
""")
        self.assertEqual((r["once"], r["reload"], r["kept"], r["again"]), (0, [["close", 0, "there"]], 0, [["open", 0, "there"]]))
        self.assertEqual(r["long"], [["close", 0, "there"]])

    def test_which_ends_are_said_again(self):
        """Two recipes closed in one outage, too many requests at once, and not for ever."""
        r = go(r"""
const c = await start(); const got = [], agos = []; let answer = null; const real = c._api;
c._api = async (p, b) => {
  if (!b || b.action !== "close") return real(p, b);
  got.push(b.recipe_id); agos.push(b.ago); if (answer) throw Object.assign(new Error("no"), answer); return {};
};
const again = async (id) => { recipe.id = id; await c._cooking_mode({ id }, "", null); await settle(); };
const left = () => Object.keys(store).filter((k) => k.includes("cookend")).length;
answer = {}; await tap(c, "✕"); await again(8); now += 60e3; await tap(c, "✕"); got.length = agos.length = 0; answer = null; now += 5e3;
for (const f of ready) f(); await settle(); out.two = [[...got], left(), agos];
await again(7); answer = { status: 429, own: true }; await tap(c, "✕"); out.busy = left(); answer = null; await pass(31e3); out.later = left();
await again(7); answer = { status: 400, own: true }; await tap(c, "✕"); out.refused = left();
await again(7); answer = {}; got.length = 0; await tap(c, "✕"); await pass(3600e3); out.hour = got.length < 15;
await pass(6 * 3600e3); got.length = 0; await pass(3600e3); agos.length = 2; out.over = [got.length, left(), Object.values(window.__fooodieCook.sent)[0].end];
""")
        self.assertEqual(r, {"two": [[7, 8], 0, [65, 5]], "busy": 1, "later": 0, "refused": 0, "hour": True, "over": [0, 0, None]})

    def test_the_end_after_a_reload_names_the_same_cooking_mode(self):
        r = go(r"""
const names = [], _api = (p, b) => { if (b && b.session) names.push([b.action, b.session]); return api(p, b); };
const c = make("first", { _api }); dash.append(c); await settle();
await c._cooking_mode({ id: 7 }, "2026-12-25", null); await settle();
const d = await reload({ card: { _api } });
await tap(d, "✕"); await settle();
out.said = names.map((x) => x[0]); out.names = new Set(names.map((x) => x[1])).size;
""")
        self.assertEqual((r["said"][0], r["said"][-1], r["names"]), ("open", "close", 1))

    def test_brought_back_after_its_end_it_is_another_cooking_mode(self):
        """Fooodie takes nothing more from the one that is over."""
        r = go(r"""
const names = [], _api = (p, b) => { if (b && b.session) names.push([b.action, b.session]); return api(p, b); };
const c = make("first", { _api }); dash.append(c); await settle();
await c._cooking_mode({ id: 7 }, "2026-12-25", null); await settle();
const place = globalThis.location; globalThis.location = { pathname: "/home/hall" };
fire("pagehide", { persisted: true }); await settle(); globalThis.location = place;
fire("pageshow", { persisted: true }); await settle();
await tap(c, "✕"); await settle();
const n = names.map((x) => x[1]); out.said = names.map((x) => x[0]);
out.same = [n[0] === n[1], n[1] === n[2], n[2] === n[3]];
""")
        self.assertEqual(r, {"said": ["open", "close", "open", "close"], "same": [True, False, True]})

    def test_an_end_said_late_closes_nothing_opened_again(self):
        r = go(r"""
const c = await start(), real = c._api, got = []; let answer = null, wait = 0;
c._api = async (p, b) => {
  if (!b || !p.startsWith("assist")) return real(p, b);
  got.push(b.action + " " + b.recipe_id);
  if (b.action === "close" && wait) await new Promise((ok) => setTimeout(ok, wait));
  if (b.action === "close" && answer) throw answer;
  return {};
};
const again = async (id) => { recipe.id = id; await c._cooking_mode({ id }, "", null); await settle(); };
const left = () => { const k = Object.keys(store).find((x) => x.includes("cookend")); return k ? JSON.parse(store[k]).all.map((x) => x.recipe_id) : []; };
answer = new Error("lost"); await tap(c, "✕"); await again(8); await tap(c, "✕"); out.both = left();
answer = null; wait = 1000; got.length = 0; for (const f of ready) f(); await settle(); await again(8); await pass(120e3);
out.sent = [...got]; out.none = left();
wait = 0; answer = new Error("lost"); await tap(c, "✕"); out.eight = left(); answer = null; await again(8);
out.opened = left();         // a second tab finds nothing
answer = new Error("lost"); await tap(c, "✕"); wait = 1000; answer = null; for (const f of ready) f(); await settle();
c._cookEnds((all) => [...all, { recipe_id: 9, step: 0, at: now }]); await pass(1100); out.other_tab = left();          // ended there meanwhile: stays
await pass(120e3); out.end = left();
""")
        self.assertEqual(r["both"], [7, 8])
        self.assertEqual((r["sent"], r["none"]), (["close 7", "open 8"], []))
        self.assertEqual((r["eight"], r["opened"], r["other_tab"], r["end"]), ([8], [], [9], []))

    def test_the_end_is_said_with_a_full_or_no_storage(self):
        r = go(r"""
const c = await start(), set = localStorage.setItem; localStorage.setItem = () => { throw new Error("full"); };
posts.length = 0; await tap(c, "✕"); out.full = [...posts]; posts.length = 0; await pass(120e3); out.once = [...posts];
await c._cooking_mode({ id: 7 }, "", null); await settle(); offline = true; await tap(c, "✕"); offline = false; posts.length = 0;
await pass(120e3); out.later = [...posts];
localStorage.setItem = set; await c._cooking_mode({ id: 7 }, "", null); await settle(); posts.length = 0; await tap(c, "✕"); await pass(120e3);
out.again = [...posts];
""")
        self.assertEqual(r, {"full": [["close", 0, "there"]], "once": [], "later": [["close", 0, "there"]], "again": [["close", 0, "there"]]})

    def test_whose_answer_an_error_is(self):
        r = go(r"""
const c = make("c"), errors = [{ status_code: 404, body: { error: "gone", code: "x" } }, { status_code: 404, body: "404: Not Found" }]; out.own = [];
c._c = { integration: true }; Object.assign(c, { _h: { callApi: async () => { throw errors.shift(); } } }); delete c._api;
for (let n = 0; n < 2; n++) await c._api("recipe/7").catch((e) => out.own.push([e.status, e.own]));
""")
        self.assertEqual(r, {"own": [[404, True], [404, False]]})

    def test_whose_answer_through_ingress_or_the_rest_command(self):
        """A 404 of the proxy or of Home Assistant is no answer about the recipe on these ways either (CodeRabbit)."""
        r = go(r"""
const c = make("c"); out.own = []; delete c._api;
Object.assign(c, { _personKey: () => "", _keyHeader: () => false, _withKey: (x) => x, _ingressBase: async () => null });
const ask = () => c._api("recipe/7").catch((e) => out.own.push([e.status, e.own]));
for (const [ok, content] of [[false, { error: "gone" }], [false, null]]) {
  globalThis.fetch = async () => ({ ok, status: 404, json: async () => { if (!content) throw new Error("no JSON"); return content; } });
  c._c = { direct: "." }; await ask();
}
c._c = {};
for (const response of [{ status: 404, content: '{"error": "gone"}' }, { status: 404, content: "404: Not Found" },
                        { status: 200, content: { failed: 404, error: "gone" } }]) {
  c._h = { callWS: async () => ({ response }) }; await ask();
}
""")
        self.assertEqual(r, {"own": [[404, True], [404, False], [404, True], [404, False], [404, True]]})

    def test_the_last_tap_counts_however_slow_a_recipe_loads(self):
        """Started from the plan, the recipe still loading: what is started after it, on another card, stays (CodeRabbit)."""
        r = go(r"""
let come; const slow = new Promise((ok) => { come = ok; }), page = () => window.__fooodieCook;
const plan = (o = {}) => { const c = make("plan", { _run: (f) => f(), _api: (p) => (p === "recipe/8" ? slow : api(p)), ...o }); dash.append(c); return c; };
const a = plan(), b = make("b"); dash.append(b); await settle();
const first = a._cookFromPlan(8, ""); await settle(); out.meanwhile = [b._busy(), a._busy()];
await b._cooking_mode({ id: 7 }, "", null); await settle(); come({ ...recipe, id: 8 }); await first; await settle();
out.b = [see(a), see(b)[0], said.at(-1)]; await tap(b, "✕");
await a._cookFromPlan(8, ""); await settle(); out.a = [see(a)[0], said.at(-1), page().loading.size]; await tap(a, "✕");
// nothing comes of it: no mark stays
out.told = [];
const none = plan({ _message: (x) => out.told.push(x), _rcache: { 9: { id: 9, steps: [], allergy: {} } }, _run: async () => undefined });
await none._cookFromPlan(9, ""); await none._cookFromPlan(5, ""); out.none = page().loading.size;
const off = plan({ _api: () => slow }), taken = off._cookFromPlan(8, ""); off._cookEnd(); await taken; out.taken = [see(off), page().loading.size];
// nor does it stop one still loading, here or on another card
for (const [n, id] of [[0, 9], [1, 5]]) {
  let on; const wait = new Promise((ok) => { on = ok; }), x = plan({ _message() {}, _rcache: { 9: { id: 9, steps: [], allergy: {} } },
    _api: (p) => (p === "recipe/8" ? wait : api(p)) });
  const tapped = x._cookFromPlan(8, ""); await (n ? none : x)._cookFromPlan(id, ""); on({ ...recipe, id: 8 }); await tapped; await settle();
  out["other" + n] = see(x)[0]; await tap(x, "✕");
}
""")
        self.assertEqual(r, {"meanwhile": [True, True], "b": [None, "Step 1 of 3", [True, 7]], "a": ["Step 1 of 3", [True, 8], 0],
                             "told": ["This recipe has no steps."], "none": 0, "taken": [None, 0], "other0": "Step 1 of 3", "other1": "Step 1 of 3"})

    def test_one_loaded_anew_does_not_take_the_place_of_a_start(self):
        """Whatever is there first: the tap wins when a cooking mode comes of it, else the one before goes on."""
        r = go(r"""
for (const [name, steps, how] of [["plan", recipe.steps, 0], ["none", [], 0], ["recipe", recipe.steps, 1]]) {
  let come; const slow = new Promise((ok) => { come = ok; });
  body.kids = []; let c = await start(); c._cookEnd(); await c._cooking_mode({ id: 7 }, "", null); await settle();
  const a = await reload({ card: { _c: { size: "week" }, _run: (f) => f(), _api: (p) => (p === "recipe/8" ? slow : api(p)) } });
  const tapped = how ? a._cooking_mode({ id: 8 }, "", null) : a._cookFromPlan(8, ""), b = make("b"); dash.append(b); await settle();
  const first = see(b); come({ ...recipe, id: 8, steps }); await tapped; await settle();
  out[name] = [first && first[0], see(a) && see(a)[0], see(b) && see(b)[0], said.at(-1)];
  for (const x of [a, b]) x._cookEnd();
}
""")
        one = "Step 1 of 3"
        self.assertEqual(r, {"plan": [one, one, None, [True, 8]], "none": [one, None, one, [True, 7]], "recipe": [None, one, None, [True, 8]]})

    def test_what_opens_again_too_late_leaves_the_new_one_alone(self):
        """Another recipe was opened on the same card while the old one still waited: refused or not, the new one stays."""
        r = go(r"""
for (const status of [0, 403]) {
  const c = await start(); let answer;
  const slow = new Promise((ok, no) => { answer = () => (status ? no(Object.assign(new Error("no"), { status })) : ok(recipe)); });
  const d = await reload({ card: { _api: (p) => (p === "recipe/7" ? slow : p === "recipe/8" ? Promise.resolve({ ...recipe, id: 8 }) : api(p)) } });
  await d._cooking_mode({ id: 8 }, "", null); answer(); await settle();
  const e = make("e"); d.remove(); dash.append(e); await pass(5e3);
  out[status] = [see(d) && see(d)[0], d.isConnected, see(e), e._busy(), said.at(-1), Object.keys(store).filter((k) => k.includes("cooking:")).length];
  await tap(d, "✕"); c._cookEnd(); await pass(5e3);
}
""")
        self.assertEqual(r, {n: ["Step 1 of 3", True, None, True, [True, 8], 1] for n in ("0", "403")})

    def test_no_window_opens_under_the_cooking_mode_of_another_card(self):
        r = go(r"""
const c = await start(); c.remove(); const d = make("d"); dash.append(d); await pass(5e3);
const polls = [];
d._plan = { voters: [d._who] }; d._c = { size: "week" }; delete d._tapLater;
Object.assign(d, { _votesShow: () => polls.push(1) });
location.href = "http://ha/?fooodie=vote"; globalThis.history = { replaceState() {} };
const slow = make("slow", { _api: () => new Promise(() => {}) }); dash.append(slow); await settle();
await d._tapCheck(); out.meanwhile = [d._busy(), d._levelOpen(), polls.length];
await tap(c, "✕"); await pass(5e3); out.after = [d._busy(), polls.length];
slow._cooking_mode({ id: 7 }, "", null); out.loading = [d._busy(), slow._cookElsewhere()]; slow.remove(); out.gone = d._busy();
""")
        self.assertEqual(r, {"meanwhile": [True, False, 0], "after": [False, 1], "loading": [True, False], "gone": False})

    def test_damaged_storage_is_as_none(self):
        """Neither opening nor ✕ stops half-way over it."""
        r = go(r"""
const c = make("c"); dash.append(c); await settle();
for (const all of ['{"x":1}', '5', '[null,3,{"at":1}]', 'null']) {
  store[c._snapSource() + "cookend"] = `{"at":1,"all":${all}}`;
  await c._cooking_mode({ id: 7 }, "", null); await settle(); const open = see(c)[0]; posts.length = 0; await tap(c, "✕"); await pass(1e3);
  (out.ends = out.ends || []).push([open, see(c), posts.length]);
}
await c._cooking_mode({ id: 7 }, "", null); await settle(); const mine = Object.keys(store).find((x) => x.includes("cooking:"));
const bad = JSON.stringify({ ...JSON.parse(store[mine]), timers: null }); fire("pagehide", { persisted: false }); on = {}; store[mine] = bad;
const d = await reload(); out.timers = [see(d), said.at(-1), mine in store];
""")
        self.assertEqual(r, {"ends": [["Step 1 of 3", None, 1]] * 4, "timers": [None, [False, None], False]})

    def test_nothing_is_kept_after_a_refusal_with_the_clock_set_back(self):
        r = go(r"""
const kept = () => Object.keys(store).filter((k) => k.includes("cooking:")).length;
const c = await start(); out.open = kept(); now -= 3600e3; for (const j of jobs) j.at -= 3600e3;
c._snapshot(c._snapSource(), null); fooodieRefusedNow(c._snapSource()); await tap(c, "Next"); await pass(60e3); out.after = [kept(), see(c)[0]];
""")
        self.assertEqual(r, {"open": 1, "after": [0, "Step 2 of 3"]})

    def test_the_card_out_for_a_while_as_it_opens_again(self):
        """However long it was out, it goes on; opened another window instead: that was someone's wish."""
        r = go(r"""
for (const ms of [2500, 3500, 10000]) {
  const c = await start(), d = await reload({ card: { _api: (p) => (p.startsWith("recipe/") ? new Promise(() => {}) : api(p)) } });
  await pass(100); d.remove(); await pass(ms); dash.append(d); await pass(9e3); out[ms] = [see(d) && see(d)[0], said.at(-1)];
  d._cookEnd(); c._cookEnd(); await pass(5e3);
}
await start(); const d = await reload({ card: { _api: (p) => (p.startsWith("recipe/") ? new Promise(() => {}) : api(p)) } });
d._cookEnd(); await pass(9e3); out.ended = [see(d), said.at(-1)];
""")
        self.assertEqual(r, {**{n: ["Step 1 of 3", [True, 7]] for n in ("2500", "3500", "10000")}, "ended": [None, [False, 7]]})

    def test_ended_by_someone_after_the_card_was_out_it_stays_closed(self):
        """Out for 3.5 s, put back, then another window was closed there – or it was ended before the card went (CodeRabbit)."""
        r = go(r"""
const slow = { card: { _api: (p) => (p.startsWith("recipe/") ? new Promise(() => {}) : api(p)) } };
const kept = () => Object.keys(store).filter((k) => k.includes("cooking:")).length;
for (const how of ["after", "before", "twice"]) {
  await start(); const d = await reload(slow); await pass(100); if (how === "before") d._cookEnd();
  d.remove(); await pass(3500); if (how === "twice") d._cookEnd();
  dash.append(d); await pass(100); if (how === "after") d._cookEnd(); await pass(9e3); out[how] = [see(d), said.at(-1), kept()];
}
""")
        self.assertEqual(r, {n: [None, [False, 7], 0] for n in ("after", "before", "twice")})

    def test_ended_while_it_opens_again_it_is_forgotten_at_once(self):
        """Ended before the recipe has answered, then the page is loaded anew or the card replaced: it stays closed."""
        r = go(r"""
const slow = { card: { _api: (p) => (p.startsWith("recipe/") ? new Promise(() => {}) : api(p)) } };
for (const how of ["reload", "replaced", "window"]) {
  await start(); let d = await reload(slow); await pass(100);
  if (how === "window") { delete d._to; d._roundActive = false; d._to(); } else d._cookEnd();
  if (how === "replaced") { d.remove(); d = make("e"); dash.append(d); } else d = await reload();
  await pass(9e3); out[how] = [see(d), said.at(-1)[0]];
}
""")
        self.assertEqual(r, {n: [None, False] for n in ("reload", "replaced", "window")})

    def test_ended_while_it_opens_again_fooodie_hears_of_it(self):
        """The voice assistant must not go on with the closed recipe (CodeRabbit); offline: heard later, no access: not asked."""
        r = go(r"""
const slow = { card: { _api: (p, b) => (p.startsWith("recipe/") ? new Promise(() => {}) : api(p, b)) } };
const begin = async () => { const c = await start(); await tap(c, "Next"); };
await begin(); let d = await reload(slow); posts.length = 0; d._cookEnd(); await settle(); d._cookEnd();
await pass(9e3); out.end = posts.splice(0);
await begin(); d = await reload(slow); offline = true; posts.length = 0; d._cookEnd(); await settle(); out.offline = posts.splice(0);
offline = false; d = await reload(); await pass(1e3); out.later = posts.splice(0);
await begin(); d = await reload(slow); posts.length = 0; d.remove(); await pass(3500); out.gone = posts.splice(0); dash.append(d); await pass(9e3);
d._cookEnd(); await pass(1e3); await begin(); refuse = 403; posts.length = 0; d = await reload(); await pass(9e3); out.refused = [see(d), posts.length];
""")
        self.assertEqual(r, {"end": [["close", 1, "there"]], "offline": [["close", 1, "lost"]], "later": [["close", 1, "there"]], "gone": [],
                             "refused": [None, 0]})

    def test_fooodie_hears_of_every_end(self):
        """Another page opened from the sidebar, the page gone for 90 minutes – and an end answered late does not end the next start."""
        r = go(r"""
await start(); posts.length = 0;
globalThis.parent = { document: {}, location: { pathname: "/home" }, dispatchEvent() {} }; fire("pagehide", { persisted: false });
out.left = [posts.splice(0), Object.keys(store).filter((k) => k.includes("cooking:")).length]; globalThis.parent = globalThis;
await settle(); await start(); posts.length = 0; const d = await reload({ after: 91 * 60e3 }); out.late = [see(d), posts.splice(0)];
await start(); posts.length = 0; fire("pagehide", { persisted: false }); on = {}; globalThis.location = { pathname: "/home/hall" };
await reload();                                                       // the tablet comes up on another page
now += 91 * 60e3; globalThis.location = { pathname: "/home/kitchen" }; const k = make("k"); dash.append(k); await settle();
out.back = [see(k), posts.splice(0)]; await pass(1e3);
let answer; const slow = make("slow", { _api: (p, b) => (b && b.action === "close" ? new Promise((ok) => { answer = ok; }) : api(p, b)) });
dash.append(slow); await settle(); await slow._cooking_mode({ id: 7 }, "", null); await settle(); await tap(slow, "✕"); await pass(100);
await slow._cooking_mode({ id: 7 }, "", null); await settle(); posts.length = 0; answer({}); await settle(); out.again = posts.splice(0);
""")
        self.assertEqual(r, {"left": [[["close", 0, "there"]], 0], "late": [None, [["close", 0, "there"]]],
                             "back": [None, [["close", 0, "there"]]], "again": [["open", 0, "there"]]})

    def test_each_fooodie_hears_its_own_ends(self):
        """Two cards ask two Fooodies: each hears of its end after a reload, also while the other one's cooking mode opens again."""
        r = go(r"""
const got = [];
const two = { _c: { size: "calendar", get: "other" }, _api: async (p, b) => { if (b && b.action) got.push(b.action);
  if (offline) throw new Error("no"); return api(p, b); } };
const c = await start(), d = make("d", two); dash.append(d); await settle(); await d._cooking_mode(recipe, "", null); await settle();
out.sources = c._snapSource() !== d._snapSource(); offline = true; await tap(d, "✕");
await c._cooking_mode(recipe, "", null); await settle(); await tap(c, "✕"); await pass(1e3);
await reload(); dash.append(make("e", two)); await settle(); posts.length = got.length = 0;
offline = false; [...ready].forEach((f) => f()); await settle(); out.both = [posts.map((x) => x[0]), got.splice(0)];
await d._cooking_mode(recipe, "", null); await settle(); offline = true; await tap(d, "✕"); offline = false;
await (await start())._cooking_mode(recipe, "", null); await settle(); const f = await reload(); got.length = 0; dash.append(make("g", two)); await settle();
out.meanwhile = [see(f)[0], got];
""")
        self.assertEqual(r, {"sources": True, "both": [["close", "close"], ["close"]], "meanwhile": ["Step 1 of 3", ["close"]]})

    def test_an_old_session_does_not_replace_a_newer_end(self):
        r = go(r"""
await start(); fire("pagehide", { persisted: false }); on = {}; const k = Object.keys(store).find((x) => x.includes("cooking:")), old = store[k];
now += 7 * 3600e3; const c = make("c"); offline = true;
store[c._snapSource() + "cookend"] = JSON.stringify({ at: now, all: [{ recipe_id: 7, step: 2, at: now }] });
store[k] = old; window.__fooodieCook = undefined; body.kids = []; dash = new Box(true); dash.append(c); await settle();
out.ends = JSON.parse(store[c._snapSource() + "cookend"]).all.map((x) => [x.recipe_id, x.step]); out.gone = !(k in store);
""")
        self.assertEqual(r, {"ends": [[7, 2]], "gone": True})

    def test_another_tab_and_a_clock_set_back(self):
        """Another tab still shows the recipe, untouched for long: not over. The app was killed, then the clock set back: it goes on."""
        r = go(r"""
await start(); const k = Object.keys(store).find((x) => x.includes("cooking:")), x = JSON.parse(store[k]);
fire("pagehide", { persisted: false }); on = {}; delete store[k];
const put = (tab, o) => { store[k.replace(/cooking:.*/, "cooking:" + tab)] = JSON.stringify({ ...x, tab, left: false, ...o }); };
now += 5 * 3600e3; put("killed", { at: now - 4 * 3600e3, touched: now - 4 * 3600e3 }); put("open", { at: now - 20e3, touched: now - 95 * 60e3 });
posts.length = 0; out.open = [see(await reload({ tab: true })), posts.splice(0)];
put("dead", { at: now, touched: now, began: now }); now -= 3600e3; out.back = see(await reload({ tab: true }))[0];
""")
        self.assertEqual(r, {"open": [None, []], "back": "Step 1 of 3"})

    def test_a_window_opened_while_it_opens_again_is_underneath(self):
        r = go(r"""
let come; const wait = new Promise((ok) => { come = () => ok(recipe); });
await start(); const d = await reload({ card: { _api: (p) => (p.startsWith("recipe/") ? wait : api(p)) } });
const box = el("div", "dialog"); box.style = {}; Object.defineProperty(box, "isConnected", { value: true });
const field = el("textarea"); field.style = {}; Object.defineProperty(field, "isConnected", { value: true }); box.append(field);
let focused = 0; field.focus = () => { focused++; }; root.activeElement = field;
d.tree.querySelector(".level").append(box); come(); await settle(); await pass(100); out.open = [see(d)[0], box.style.display];
await tap(d, "✕"); await pass(100); out.closed = [see(d), box.style.display || "", focused];
""")
        self.assertEqual(r, {"open": ["Step 1 of 3", "none"], "closed": [None, "", 1]})

    def test_another_recipe_wanted_forgets_the_one_that_opens_again(self):
        """Started from an open window (nothing is closed for it), then given up: a reload opens neither."""
        r = go(r"""
const never = () => new Promise(() => {});
await start(); let d = await reload({ card: { _api: (p) => (p.startsWith("recipe/") ? never() : api(p)) } });
d.tree.querySelector(".level").append(el("div", "dialog")); d._cooking_mode({ id: 8 }, "", null); await pass(100); d._cookEnd();
d = await reload(); await pass(9e3); out.r = [see(d), said.at(-1)];
""")
        self.assertEqual(r, {"r": [None, [False, None]]})

    def test_a_window_slow_to_come_ends_the_cooking_mode_it_replaces(self):
        r = go(r"""
const c = await start(); document.body.contains = () => true;
Object.assign(c, { _scrollLock() {}, _dialogRole() {} }); c._window("Soup"); await pass(1e3);
out.r = [see(c), said.at(-1), c._cookCleanup || null, Object.keys(store).filter((k) => k.includes("cooking:")).length, awake.at(-1)];
""")
        self.assertEqual(r, {"r": [None, [False, 7], None, 0, "off"]})

    def test_a_late_second_end_leaves_the_next_cooking_mode_alone(self):
        r = go(r"""
const freed = [], c = await start(); c._sheetInert = (_k, on) => { freed.push(on); };
const first = c._cookCleanup; first(); out.first = freed.length;
await c._cooking_mode({ id: 7 }, "2026-12-25", null); await settle(); first();
out.late = freed.length; out.open = !!c._cookCleanup;
out.awake = awake.at(-1); out.scroll = document.body.style.overflow;
""")
        self.assertEqual(r, {"first": 1, "late": 1, "open": True, "awake": "on", "scroll": "hidden"})

    def test_an_error_as_the_card_goes_does_not_keep_the_mark(self):
        r = go(r"""
const c = make("c", { _awakeOff() { throw new Error("no"); } }); dash.append(c); await settle(); c.remove();
try { await pass(4e3); } catch (e) { out.error = e.message; } out.mark = c._cookOut;
""")
        self.assertEqual(r, {"error": "no", "mark": False})

    def test_a_refusal_that_comes_after_the_card_has_gone_counts(self):
        """The 403 arrives when nobody waits for it any more: out of reach later, the recipe is not opened from storage (CodeRabbit)."""
        r = go(r"""
let deny; const wait = new Promise((_, f) => { deny = f; });
await start(); const d = await reload({ card: { _api: (p) => (p.startsWith("recipe/") ? wait : api(p)) } });
await pass(100); d.remove(); await pass(5e3); deny(Object.assign(new Error("no"), { status: 403 })); await settle(); offline = true; now += 1000;
const e = make("e"); dash.append(e); await settle(); await pass(9e3);
out.e = [see(e), said.at(-1), Object.keys(store).filter((k) => k.includes("cooking:")).length];
""")
        self.assertEqual(r, {"e": [None, [False, None], 0]})

    def test_brought_back_from_the_browsers_cache_it_is_this_tabs_again(self):
        r = go(r"""
const left = () => JSON.parse(store[Object.keys(store).find((k) => k.includes("cooking:"))]).left;
const c = await start(); fire("pagehide", { persisted: true }); out.away = left(); fire("pageshow", { persisted: true }); out.back = [left(), see(c)[0]];
""")
        self.assertEqual(r, {"away": True, "back": [False, "Step 1 of 3"]})

    def test_the_shopping_reminder_waits_for_the_cooking_mode_of_another_card(self):
        r = go(r"""
let search = "?fooodie=missing"; const shown = [], d = make("d"), other = make("other", { _c: { size: "week", get: "x" } });
globalThis.URL = class { constructor() { this.pathname = this.search = this.hash = "";
  this.searchParams = { get: () => (search ? "missing" : null), delete: () => { search = ""; } }; } };
globalThis.history = { state: null, replaceState() {} };
for (const x of [d, other]) { delete x._tapLater;
  Object.assign(x, { _plan: { voters: [x._who] }, _show: (n) => shown.push(n), _api: async () => ({ cards: [] }) }); }
d._c = { size: "week" }; const c = await start(); dash.append(d); dash.append(other); await settle();
await d._tapCheck(); await other._tapCheck(); out.meanwhile = [shown.length, search, d._tapWaits, other._tapWaits];
await tap(c, "✕"); await pass(1e3); out.after = [shown, search, d._tapWaits, other._tapWaits];
""")
        self.assertEqual(r, {"meanwhile": [0, "?fooodie=missing", True, True], "after": [["missing"], "", False, False]})

    def test_the_shopping_reminder_is_also_read_from_the_page_around_the_frame(self):
        r = go(r"""
const page = (href) => ({ location: { href }, history: { state: 1, replaceState(s, t, to) { page.to = to; } } });
location.href = "http://ha/fooodie_static/panel.html"; globalThis.history = { replaceState() {} };
out.alone = fooodieTakeParam("missing");
globalThis.parent = window.parent = page("http://ha/fooodie?fooodie=missing&x=1#y");
out.framed = [fooodieTakeParam("missing"), page.to];
window.parent = page("http://ha/fooodie?fooodie=missing");
window.parent.history.replaceState = () => { throw new Error("too many changes"); };
out.refused = fooodieTakeParam("missing");
window.parent = { get location() { throw new Error("another site"); } }; out.foreign = fooodieTakeParam("missing");
""")
        self.assertEqual(r, {"alone": False, "framed": [True, "/fooodie?x=1#y"], "refused": False,
                             "foreign": False})

    def test_a_reminder_tapped_while_fooodie_is_open_is_heard_at_once(self):
        r = go(r"""
const heard = { missing: 0 }, around = {};
const tapped = (href) => { ha.location.href = href; around["location-changed"]?.({ type: "" }); };
const ha = { location: { href: "http://ha/fooodie" }, addEventListener: (n, f) => { around[n] = f; },
  removeEventListener: (n, f) => { if (around[n] === f) delete around[n]; } };
location.href = "http://ha/fooodie_static/panel.html"; window.parent = ha;
const c = make("sidebar", { _tapCheck() { heard.missing++; } }); dash.append(c); await settle();
tapped("http://ha/fooodie"); out.other = heard.missing;
tapped("http://ha/fooodie?fooodie=missing"); out.tapped = heard.missing;
fire("pagehide", { type: "pagehide" }); out.gone = Object.keys(around);           // its page outlives the frame
fire("pageshow", { type: "pageshow" }); out.back = Object.keys(around);
c.remove(); out.removed = Object.keys(around);
""")
        self.assertEqual(r, {"other": 0, "tapped": 1, "gone": [], "back": ["location-changed"], "removed": []})

    def test_a_reminder_that_leads_to_another_view_is_left_to_the_card_there(self):
        r = go(r"""
let heard = 0; const c = make("old view", { _tapCheck() { heard++; } });
const open = (path) => { Object.assign(location, { href: "http://ha" + path + "?fooodie=missing", pathname: path });
  fire("location-changed"); };
dash.append(c); await settle(); open("/essen-abstimmen/abstimmen"); out.leaving = heard;
open("/home/kitchen"); out.here = heard;
""")
        self.assertEqual(r, {"leaving": 0, "here": 1})

    def test_a_refused_load_is_asked_again_also_when_the_card_was_moved(self):
        r = go(r"""
const c = make("moved"); dash.append(c); await settle(); loads.length = 0;
c._loadLater(); await pass(1e3); c.remove(); dash.append(c); await pass(4e3); out.moved = loads.length;
c._loadLater(); document.hidden = true; await pass(4e3); out.hidden = loads.length; document.hidden = false;
c._loadLater(); await pass(4e3); c._loadLater(); await pass(4e3); out.three_times = loads.length;
""")
        self.assertEqual(r, {"moved": 1, "hidden": 1, "three_times": 2})

    def test_the_other_cards_go_on_when_nothing_comes_of_a_start(self):
        """A tapped vote waited for a recipe another card was loading: no steps, an error, the card gone – it comes at
        once."""
        r = go(r"""
const polls = [], d = make("d"); dash.append(d); await settle(); delete d._tapLater;
Object.assign(d, { _plan: { voters: [d._who] }, _c: { size: "week" }, _votesShow: () => polls.push(1) });
location.href = "http://ha/?fooodie=vote"; globalThis.history = { replaceState() {} };
for (const how of ["no steps", "error", "gone", "cooking"]) {
  let come; const slow = new Promise((ok) => { come = ok; });
  const a = make("a", { _run: (f) => f().catch(() => null), _api: async (p) => { if (p !== "recipe/8") return api(p); await slow;
    if (how === "error") throw new Error("no"); return { ...recipe, id: 8, steps: how === "no steps" ? [] : recipe.steps }; } });
  dash.append(a); await settle(); polls.length = 0;
  const tapped = a._cookFromPlan(8, ""); await d._tapCheck(); const waits = [d._tapWaits, polls.length];
  if (how === "gone") { a.remove(); await pass(5e3); } else { come(); await tapped; await pass(1e3); }
  out[how] = [...waits, polls.length, d._tapWaits];
  if (how === "cooking") { await tap(a, "✕"); await pass(1e3); out.closed = polls.length; }
}
""")
        self.assertEqual(r, {**{n: [True, 0, 1, False] for n in ("no steps", "error", "gone")}, "cooking": [True, 0, 0, True], "closed": 1})

    def test_a_tv_view_does_not_speak_for_the_page(self):
        r = go(r"""
dash.append(make("tv", { _c: { size: "tv" } })); await pass(5e3); out.tv = [...said]; dash.append(make("c")); await pass(5e3); out.card = said;
""")
        self.assertEqual(r, {"tv": [], "card": [[False, None]]})

    def test_a_card_of_another_size_does_not_say_closed(self):
        r = go(r"""
const c = await start(); said.length = 0; await reload({ card: { _c: { size: "week" } } }); out.first = said.slice(1);
const d = make("calendar"); dash.append(d); await pass(5e3); out.then = said.slice(1); await tap(d, "✕");
await start(); said.length = 0; await reload({ card: { _c: { size: "week" } } }); await pass(5e3); out.alone = said.slice(1);
""")
        self.assertEqual(r, {"first": [], "then": [[True, 7]], "alone": [[False, None]]})

    def test_listeners_and_place(self):
        r = go(r"""
const c = await start(); out.on = ready.size; c.remove(); await pass(1); c.remove(); await pass(5e3);              // taken out of the page itself
out.twice = [see(c)[0], c.parentNode === body, on["location-changed"].size];
await tap(c, "✕"); await pass(10); out.end = [on["location-changed"].size, body.kids.length];
fire("pagehide", { persisted: true }); out.kept = ready.size; fire("pagehide", { persisted: false }); out.off = ready.size;
""")
        # (on: the login's, too; location-changed: cooking mode's and the one for a tapped reminder)
        self.assertEqual(r, {"on": 2, "twice": ["Step 1 of 3", True, 2], "end": [0, 0], "kept": 2, "off": 0})

    def test_nothing_is_saved_once_the_login_has_ended(self):
        """The login's end takes what the browser kept: cooking mode, still open, does not write it again."""
        r = go(r"""
const kept = () => Object.keys(store).filter((k) => k.startsWith("fooodie_snapshot:")).length;
const c = await start(); out.before = kept(); for (const f of ready) f(connection, 2); out.over = kept();
await tap(c, "Next"); await pass(60e3); fire("pagehide", { persisted: false }); out.after = [kept(), see(c)[0]];
c._snapshot("fooodie_snapshot:Kiosk:x", { days: [] }); offline = true; await tap(c, "✕"); await pass(1e3); out.end = [kept(), c._cookEnds().length];
""")
        self.assertEqual(r, {"before": 1, "over": 0, "after": [0, "Step 2 of 3"], "end": [0, 1]})

    def test_an_end_not_heard_yet_outlives_the_login(self):
        """Closed without a connection, then the login ends: nothing stays in the browser, but Fooodie hears of it."""
        r = go(r"""
const kept = () => Object.keys(store).filter((k) => k.startsWith("fooodie_snapshot:")).length;
const c = await start(); offline = true; await tap(c, "✕"); await pass(1e3);
out.before = [kept(), c._cookEnds().length];
for (const f of ready) f(connection, 2); out.over = [kept(), c._cookEnds().length];
offline = false; posts.length = 0; await pass(20 * 60e3); out.told = [...posts];
out.end = [kept(), c._cookEnds().length];
await c._cooking_mode({ id: 7 }, "", null); await settle(); offline = true; await tap(c, "✕"); await pass(1e3);
store[c._snapSource() + "cookend"] = "{"; for (const s of Object.values(window.__fooodieCook.sent)) s.here = false;
for (const f of ready) f(connection, 2); out.damaged = [kept(), c._cookEnds().length];
""")
        self.assertEqual(r, {"before": [1, 1], "over": [0, 1], "told": [["close", 0, "there"]], "end": [0, 0],
                             "damaged": [0, 1]})

    def test_a_refusal_ends_it_for_good(self):
        """No access any more: neither kept nor opened again, whenever the answer comes."""
        r = go(r"""
const kept = () => Object.keys(store).filter((k) => k.includes("cooking:")).length;
let c = await start(); const mine = Object.keys(store).find((k) => k.includes("cooking:")), old = store[mine];
now += 1000; fooodieRefusedNow(c._snapSource()); delete store[mine]; await tap(c, "Next"); await pass(60e3); out.not_kept = kept();
store[mine] = old; let d = await reload(); out.old_one = [see(d), kept()];
now += 1000; await d._cooking_mode({ id: 7 }, "", null); await settle();
const late = new Promise((_, fail) => { globalThis.fail = () => fail(Object.assign(new Error("no"), { status: 403 })); });
d = await reload({ card: { _api: (p) => (p.startsWith("recipe/") ? late : api(p)) } }); setTimeout(fail, 9e3);
await pass(5e3); out.waits = see(d)[0]; await pass(5e3); out.late = [see(d), kept(), said.at(-1)[0]];
""")
        self.assertEqual(r, {"not_kept": 0, "old_one": [None, 0], "waits": "Step 1 of 3", "late": [None, 0, False]})

    def test_refused_by_another_answer_while_it_opens_again(self):
        """The recipe is slow, the plan is refused meanwhile: it is not opened from what the browser kept (CodeRabbit)."""
        r = go(r"""
await start(); now += 1000;
const d = await reload({ card: { _api: (p) => (p.startsWith("recipe/") ? new Promise(() => {}) : api(p)) } });
now -= 3600e3; fooodieRefusedNow(d._snapSource()); now += 3600e3; await pass(5e3);         // (the clock was set back)
out.see = see(d); out.kept = Object.keys(store).filter((k) => k.includes("cooking:")).length; out.said = said.at(-1); out.card = window.__fooodieCook.card;
""")
        self.assertEqual(r, {"see": None, "kept": 0, "said": [False, 7], "card": None})

    def test_home_assistant_without_fooodie_yet(self):
        """Its own 404 (Fooodie is not started) is no answer about the recipe; and one deleted meanwhile is cooked to its end."""
        r = go(r"""
const gone = (own) => Object.assign(new Error("no"), { status: 404, own });
const not = (own) => ({ _api: async (p) => { if (p.startsWith("recipe/")) throw gone(own); return {}; } });
await start(); let d = await reload({ card: not(false) }); out.starting = see(d)[0]; d = await reload({ card: not(true) }); out.deleted = see(d)[0];
""")
        self.assertEqual(r, {"starting": "Step 1 of 3", "deleted": "Step 1 of 3"})

    def test_the_90_minutes_count_from_the_last_touch_or_key(self):
        r = go(r"""
const keys = []; document.addEventListener = (n, f) => { if (n === "keydown") keys.push(f); };
let c = await start(); await pass(80 * 60e3); let d = await reload({ after: 11 * 60e3 }); out.only_shown = see(d);
keys.length = 0; await d._cooking_mode({ id: 7 }, "", null); await settle(); await pass(80 * 60e3);
keys[0]({ key: "ArrowRight", preventDefault() {} }); await settle(); d = await reload({ after: 11 * 60e3 }); out.key = see(d)[0];
""")
        self.assertEqual(r, {"only_shown": None, "key": "Step 2 of 3"})

    def test_a_tab_that_is_gone(self):
        """Its page ended without a word (the tablet's app was killed): another one goes on after a while, not at once."""
        r = go(r"""
await start(); const mine = Object.keys(store).find((k) => k.includes("cooking:")), x = { ...JSON.parse(store[mine]), left: false };
let d = await reload({ tab: true, after: 0 }); await tap(d, "✕"); delete session.fooodie_tab;
store[mine] = JSON.stringify({ ...x, at: now - 100e3, touched: now }); d = await reload({ tab: true }); out.soon = see(d);
store[mine] = JSON.stringify({ ...x, at: now - 200e3, touched: now }); d = await reload({ tab: true }); out.later = see(d)[0];
""")
        self.assertEqual(r, {"soon": None, "later": "Step 1 of 3"})

    def test_the_card_that_waits_stays_connected_and_awake(self):
        r = go(r"""
const c = await start(); let grabs = 0; c._awakeFetch = () => { grabs += 1; }; c.remove(); await pass(1); out.awake = grabs;
const h = { user: { name: "Kiosk" }, language: "en", connection, fresh: true }; const d = make("d"); dash.append(d); d.hass = h; out.hass = c._h === h;
c.shadowRoot.querySelector(".level").append(el("div", "toast")); const all = c.shadowRoot.querySelector;
await tap(c, "✕"); await pass(1e3); out.message = c.isConnected; await pass(4e3); out.gone = c.isConnected;
""")
        self.assertEqual(r, {"awake": 1, "hass": True, "message": True, "gone": False})


if __name__ == "__main__":
    unittest.main()
