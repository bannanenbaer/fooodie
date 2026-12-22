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
        plan.suggest(day(5), self.roast, B)                                    # marinate from day 2 at the latest
        res = shopping.compute([], start=day(0), days=7)
        self.assertEqual(res["held"], [])                                     # the beef goes on the list now
        self.assertTrue(any("Hähnchen" in t for t in res["items"]))

    def test_held_rows_are_due_by_the_preparation(self):
        plan.suggest(day(7), self.roast, B)                                    # latest start: day 4
        shopping.compute([], start=day(0), days=8)
        self.assertEqual([r["name"] for r in db.rows("SELECT name FROM fresh_later")], ["hähnchenbrust"])
        self.assertEqual(shopping._due_rows(), [])
        with mock.patch.object(plan, "today", return_value=fresh.TODAY + fresh.dt.timedelta(days=2)):
            self.assertEqual([r["name"] for r in shopping._due_rows()], ["hähnchenbrust"])   # day 2 + 2 >= day 4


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
console.log(JSON.stringify(out));"""


@unittest.skipUnless(card_test.NODE, "node not installed")
class CardStep1(unittest.TestCase):
    def test_one_token_per_row_and_the_old_server(self):
        r = card_test.run(STEP1)
        self.assertEqual(r["keys"], [["2026-12-22|-3"], ["2026-12-22|-3", "2026-12-22|7"]])   # the curry only when ticked
        self.assertEqual(r["old server"], [["2026-12-22"], ["2026-12-22"]])                    # no key: the day


@unittest.skipUnless(card_test.NODE, "node not installed")
class CardChoice(unittest.TestCase):
    def test_the_card_sends_one_token_per_row(self):
        src = open(card_test.CARD, encoding="utf-8").read()
        self.assertIn('const tok = (t) => (t.key != null ? `${t.date}|${t.key}` : t.date);', src)
        self.assertIn('classify.push("shown:");', src)
