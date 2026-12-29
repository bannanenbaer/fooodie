# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, findings 7 and 12): the shopping list's choice names each dish and course of a
day ("date|key") – a new side ticked does not bring back the main dish taken over before; the confirmation says which
held boxes the preview showed, also when there were none, so a fresh thing ticked for the list is held back (not lost)
when the window shrank meanwhile."""
import unittest
from unittest import mock

import ai
import db
import plan
import settings
import shopping
from tests import test_card_startup as card_test
from tests import test_fresh_later as fresh          # the module, not its class: its tests must not run twice
from tests.test_bought import B, Base, recipe

day = fresh.day


class Shopping(Base):
    def setUp(self):
        super().setUp()
        for p in (mock.patch.object(plan, "today", return_value=fresh.TODAY),
                  mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI"))):
            p.start()
            self.addCleanup(p.stop)
        self.curry = recipe("Curry", ["500 g Hähnchenbrust", "1 Dose Kokosmilch", "1 Bund Koriander"])
        self.soup = recipe("Suppe", ["1 kg Kartoffeln", "200 ml Sahne"])

    def on(self, days):
        settings.current.update(fresh_later=True, fresh_days=days)

    def held(self):
        return [(r["date"], r["recipe_id"], r["name"]) for r in db.rows("SELECT * FROM fresh_later ORDER BY date, name")]


class Choice(Shopping):

    def test_a_new_side_does_not_bring_back_the_main_dish(self):
        plan.suggest(day(1), self.curry, B)
        shopping.compute([], start=day(1), days=1)                         # the curry taken over
        gid = plan.course_add(day(1), "side", B, text="100 g Reis")["id"]
        step1 = shopping.compute([], start=day(1), days=1, remember=False, only_days=True)
        self.assertEqual([(t["title"], t["key"]) for t in step1["days"]], [("+ 100 g Reis", -gid)])
        self.assertEqual([(t["title"], t["key"]) for t in step1["already"]], [("Curry", self.curry)])
        res = shopping.compute([], start=day(1), days=1, remember=False, days_choice=["%s|%d" % (day(1), -gid)])
        self.assertEqual(len(res["items"]), 1)                                # the rice only, no chicken again
        self.assertIn("Reis", res["items"][0])
        # the curry ticked explicitly (list cleared): it comes again; an older card's whole day still works
        res = shopping.compute([], start=day(1), days=1, remember=False, days_choice=["%s|%d" % (day(1), self.curry)])
        self.assertTrue(any("Hähnchen" in t for t in res["items"]))
        res = shopping.compute([], start=day(1), days=1, remember=False, days_choice=[day(1)])
        self.assertEqual(len(res["items"]), 4)
        # a script naming a whole day and a meal of it: both count
        res = shopping.compute([], start=day(1), days=1, remember=False, days_choice=[day(1), "%s|%d" % (day(1), -gid)])
        self.assertEqual(len(res["items"]), 4)

    def test_a_shrunk_window_keeps_the_ticked_fresh_thing(self):
        plan.suggest(day(4), self.soup, B)
        self.on(4)                                                             # preview: soup near, cream on the list
        preview = shopping.compute([], start=day(0), days=7, remember=False)
        self.assertEqual(preview["held"], [])
        self.on(2)                                                             # shrunk before confirming
        names = [p["name"] for g in preview["sections"] for p in g["post"]]
        shopping.compute([], start=day(0), days=7, classify=names + ["shown:"])
        self.assertEqual(self.held(), [(day(4), self.soup, "sahne")])        # held back now, comes in time


class FreshBeforePreparation(Shopping):
    """Codex 5: fresh things of a meal that is marinated come by its preparation, not by the meal's day."""
    def setUp(self):
        super().setUp()
        self.roast = db.save_recipe({"title": "Sauerbraten", "ingredients": ["1 kg Hähnchenbrust", "1 l Rotwein"],
                                     "steps": ["Das Fleisch 3 bis 5 Tage im Kühlschrank marinieren.", "Schmoren."]})
        self.on(2)

    def test_not_held_once_the_preparation_is_near(self):
        plan.suggest(day(7), self.roast, B)                                    # marinated from day 2 on
        res = shopping.compute([], start=day(0), days=8)
        self.assertEqual(res["held"], [])                                     # the beef goes on the list now
        self.assertTrue(any("Hähnchen" in t for t in res["items"]))

    def test_held_rows_are_due_by_the_preparation(self):
        plan.suggest(day(10), self.roast, B)                                   # first start, with its reminder: day 5
        shopping.compute([], start=day(0), days=11)
        self.assertEqual([r["name"] for r in db.rows("SELECT name FROM fresh_later")], ["hähnchenbrust"])
        self.assertEqual(shopping._due_rows(), [])
        with mock.patch.object(plan, "today", return_value=fresh.TODAY + fresh.dt.timedelta(days=2)):
            self.assertEqual(shopping._due_rows(), [])
        with mock.patch.object(plan, "today", return_value=fresh.TODAY + fresh.dt.timedelta(days=3)):
            self.assertEqual([r["name"] for r in shopping._due_rows()], ["hähnchenbrust"])   # day 3 + 2 >= day 5


