# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The week plan says at the top of a day that its dish is not for everyone, and marks my own allergies among the ingredients."""
import json
import os
import unittest
from unittest import mock

import allergens
import db
import plan
import preferences
import recipe_text
from tests.test_card_startup import CARD, NODE, run

DAY = r"""
(async () => {
  const out = {};
  const node = () => ({ children: [], dataset: {}, classList: { add() {} }, append(...x) { this.children.push(...x); },
    replaceChildren(...x) { this.children = x; }, addEventListener() {}, setAttribute() {} });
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
    c._hero(t, false); const hero = said.length; c._day(t, false); const day = said.length - hero;
    c._detailColumn(t); await new Promise((r) => setTimeout(r, 0));
    out[bad] = [hero, day, said.length, marked];
    // a dessert counts, too, also on a day without a dish
    out[bad].push(c._dayWarning({ courses: [{ fits_not: bad }] }, null).length, c._dayWarning({ courses: [{ fits_not: false }] }, g, true).length);
    // … and on one whose suggestions are all rejected (CodeRabbit on #238): in the hero, the list and the details
    said.length = 0;
    const no = { date: "2026-12-24", status: "rejected", winner: null, suggestions: [g], missing: [],
                 courses: [{ kind: "dessert", title: "Eis", fits_not: bad }] };
    const views = [() => c._hero(no, false), () => c._day(no, false), () => c._detailColumn(no)];
    out[bad].push(views.map((draw) => { said.length = 0; draw(); return said.length; }));
  }
  console.log(JSON.stringify(out));
})();
"""


@unittest.skipUnless(NODE, "node is missing")
class Plan(unittest.TestCase):
    def test_accents_are_no_other_letters(self):
        """CodeRabbit on #238: “Açaí” was “aa”, too short to be entered; the page and the server read it alike."""
        words = ["Açaí", "Ac\u0327ai\u0301", "PLÁTANO", "Œuf", "Käse", "Gruß", "E-120", "Creme - fraîche", None]
        want = ["acai", "acai", "platano", "oeuf", "kase", "gruss", "e120", "creme fraiche", ""]
        self.assertEqual([preferences._norm(w) for w in words], want)
        words += ["Champiñón", "Jalapeños", "Maïs", "Möhren", "Äpfel", "Crème fraîche", "Plátano", "Mélasse"]
        self.assertEqual([preferences._stem(w) for w in words[-8:]],
                         ["champ", "jalape", "mais", "mohr", "apfe", "creme fraic", "plata", "melas"])
        self.assertEqual(run("const c = card({}); console.log(JSON.stringify(%s.map((w) => [c._myNorm(w), c._myStem(w)])));" % json.dumps(words)),
                         [[preferences._norm(w), preferences._stem(w)] for w in words])

    def test_the_top_of_the_day_and_the_ingredients(self):
        marked = [["Für den Salat:", None], ["2 Kiwis", "allergy"], ["1 Apfel", None]]
        self.assertEqual(run(DAY), {"true": [1, 1, 3, marked, 1, 1, [1, 1, 1]], "false": [0, 0, 0, marked, 0, 0, [0, 0, 0]]})


MORE = r"""
(async () => {
  const node = (tag, cls, text) => ({ text, children: [], dataset: {}, classList: { add() {} }, append(...x) { this.children.push(...x); },
    replaceChildren(...x) { this.children = x; }, addEventListener() {} });
  const out = [];
  for (const last of ["2 Kiwis", "1 Birne"]) {
    const c = card({ _plan: { voters: [], admins: [], days: [], hints: [] }, _c: { direct: true }, _wide: true, _el: node });
    c._imageBox = c._avatars = c._badge = c._details = c._cookedButton = c._button = () => node(); c._dayName = () => ["", ""];
    c._vl = [{ kind: "allergy", value: "Kiwi" }];
    c._rcache = { 7: { id: 7, title: "Bowl", ingredients: [...Array(14).fill("1 Apfel"), last], steps: [] } };
    const g = { id: 1, recipe_id: 7, title: "Bowl", votes: [], for_it: [], must: [], against: [] };
    const d = c._detailColumn({ date: "2026-12-24", status: "listed", winner: 1, suggestions: [g], courses: [], missing: [] });
    await new Promise((r) => setTimeout(r, 0));
    const all = (n) => [n.text, ...(n.children || []).flatMap(all)];
    out.push(all(d).filter((x) => String(x).includes("your allergy")).length);
  }
  console.log(JSON.stringify(out));
})();
"""


