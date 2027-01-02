# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The week plan says at the top of a day that its dish is not for everyone, and marks my own allergies among the ingredients."""
import datetime as dt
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

    def test_the_top_of_the_day_names_each_warning_of_its_dishes(self):
        js = """const c = card({ _el: (_tag, _class, text) => ({ textContent: text, setAttribute() {} }) });
          const top = (...x) => c._dayWarning(...x).map((w) => w.textContent);
          const unknown = { allergy_unknown: true };
          console.log(JSON.stringify([top({}, unknown), top({ courses: [{}, unknown] }, {}), top({}, unknown, true),
            top({ courses: [unknown, { read_partly: true }] }, { fits_not: true }), top({ courses: [{}] }, {})]));"""
        dish, dessert, sign, every, none = run(js)
        self.assertEqual((len(dish), dessert, sign, none), (1, dish, ["⚠"], []))
        self.assertEqual((len(every), every[1]), (3, dish[0]))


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
        with mock.patch("preferences.planning_entries", return_value=[]):            # no allergies: nothing is said
            day = plan.overview(days=1, who=a)["days"][0]
        self.assertEqual([c["kind"] for c in day["courses"] if "fits_not" not in c], ["starter", "side", "dessert"])


VOTE = r"""
globalThis.document = { addEventListener() {} };
const node = (tag, cls, text) => ({ cls: cls || "", text: text || "", children: [], style: {},
  classList: { add() {} }, append(...x) { this.children.push(...x); }, drawn: 0,
  replaceChildren(...x) { this.children = x; this.drawn++; }, addEventListener() {},
  setAttribute(name, value) { this[name] = value; },
  get textContent() { return this.text + this.children.map((x) => x.textContent).join(""); },
  set textContent(text) { this.text = text; this.children = []; } });
const all = (n) => [n, ...n.children.flatMap(all)];
const dish = (id, marks) => ({ suggestion_id: id, recipe_id: 7, title: "Bowl", date: "x", for_it: [], ...marks });
const asked = [];
const open = (...cards) => {
  const frame = Object.assign(node(), { isConnected: true });
  const c = card({ _el: node, _window: () => frame, _before: (n) => n, _dayName: () => ["", ""],
    _imageBox: () => node(), _button: (text, press) => Object.assign(node("button", "", text), { press }),
    _h: { user: { name: "Anna" } }, _api: async (path) => { asked.push(path.split("&shown=")[1]); return c.answer; } });
  Object.defineProperty(c, "shadowRoot", { value: { querySelector: () => null } });
  c._f_swipe({ cards });
  return [Object.assign(c, { frame }), () => all(frame).filter((n) => n.cls === "warning").map((n) => n.text),
    () => all(frame).find((n) => n.text === "Later").press()];
};
"""