STEP1 = r"""
const D = "2026-12-22";
const out = {};
for (const [name, ans] of [["keys", { days: [{ date: D, key: -3, title: "+ Reis" }], already: [{ date: D, key: 7, title: "Curry" }] }],
                           ["old server", { days: [{ date: D, title: "Curry" }], already: [] }]]) {
  const el = (tag, cls, text) => ({ tag, cls, text, kids: [], checked: false, on: {}, isConnected: true,
    append(...x) { this.kids.push(...x); }, replaceChildren(...x) { this.kids = x; },
    addEventListener(ev, fn) { this.on[ev] = fn; } });
  const buttons = {}, shown = [];
  const c = card({ _c: {}, _start: null, _days: () => 7, _window: () => el("div"), _el: el, _retailerBar: async () => {},
    _button: (text, fn, cls) => { buttons[text] = fn; return el("button", cls, text); },
    _dayName: () => ["Di", "22.12."], _iso: () => D, _status: {},
    _api: async () => ans, _show: (view, o) => shown.push(o.days_choice) });
  Object.defineProperty(c, "_may", { value: false });
  await c._f_shopping({});
  const next = buttons[Object.keys(buttons).find((t) => t.includes("→"))];
  next();                                                       // as shown: the new side only
  c._shoppingState.retry.add(D + "|7");                         // the curry ticked again (list cleared)
  next();
  out[name] = shown;
}
for (const [name, more] of [["again", { again: true }], ["changed", { already: [], again: true }],
                           ["only added to", {}]]) {
  const el = (tag, cls, text) => ({ tag, cls, text, on: {}, isConnected: true, append() {}, replaceChildren() {},
    addEventListener() {} });
  const buttons = {}, shown = [];
  const c = card({ _c: {}, _start: null, _days: () => 7, _window: () => el("div"), _el: el,
    _retailerBar: async () => {}, _dayName: () => ["Di", "22.12."],
    _button: (text, fn, cls) => { buttons[text] = fn; return el("button", cls, text); },
    _api: async () => ({ days: [{ date: D, key: 7, title: "Chili" }],
      already: [{ date: D, key: -3, title: "+ Reis" }], ...more }),
    _show: (view, o) => shown.push([view, o]) });
  Object.defineProperty(c, "_may", { value: false });
  await c._f_shopping({});
  const again = buttons["🔄 Work the list out again"];
  if (again) { again(); c._shoppingState.retry.add(D + "|-3"); c._shoppingState.daysOff.add(D + "|7"); again(); }
  out[name] = shown;
}
console.log(JSON.stringify(out));"""