@unittest.skipUnless(NODE, "node is missing")
class More(unittest.TestCase):
    def test_an_allergy_among_the_ingredients_not_shown(self):
        self.assertEqual(run(MORE), [1, 0])


class Courses(unittest.TestCase):
    def test_a_starter_or_a_dessert_is_looked_at_too(self):
        db.reconnect(":memory:")
        a = os.environ["FOOODIE_VOTERS"].split(",")[0]
        rid = db.save_recipe({"title": "Rührei", "servings": 2, "ingredients": ["2 Eier"], "steps": ["Braten."]})
        plan.course_add(plan.iso(plan.today()), "starter", a, text="Apfelmus")
        plan.course_add(plan.iso(plan.today()), "side", a, recipe_id=rid)
        plan.course_add(plan.iso(plan.today()), "dessert", a, text="Eierlikör")
        with mock.patch("preferences.planning_entries", return_value=[(a, "allergy", allergens.GROUPS["eggs"])]):
            day = plan.overview(days=1, who=a)["days"][0]
        self.assertEqual([(c["kind"], c["fits_not"]) for c in day["courses"]], [("starter", False), ("side", True), ("dessert", True)])


class Heading(unittest.TestCase):
    def test_a_heading_names_what_is_made(self):
        entries = [("Anna", "allergy", allergens.GROUPS["eggs"]), ("Ben", "allergy", allergens.GROUPS["peanuts"])]
        for line, who in (("## Für den Kuchen", set()), ("1 Kuchen", {"Anna"}), ("## Für die Erdnusssoße", {"Ben"})):
            self.assertEqual(preferences.hits({"ingredients": [line, "200 g Reismehl"]}, entries)["allergy"], who, line)
            named = preferences._line_names(line, line.startswith("#"), [entries[0][2], entries[1][2]])
            self.assertEqual(named, bool(who), line)

    def test_with_nothing_below_it_counts_as_an_ingredient(self):
        entries = [("Anna", "allergy", allergens.GROUPS["eggs"])]
        for lines in (["1 Zucchini", "## Schnitzel"], ["## Schnitzel", "## Salat", "1 Zucchini"], ["## Schnitzel"]):
            self.assertEqual(preferences.hits({"ingredients": lines}, entries)["allergy"], {"Anna"}, lines)
            shown = {"ingredients": lines, "view_origin": [], "view_info": [], "view_steps": [], "view_tips": []}
            places = preferences._places(shown, [], [entries[0][2]], False)
            self.assertEqual(places["ingredients"], [lines.index("## Schnitzel")])

    def test_what_is_made_is_no_ingredient_with_another_heading_below_it(self):
        entries = [("Anna", "allergy", allergens.GROUPS["eggs"])]
        for lines, who in ((["## Für den Kuchen", "## Trockene Zutaten", "200 g Reismehl"], set()),
                           (["200 g Reismehl", "## Für den Kuchen", "## Trockene Zutaten"], {"Anna"}),
                           (["## Für den Kuchen mit Eiern", "## Trockene Zutaten", "200 g Reismehl"], {"Anna"}),
                           (["## Kuchen", "## Trockene Zutaten", "200 g Reismehl"], {"Anna"}),
                           (["## Kuchen", " ", "## Trockene Zutaten", "200 g Reismehl"], {"Anna"}),
                           (["## For serving cake", "## Trockene Zutaten", "200 g Reismehl"], {"Anna"}),
                           (["## Para servir: tarta", "## Trockene Zutaten", "200 g Reismehl"], {"Anna"}),
                           (["## For the cake", "", "## Trockene Zutaten", "200 g Reismehl"], set())):
            self.assertEqual(preferences.hits({"ingredients": lines}, entries)["allergy"], who, lines)