class VotingWindow(unittest.TestCase):
    @unittest.skipUnless(NODE, "node is missing")
    def test_it_says_what_the_plan_says(self):
        fits = "⚠ not suitable for everyone (allergy)"
        partly = "⚠ The ingredients were not read completely – please compare them with the original."
        unknown = "⚠ Allergies cannot be fully checked right now – please check the ingredients yourself."
        shown = run(VOTE + """
          const marks = [{}, { fits_not: false }, { fits_not: true }, { read_partly: true },
            { allergy_unknown: true, read_partly: true }];
          console.log(JSON.stringify(marks.map((m) => open(dish(1, m))[1]())));""")
        self.assertEqual(shown, [[], [], [fits], [partly], [unknown, partly]])

    @unittest.skipUnless(NODE, "node is missing")
    def test_an_open_window_follows_a_newer_answer(self):
        """An allergy entered or a recipe compared meanwhile: for the dish shown and for those still to come."""
        shown = run(VOTE + """(async () => {
          const [c, warnings, later] = open(dish(1, { read_partly: true }), dish(2), dish(3, { fits_not: true }));
          const out = [warnings()];
          // the second no longer waits for a vote, the third is gone
          c.answer = { cards: [dish(1, { fits_not: true })],
            others: [{ suggestion_id: 2, recipe_id: 7, fits_not: true }] };
          await c._votesLoad(); out.push(warnings(), c._votes.length);
          for (let n = 0; n < 3; n++) { later(); out.push(warnings()); }
          await c._votesLoad(); out.push(warnings());                                  // nothing left to warn about
          const [old, still] = open(dish(4, { fits_not: true }));
          old.answer = { cards: [] }; await old._votesLoad(); out.push(still());       // an older server
          // withdrawn, and its number given to another dish: the one shown keeps its warning, and nobody checks it now
          old.answer = { cards: [dish(4, { recipe_id: 8 })], others: [] }; await old._votesLoad(); out.push(still());
          old.frame.isConnected = false; await old._votesLoad();                       // closed: asks for no dish
          console.log(JSON.stringify([...out, asked]));
        })();""")
        fits = "⚠ not suitable for everyone (allergy)"
        partly = "⚠ The ingredients were not read completely – please compare them with the original."
        unknown = "⚠ Allergies cannot be fully checked right now – please check the ingredients yourself."
        self.assertEqual(shown, [[partly], [fits], 1, [fits], [fits, unknown], [], [], [fits], [fits, unknown],
                                 ["1,2,3", None, "4", "4", None]])

    @unittest.skipUnless(NODE, "node is missing")
    def test_a_screen_reader_says_a_new_warning_once(self):
        """The focus stays on the buttons, so a warning that comes while the window is open has to be said."""
        said = run(VOTE + """(async () => {
          const [c] = open(dish(1, {}));
          const box = all(c.frame).find((n) => n.cls === "w-warnings"), out = [box.role, box.drawn];
          for (const fits_not of [false, true, true, false]) {
            c.answer = { cards: [dish(1, { fits_not })] }; await c._votesLoad(); out.push(box.drawn);
          }
          console.log(JSON.stringify(out));
        })();""")
        self.assertEqual(said, ["status", 0, 0, 1, 1, 2])

    def test_every_dish_a_window_can_hold_is_looked_up(self):
        """As many as there can be from the first to the last day of a vote: one left out would count as not checked."""
        db.reconnect(":memory:")
        voter = os.environ["FOOODIE_VOTERS"].split(",")[1]
        recipe = db.save_recipe({"title": "Salat", "ingredients": ["1 Gurke"], "steps": []})
        most = (plan.MAX_DAYS + 1) * plan.SUGGESTIONS_MAX
        row = "INSERT INTO suggestions (date, recipe_id, author, ts) VALUES ('2026-12-24', ?, ?, 1)"
        held = [db.run(row, recipe, voter) for _ in range(most + 1)]
        others = plan.vote_cards(voter, ",".join(map(str, held)))["others"]
        self.assertEqual([v["suggestion_id"] for v in others], held[:most])

    def test_a_recipe_gone_while_the_dishes_are_put_together(self):
        # deleted or merged after the dishes were read: this one cannot be checked, the others are, and no request fails
        db.reconnect(":memory:")
        cook, voter = os.environ["FOOODIE_VOTERS"].split(",")[:2]
        gone, eggs = (db.save_recipe({"title": title, "ingredients": ["2 Eier"], "steps": ["Kochen."]})
                      for title in ("Rührei", "Omelett"))
        for day, recipe in enumerate((gone, eggs), 1):
            plan.suggest(plan.iso(plan.today() + dt.timedelta(days=day)), recipe, cook)
        plan.poll_create(cook, plan.iso(plan.today()), 7)
        recipe_of = db.recipe
        with mock.patch("preferences.planning_entries", return_value=[(cook, "allergy", allergens.GROUPS["eggs"])]), \
                mock.patch.object(db, "recipe", lambda rid: None if rid == gone else recipe_of(rid)):
            cards = plan.vote_cards(voter)["cards"]
            days = plan.overview(days=3, who=voter)["days"]
        want = {gone: (True, None), eggs: (None, True)}
        for dishes in (cards, [v for day in days for v in day["suggestions"]]):
            self.assertEqual({v["recipe_id"]: (v.get("allergy_unknown"), v.get("fits_not")) for v in dishes}, want)

    def test_the_cards_have_the_marks_of_the_plan(self):
        db.reconnect(":memory:")
        cook, voter = os.environ["FOOODIE_VOTERS"].split(",")[:2]
        dishes = ({"title": "Rührei", "ingredients": ["2 Eier"]}, {"title": "Salat", "ingredients": ["1 Gurke"]},
                  {"title": "Suppe", "ingredients": ["1 Lauch"], "not_read": ["text"]})
        for day, dish in enumerate(dishes, 1):
            recipe = db.save_recipe({**dish, "steps": ["Kochen."]})
            plan.suggest(plan.iso(plan.today() + dt.timedelta(days=day)), recipe, cook)
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,'allergy','not readable',1.0)", cook)
        plan.poll_create(cook, plan.iso(plan.today()), 7)
        eggs = [(cook, "allergy", allergens.GROUPS["eggs"])]
        names = ("fits_not", "read_partly", "allergy_unknown")
        for entries, want in (
                ({"return_value": eggs}, [(True, None, None), (False, None, None), (False, True, None)]),
                ({"return_value": []}, [(None, None, None), (None, None, None), (None, True, None)]),
                ({"side_effect": OSError("no key")}, [(None, None, True), (None, None, True), (None, True, True)])):
            with self.subTest(entries), mock.patch("preferences.planning_entries", **entries):
                cards = plan.vote_cards(voter)["cards"]
                self.assertEqual([tuple(card.get(name) for name in names) for card in cards], want)
                shown = [s for day in plan.overview(days=5, who=voter)["days"] for s in day["suggestions"]]
                self.assertEqual([[card.get(name) for name in names[:2]] for card in cards],
                                 [[s.get(name) for name in names[:2]] for s in shown])
        self.assertEqual(plan.vote_cards("Kiosk"), {"cards": [], "others": []})

    def test_a_dish_an_open_window_still_shows(self):
        """Another one of its day was chosen: it no longer waits for a vote, but may still get one."""
        db.reconnect(":memory:")
        cook, voter = os.environ["FOOODIE_VOTERS"].split(",")[:2]
        eggs = [(cook, "allergy", allergens.GROUPS["eggs"])]
        recipes = [db.save_recipe({"title": title, "ingredients": [line], "steps": []})
                   for title, line in (("Rührei", "2 Eier"), ("Salat", "1 Gurke"))]
        ids = [plan.suggest(plan.iso(plan.today()), recipe, cook) for recipe in recipes]
        plan.poll_create(cook, plan.iso(plan.today()), 1)
        shown = ",".join(map(str, ids))
        with mock.patch("preferences.planning_entries", return_value=eggs):
            self.assertEqual(plan.vote_cards(voter, shown)["others"], [])
            plan.vote(ids[1], voter, "yes")
            votes = plan.vote_cards(voter, shown + ",,x,-1,²," + "9" * 30)
            self.assertEqual(votes["cards"], [])
            marks = {v["suggestion_id"]: v["fits_not"] for v in votes["others"]}
            self.assertEqual(marks, {ids[0]: True, ids[1]: False})
            self.assertEqual(plan.vote_cards(voter)["others"], [])
            self.assertEqual(plan.vote_cards("Kiosk", shown)["others"], [])
            db.run("DELETE FROM recipes WHERE id=?", recipes[0])               # deleted for good meanwhile
            self.assertEqual([v["suggestion_id"] for v in plan.vote_cards(voter, shown)["others"]], [ids[1]])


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