@unittest.skipUnless(card_test.NODE, "node not installed")
class CardStep1(unittest.TestCase):
    def test_work_the_list_out_again(self):
        """All dishes on the list already, once each, and the new ones that are ticked; only where there is one."""
        r = card_test.run(STEP1)
        both, side, dish = ["2026-12-22|7", "2026-12-22|-3"], ["2026-12-22|-3"], ["2026-12-22|7"]
        self.assertEqual(r["again"], [["shopping2", {"days_choice": x, "again": True}] for x in (both, side)])
        self.assertEqual(r["changed"][0], ["shopping2", {"days_choice": dish, "again": True}])
        self.assertEqual(r["only added to"], [])         # nothing on it yet, or the shared Einkaufsliste

    def test_one_token_per_row_and_the_old_server(self):
        r = card_test.run(STEP1)
        self.assertEqual(r["keys"], [["2026-12-22|-3"], ["2026-12-22|-3", "2026-12-22|7"]])   # the curry only when ticked
        self.assertEqual(r["old server"], [["2026-12-22"], ["2026-12-22"]])                    # no key: the day


CHIPS = r"""
const out = {};
for (const name of ["at home", "marked later", "nothing in the preview", "unticked", "no longer at home", "closed meanwhile"]) {
  const el = (tag, cls, text) => ({ tag, cls, text, kids: [], checked: false, on: {}, isConnected: true, style: {},
    append(...x) { x.forEach((k) => { if (k && k.kids) k.parent = this; }); this.kids.push(...x); }, replaceChildren(...x) { this.kids = x; },
    remove() { this.parent.kids = this.parent.kids.filter((k) => k !== this); },
    addEventListener(ev, fn) { this.on[ev] = fn; },
    querySelectorAll(s) {
      return this.kids.flatMap((k) => (k.tag === (s === "button" ? s : "input") ? [k] : k.querySelectorAll ? k.querySelectorAll(s) : [])); } });
  const buttons = {}, frame = el("div"), log = []; let closed = 0;
  const line = (n) => ({ name: n, text: n, recipes: [] });
  const names = name === "nothing in the preview" ? [] : ["marked later", "no longer at home"].includes(name) ? ["reis"] : ["reis", "milch"];
  const result = { sections: names.length ? [{ name: "x", post: names.map(line) }] : [], items: names, left_out: [], held: [], days: [] };
  const c = card({ _c: {}, _start: null, _days: () => 7, _window: () => frame, _el: el, _message: () => {}, _to: () => { closed++; },
    _button: (text, fn, cls) => { (buttons[text] = buttons[text] || []).push(fn); return el("button", cls, text); }, _pantryOn: () => true,
    _meter: () => ({ el: el("div"), put() {} }), _run: async (fn) => fn(),
    _api: async (path, body) => {
      if (path === "shopping/preview") return { job: "j" };
      if (path === "shopping/preview/j") return { done: true, progress: 100, result };
      if (path === "shopping/fill") { log.push(body.classify); if (name === "closed meanwhile") frame.isConnected = false; return { entries: 1, days: [] }; }
      return { pantry: [{ name: "milch", display: "Milch", all: true }] };         // the mark is already stored
    } });
  Object.defineProperty(c, "_may", { value: true });
  await c._f_shopping2({ days_choice: ["2026-12-22|7"] });
  const chip = () => frame.querySelectorAll("button").find((k) => k.on.click);
  const go = frame.querySelectorAll("button").find((k) => (k.text || "").includes("\u{1F6D2}"));
  log.push(chip().textContent, go.disabled);
  if (name === "at home") await buttons["always at home"][1]();
  if (name === "unticked") {
    const box = frame.querySelectorAll("input").find((b) => b.value === "milch"); box.checked = false; box.on.change();
    for (const k of all(frame)) if (k.on.change && k.tag !== "input") k.on.change();       // it bubbles
  }
  log.push(chip().textContent);
  if (name !== "closed meanwhile") { await chip().on.click(); log.push(chip().textContent, go.disabled); }
  if (name === "no longer at home") await buttons["×"][0]();
  await buttons[Object.keys(buttons).find((t) => t.includes("\u{1F6D2}"))][0]();
  out[name] = [...log, closed];
}
function all(k) { return [k, ...(k.kids || []).flatMap((x) => (x && x.kids ? all(x) : []))]; }
console.log(JSON.stringify(out));"""

