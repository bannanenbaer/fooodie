# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""card.js on dashboards that ran with the old card before (Benno, 24.12.2026): the TV view without its sensor, a
remembered view with a German name, seven days in the calendar, and an event when cooking mode opens and closes."""
import unittest

from tests.test_card_startup import NODE, run


@unittest.skipUnless(NODE, "node not installed")
class Tv(unittest.TestCase):
    def test_loads_without_the_sensor_of_the_planning_round(self):
        r = run(r"""
const out = [];
for (const sensor of [undefined, { attributes: { state: 3, days: 5 } }]) {
  let loads = 0, draws = 0;
  const c = card({ _c: { size: "tv", days: 7 }, _load() { loads++; }, _render() { draws++; } });
  const h = () => ({ states: sensor ? { "sensor.fooodie_round": sensor } : {}, language: "en" });
  c.hass = h(); const first = loads;
  c.hass = h(); c.hass = h(); const again = loads;                      // every change in Home Assistant sets hass: no load each time
  c.hass = { states: { "sensor.fooodie_round": { attributes: { state: 4, days: 5 } } }, language: "en" };   // the round begins or goes on
  out.push([first, again, loads]);
}
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [[1, 1, 2], [1, 1, 2]])


@unittest.skipUnless(NODE, "node not installed")
class View(unittest.TestCase):
    VALUES = ["rezepte", "vorrat", "woche", "recipes", "pantry", "week", "list", "constructor", 7]
    NOW = ["recipes", "pantry", "week", "recipes", "pantry", "week", "week", "week", "week"]

    def test_the_view_this_browser_remembers(self):
        r = run(r"""
globalThis.ResizeObserver = class { observe() {} };
const out = [];
for (const v of %s) {
  store.fooodie_view = JSON.stringify(v);
  const c = card({ shadowRoot: {}, _render() {} });
  c.setConfig({ size: "large" });
  out.push(c._view);
}
console.log(JSON.stringify(out));
""" % self.VALUES)
        self.assertEqual(r, self.NOW)

    def test_the_view_the_server_remembers(self):
        r = run(r"""
const out = [];
for (const v of %s) {
  window.__fooodieRemembered = { view: v };
  let draws = 0;
  const c = card({ _view: "week", _h: { language: "en" }, _levelOpen: () => false, _render() { draws++; } });
  c._rememberApply(); c._rememberApply();
  out.push([c._view, draws]);
}
console.log(JSON.stringify(out));
""" % self.VALUES)
        self.assertEqual(r, [[v, int(v != "week")] for v in self.NOW])      # drawn once, not at every answer

    def test_an_old_one_only_known_here_goes_to_the_server_under_its_new_name(self):
        r = run(r"""
store.fooodie_view = '"vorrat"';
const saved = [];
const c = card({ _h: { user: { name: "Anna" }, language: "en" }, _api: async () => ({}), _memSave: (n, v) => saved.push([n, v]), _levelOpen: () => true });
Object.defineProperty(c, "_who", { value: "Anna" });
await c._rememberLoad();
console.log(JSON.stringify(saved));
""")
        self.assertEqual(r, [["view", "pantry"]])


