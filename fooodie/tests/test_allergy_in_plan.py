# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The week plan says at the top of a day that its dish is not for everyone, and marks my own allergies among the ingredients."""
import unittest

import recipe_text
from tests.test_card_startup import NODE, run

DAY = r"""
(async () => {
  const out = {};
  const node = () => ({ children: [], dataset: {}, classList: { add() {} }, append(...x) { this.children.push(...x); },
    replaceChildren(...x) { this.children = x; }, addEventListener() {} });
  for (const bad of [true, false]) {
    const c = card({ _plan: { voters: [], admins: [], days: [], hints: [] }, _c: { direct: true }, _wide: true, _el: node });
    const said = [];
    c._fitsNot = () => { said.push("not for all"); return node(); };
    c._imageBox = c._avatars = c._badge = c._details = c._cookedButton = c._button = node; c._draggable = () => {}; c._dayName = () => ["", ""];
    c._vl = [{ kind: "allergy", value: "Kiwi" }];
    c._rcache = { 7: { id: 7, title: "Bowl", ingredients: ["Für den Salat:", "2 Kiwis", "1 Apfel"], steps: [] } };
    const marked = []; const mark = c._zMark.bind(c);
    c._zMark = (li, z) => { mark(li, z); marked.push([z, c._myHits(z)]); };
    const g = { id: 1, recipe_id: 7, title: "Bowl", fits_not: bad, votes: [], for_it: [], must: [], against: [] };
    const t = { date: "2026-12-24", status: "listed", winner: 1, suggestions: [g], courses: [], missing: [] };
    c._day(t, false); const day = said.length;
    c._detailColumn(t); await new Promise((r) => setTimeout(r, 0));
    out[bad] = [day, said.length, marked];
  }
  console.log(JSON.stringify(out));
})();
"""


@unittest.skipUnless(NODE, "node is missing")
class Plan(unittest.TestCase):
    def test_the_top_of_the_day_and_the_ingredients(self):
        marked = [["Für den Salat:", None], ["2 Kiwis", "allergy"], ["1 Apfel", None]]
        self.assertEqual(run(DAY), {"true": [1, 2, marked], "false": [0, 0, marked]})


class NamedOnlyInAStep(unittest.TestCase):
    def test_a_food_with_an_amount_that_no_ingredient_holds(self):
        listed = ["500 g Mehl", "2 EL Zucker", "1 l Wasser"]
        for step, missing in (("Dann 200 g Erdbeeren unterheben.", True), ("Dann 200 g Mehl unterheben.", False),
                              ("1 EL Zucker und 100 ml Kochwasser dazu.", False), ("In 2 cm Stücke schneiden.", False),
                              ("Auf 180 g Gewicht bringen.", False), ("Mit Erdbeeren servieren.", False)):
            self.assertEqual(recipe_text._unlisted(["Alles verrühren.", step], listed), missing, step)


if __name__ == "__main__":
    unittest.main()