STEP2 = r"""
const out = {};
let answer = null;
for (const [name, held] of [["none held", []], ["run out", []], ["only run out", []], ["run out, slow", []], ["tapped while writing", []],
                           ["only run out, refused", []],
                           ["held", [{ name: "sahne", token: "fresh:sahne@7", text: "200 ml Sahne", recipe: "Suppe" }]]]) {
  const el = (tag, cls, text) => ({ tag, cls, text, kids: [], checked: false, on: {}, isConnected: true, style: {},
    append(...x) { this.kids.push(...x); }, replaceChildren(...x) { this.kids = x; },
    addEventListener(ev, fn) { this.on[ev] = fn; },
    querySelectorAll(s) {
      return this.kids.flatMap((k) => (k.tag === (s === "button" ? s : "input") ? [k] : k.querySelectorAll ? k.querySelectorAll(s) : [])); } });
  const buttons = {}, sent = [], frame = el("div");
  const runOut = name.includes("run out"); let marks = 0;
  const result = { sections: name.startsWith("only run out") ? [] :
                     [{ name: "Gemuese", post: [{ name: "kartoffel", text: "1 kg Kartoffeln", recipes: ["Suppe"] }] }],
                   items: name.includes("slow") ? ["Kartoffeln: 1 kg"] : [], left_out: [], held, fresh_days: 2, days: [] };
  const c = card({ _c: {}, _start: null, _days: () => 7, _window: () => frame, _el: el, _message: () => {}, _to: () => {},
    _button: (text, fn, cls) => { buttons[text] = fn; return el("button", cls, text); }, _pantryOn: () => false,
    _meter: () => ({ el: el("div"), put() {} }), _run: async (fn) => fn(),
    _api: async (path, body) => {
      if (path === "shopping/preview") return { job: "j" };
      if (path === "shopping/preview/j") return { done: true, progress: 100, result };
      if (path === "shopping/fill" && name === "tapped while writing") {
        sent.push(body.classify);
        const chip = frame.querySelectorAll("button").find((k) => k.on && k.on.click);
        await chip.on.click(); sent.push([chip.disabled, chip.textContent, marks]); return null;
      }
      if (body && path === "pantry") marks++;
      if (path === "shopping/fill") { sent.push(body.classify); return { entries: 1, days: [] }; }
      if (body && name.includes(",")) return new Promise((ok) => { answer = ok; });
      return { pantry: runOut || name === "tapped while writing" ? [{ name: "milch", display: "Milch", all: false }] : [] };
    } });
  Object.defineProperty(c, "_may", { value: false });
  await c._f_shopping2({ days_choice: ["2026-12-22|7"] });
  const go = frame.querySelectorAll("button").find((k) => (k.text || "").includes("🛒"));
  if (name === "only run out") sent.push(go.disabled);
  if (name.includes(",")) {
    const chip = frame.querySelectorAll("button").find((k) => k.on && k.on.click), was = go.disabled;
    const tap = chip.on.click(); chip.on.click();                       // tapped twice: one request
    sent.push([was, go.disabled]);
    answer(name.includes("slow") ? {} : null); await tap;
    sent.push(go.disabled);
  } else if (runOut) await frame.querySelectorAll("button").find((k) => k.on && k.on.click).on.click();
  if (name === "only run out") sent.push(go.disabled);
  await buttons[Object.keys(buttons).find((t) => t.includes("🛒"))]();
  if (name === "tapped while writing") sent.push(frame.querySelectorAll("button").find((k) => k.on && k.on.click).disabled);
  out[name] = sent;
}
console.log(JSON.stringify(out));"""