@unittest.skipUnless(NODE, "node not installed")
class Calendar(unittest.TestCase):
    def test_seven_days_have_their_own_grid(self):
        r = run(r"""
const make = (tag, cls) => ({ tag, className: cls || "", children: [], append(...x) { this.children.push(...x); }, addEventListener() {} });
const out = [];
for (const n of [7, 5]) {
  const days = Array.from({ length: n }, (_, i) => ({ date: `2026-12-${10 + i}`, suggestions: [], status: "" }));
  const k = make("div");
  card({ _c: { direct: "x" }, _plan: { days }, _el: make, _scanButton: () => null })._calendar(k);
  const row = k.children[1];
  out.push([row.className, row.children.length, !!row.lang]);
}
const css = Card.css;
out.push(/\.calendar\.seven \{ grid-template-columns: repeat\(7, minmax\(0, 1fr\)\)/.test(css),
  /max-width: 480px\) \{\s*\.calendar\.seven \{ grid-template-columns: repeat\(3,/.test(css));
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, [["calendar seven", 7, True], ["calendar", 5, True], True, True])


@unittest.skipUnless(NODE, "node not installed")
class CookingEvent(unittest.TestCase):
    def test_cooking_mode_says_when_it_opens_and_closes(self):
        r = run(r"""
const seen = [], on = {};
globalThis.CustomEvent = class { constructor(type, o) { this.type = type; this.detail = o.detail; } };
globalThis.parent = globalThis; globalThis.location = { pathname: "/kitchen" };
globalThis.dispatchEvent = (e) => seen.push([e.detail.active, e.detail.recipe_id]);
globalThis.addEventListener = (n, f) => { (on[n] = on[n] || new Set()).add(f); };
globalThis.removeEventListener = (n, f) => on[n].delete(f);
const fire = (n, e = {}) => [...on[n]].forEach((f) => f(e));
globalThis.document = { documentElement: { style: {} }, body: { style: {} }, addEventListener() {}, removeEventListener() {} };
const level = { children: [], append() {} };
// drawing the steps is not looked at here: it stops there, open as it is
const c = card({ shadowRoot: { querySelector: () => level }, _to() {}, _rcache: {}, _awakeOn() {}, _awakeOff() {},
  _api: async (p) => ({ id: Number(p.split("/")[1]) }),
  _el: () => ({ style: {}, focus() {}, contains: () => false, remove() {} }), _recipeSteps() { throw new Error("drawing"); } });
const end = () => { try { c._cookEnd(); } catch (e) { /* what drawing would have set up is missing */ } };
const again = () => { c._cookCleanup = null; return c._cooking_mode({ id: 7 }, "", null).catch(() => {}); };
const out = {};
const part = (name) => { out[name] = seen.splice(0); };
await c._cooking_mode({ id: 7 }, "", null).catch(() => {}); part("open");
end(); end(); part("closed");
c._cookKeep = () => {};                                     // (what a reload goes on with: test_card_cook_reconnect)
globalThis.parent = { document: {}, location: { pathname: "/fooodie" }, dispatchEvent() {} };      // in Home Assistant's frame
await again(); parent.location.pathname = "/home"; fire("pagehide"); fire("pagehide"); part("page left");
fire("pageshow", { persisted: false }); part("page shown");
try { fire("pageshow", { persisted: true }); } catch (e) { /* it is kept again, too: needs what drawing would have set up */ } part("brought back");
end(); part("closed again");
out.listeners = on.pagehide.size + on.pageshow.size;
console.log(JSON.stringify(out));
""")
        self.assertEqual(r, {"open": [[True, 7]], "closed": [[False, 7]], "page left": [[True, 7], [False, 7]], "page shown": [],
                             "brought back": [[True, 7]], "closed again": [[False, 7]], "listeners": 0})

    def test_said_on_the_window_and_on_the_page_around_the_frame(self):
        r = run(r"""
globalThis.CustomEvent = class { constructor(type, o) { this.type = type; this.detail = o.detail; } };
const seen = [];
globalThis.dispatchEvent = (e) => seen.push(["own", e.type, e.detail]);
const c = card({});
globalThis.parent = globalThis; c._cookSay(true, 7);                                     // a dashboard card: once
globalThis.parent = { document: {}, dispatchEvent: (e) => seen.push(["around", e.type, e.detail]) };
c._cookSay(false, 7);                                                                    // Fooodie's page in Home Assistant's frame
globalThis.parent = { get document() { throw new Error("other origin"); } }; c._cookSay(true, 8);
console.log(JSON.stringify(seen));
""")
        self.assertEqual(r, [["own", "fooodie-cooking", {"active": True, "recipe_id": 7}], ["own", "fooodie-cooking", {"active": False, "recipe_id": 7}],
                             ["around", "fooodie-cooking", {"active": False, "recipe_id": 7}], ["own", "fooodie-cooking", {"active": True, "recipe_id": 8}]])