# (allergen, a step?, text, warned about)
CUT = (("celery", True, "Add enough vegetable stock up to 2 cm above the rice.", True), ("celery", True, "Top the beef stock up with water.", True),
       ("celery", True, "Stock up on lentils.", False), ("gluten", False, "2 fish cake pan-fried", True),
       ("eggs", False, "2 crab cake pan-sautéed", True), ("gluten", True, "Have a paella pan ready.", False),
       ("gluten", False, "1 cake pan", False), ("milk", False, "2 cake pans", False), ("gluten", True, "Grease a cake pan with oil.", False),
       ("milk", False, "100 g parmezaan", True), ("milk", True, "Parmezaan raspen met de kaasrasp.", True), ("milk", True, "Rasp met een kaasrasp.", False))


class AWordCutOutTooMuch(unittest.TestCase):
    def test_the_end_of_another_food_stays(self):
        for key, step, text, warned in CUT:
            g = allergens.GROUPS[key]
            self.assertEqual((g.in_step if step else g.hits)(text), warned, text)

    @unittest.skipUnless(NODE, "node is missing")
    def test_the_card_says_the_same(self):
        asked = [[allergens.GROUPS[key].spec(), text, step] for key, step, text, _warned in CUT]
        with open(CARD, encoding="utf-8") as f:
            card = f.read()
        code = card[card.index("const fooodieFold = "):card.index("AppleFooodieCard.prototype._f_welcome")]
        code += "console.log(JSON.stringify(%s.map(([m, text, step]) => fooodieAllergenHit({ match: m }, text, step))));" % json.dumps(asked)
        self.assertEqual(run(code), [warned for *_x, warned in CUT])


class NamedOnlyInAStep(unittest.TestCase):
    def test_a_food_with_an_amount_that_no_ingredient_holds(self):
        listed = ["500 g Mehl", "2 EL Zucker", "1 l Wasser"]
        for step, missing in (("Dann 200 g Erdbeeren unterheben.", True), ("Dann 200 g Mehl unterheben.", False),
                              ("1 EL Zucker und 100 ml Kochwasser dazu.", False), ("In 2 cm Stücke schneiden.", False),
                              ("Auf 180 g Gewicht bringen.", False), ("Mit Erdbeeren servieren.", False), ("200 g frische Erdbeeren unterheben.", True),
                              ("Add 2 cups water.", False), ("Ajouter 50 cl eau.", False), ("Voeg 500 ml water toe.", False)):
            self.assertEqual(recipe_text._unlisted(["Alles verrühren.", step], listed), missing, step)
        for step, line in (("Mit 2 EL Zitronensaft", "1 Zitrone"), ("Mit 200 g Tomaten", "400 g Kirschtomaten"), ("500 ml Brühe dazu", "500 ml Gemüsebrühe"),
                           ("200 g Reis", "200 g Basmatireis"), ("1 EL Stärke", "1 EL Speisestärke"), ("1 TL Paprika", "1 TL Paprikapulver"),
                           ("Mit 200 g Tomaten und Zwiebeln", "400 g Tomaten"), ("200 g Karotten raspeln", "2 Möhren")):
            self.assertFalse(recipe_text._unlisted([step], [line]), step)
        for step, line in (("Mit 200 g Erdbeeren mischen", "200 g Erbsen"), ("2 EL Schnittlauch", "1 Bund Petersilie"), ("100 ml Saft", "100 ml Weißwein")):
            self.assertTrue(recipe_text._unlisted([step], [line]), step)


if __name__ == "__main__":
    unittest.main()