AGAIN = r"""
const out = [];
for (const again of [undefined, true]) {
  const el = (tag, cls, text) => ({ tag, cls, text, isConnected: true, append() {}, replaceChildren() {},
    addEventListener() {}, querySelectorAll: () => [] });
  const said = [], sent = []; let go, press;
  const c = card({ _c: {}, _days: () => 7, _window: () => el("div"),
    _el: (t, k, x) => { said.push(x); return el(t, k, x); },
    _message() {}, _to() {}, _meter: () => ({ el: el("div"), put() {} }), _run: (fn) => fn(),
    _button: (text, fn, cls) => { const b = el("button", cls, text);
      if (text.includes("\u{1F6D2}")) { go = b; press = fn; } return b; },
    _api: async (path, body) => {
      if (path === "shopping/preview") return { job: "j" };
      if (path === "shopping/preview/j") {
        return { done: true, result: { sections: [], items: [], left_out: [], held: [] } };
      }
      if (path === "shopping/fill") { sent.push(body.new); return { entries: 0, days: [] }; }
      return { pantry: [] };
    } });
  Object.defineProperty(c, "_may", { value: false });
  await c._f_shopping2({ days_choice: [], again });
  const off = go.disabled; await press();
  out.push([said.some((x) => /in place of the old/.test(x)), said.some((x) => /on the list stays|Nothing new/.test(x)),
    said.some((x) => /^Nothing to buy/.test(x)), off, sent]);
}
console.log(JSON.stringify(out));"""


@unittest.skipUnless(card_test.NODE, "node not installed")
class CardStep2(unittest.TestCase):
    def test_working_out_again_replaces(self):
        """Also with nothing new to buy: the dish no longer planned still has to come off the list."""
        self.assertEqual(card_test.run(AGAIN), [[False, True, False, True, [False]],
                                                [True, False, True, False, [True]]])

    def test_the_confirmation_says_which_held_boxes_it_showed(self):
        r = card_test.run(STEP2)
        self.assertEqual(r["none held"], [["kartoffel", "shown:"]])
        self.assertEqual(r["run out"], [["kartoffel", "milch", "shown:"]])       # “goes on the list” – and it does
        self.assertEqual(r["only run out"], [True, False, ["milch", "shown:"]])   # nothing else on the preview: the button works now
        # confirming waits for the tap being saved: the list would miss it otherwise; refused, there is nothing to confirm
        self.assertEqual(r["run out, slow"], [[False, True], False, ["kartoffel", "milch", "shown:"]])
        # the choice is already sent: no tap, no “goes on the list” for nothing; the writing failed: it can be tapped again
        self.assertEqual(r["tapped while writing"], [["kartoffel", "shown:"], [True, "Milch · run out?", 0], False])
        self.assertEqual(r["only run out, refused"], [[True, True], True, ["shown:"]])
        self.assertEqual(r["held"], [["kartoffel", "fresh:sahne@7", "shown:fresh:sahne@7", "shown:"]])

    def test_a_chip_says_on_the_list_only_when_it_is_sent(self):
        r = card_test.run(CHIPS)
        on, off, sent = "Milch – goes on the list", "Milch · run out?", ["reis", "milch", "shown:"]
        self.assertEqual(r["at home"], [on, False, off, on, False, sent, 1])                 # its line is gone: tap it, or it is not wanted
        self.assertEqual(r["marked later"], [off, False, off, on, False, sent, 1])            # after the preview was made, on another device
        self.assertEqual(r["nothing in the preview"], [off, True, off, on, False, ["milch", "shown:"], 1])
        self.assertEqual(r["no longer at home"], [off, False, off, on, False, sent, 1])       # run out, then ×: it is still wanted
        self.assertEqual(r["unticked"], [on, False, off, on, False, sent, 1])
        self.assertEqual(r["closed meanwhile"], [on, False, on, sent, 0])                     # whatever was opened since stays open
