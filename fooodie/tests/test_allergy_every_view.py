# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""An allergy of anyone in the family is marked in every view that shows a recipe – recipe, cooking mode, the day on a
kitchen tablet, TV –, without a name on shared devices; what cannot be checked is said."""
import json
import os
import sqlite3
import tempfile
import unittest
from unittest import mock

import api
import db
import i18n
import plan
import preferences
from tests.test_card_cook_reconnect import PAGE
from tests.test_card_startup import NODE, run

SHOWN = {"ingredients": [], "steps": [], "info": [], "more": False, "unknown": False, "checked": True}


class Server(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        key = mock.patch.object(preferences, "KEY", os.path.join(folder.name, "v.key"))
        key.start()
        self.addCleanup(key.stop)
        db.run("DELETE FROM preferences")
        self.addCleanup(db.run, "DELETE FROM preferences")

    def recipe(self, ingredients, steps, **more):
        rid = db.save_recipe({"title": "Quibbelpfanne", "ingredients": ingredients, "steps": steps, **more})
        self.addCleanup(db.run, "DELETE FROM recipes WHERE id=?", rid)
        return rid

    def marks(self, rid, who=None):
        r = api._recipe_shown(db.recipe(rid), who)
        return r, {k: v for k, v in r["allergy"].items() if k != "state"}

    def test_the_places_and_nothing_else(self):
        rid = self.recipe(["## Für den Teig", "200 ml Milch", "1 Apfel", "2 Kiwis"],
                          ["Milch erwärmen.", "Apfel schneiden.", "TIPP: Mit Kiwi belegen.", "Backen. Info: Schmeckt auch mit Erdnüssen."])
        self.assertEqual(self.marks(rid)[1], {**SHOWN, "checked": False})          # nobody has an allergy
        preferences.enter("Quibbelanna", "allergy", "Kiwi")
        preferences.enter("Quibbelbert", "allergy", "Milch")
        preferences.enter("Quibbelbert", "allergy", "Erdnüsse")
        preferences.enter("Quibbelbert", "dislike", "Apfel")
        r, a = self.marks(rid)
        self.assertEqual(a["ingredients"], [1, 3])                                 # (what someone only dislikes is nobody's business)
        for i, s in enumerate(r["view_steps"]):
            self.assertEqual(i in a["steps"], "Milch" in s or any("Kiwi" in t for t in r["view_tips"][i]), s)
        self.assertEqual([i for i, s in enumerate(r["view_info"]) if "Erdnüssen" in s], a["info"])
        self.assertTrue(a["steps"] and a["info"])
        self.assertEqual((a["more"], a["unknown"], a["checked"]), (False, False, True))
        said = json.dumps(r["allergy"], ensure_ascii=False)
        for secret in ("Quibbel", "Kiwi", "Milch", "Erdn", "Apfel", "dislike"):    # neither who nor what
            self.assertNotIn(secret, said)

    def test_it_agrees_with_the_plan(self):
        preferences.enter("Quibbelanna", "allergy", "Eier")
        preferences.enter("Quibbelanna", "allergy", "Topfen")
        for ingredients, steps in ((["2 Eier"], ["Rühren."]), (["1 Eimer Wasser"], ["In den Töpfen kochen."]), (["Mehl"], ["Ei trennen."]),
                                   (["250 g Topfen"], []), (["## Für die Eiercreme", "Zucker"], ["Rühren."]), (["Reis"], [])):
            rid = self.recipe(ingredients, steps)
            a = self.marks(rid)[1]
            with self.subTest(ingredients=ingredients, steps=steps):
                self.assertEqual(bool(a["ingredients"] or a["steps"] or a["info"] or a["more"]),
                                 bool(preferences.hits(db.recipe(rid))["allergy"]))

    def test_found_without_a_place_is_said_for_the_dish(self):
        preferences.enter("Quibbelanna", "allergy", "Kiwi")
        rid = self.recipe(["1 Apfel"], ["Schneiden."])
        with mock.patch.object(preferences, "hits", return_value={"allergy": {""}, "dislike": set()}):
            self.assertEqual(self.marks(rid)[1], {**SHOWN, "more": True})

    def test_a_step_shown_in_parts(self):
        """Found only in the whole step: each of its parts is marked."""
        preferences.enter("Quibbelanna", "allergy", "Kiwi")
        r = {"ingredients": ["1 Apfel"], "steps": ["Rühren.", "Ki|wi schneiden."], "view_steps": ["Rühren.", "Ki", "wi schneiden."],
             "view_origin": [0, 1, 1], "view_tips": [[], [], []], "view_info": []}
        with mock.patch.object(preferences.allergens, "word_in_food", side_effect=lambda _m, text, _full: "Ki|wi" in text), \
                mock.patch.object(preferences, "_step_text", side_effect=lambda s: s):
            self.assertEqual(preferences.marks(r)["steps"], [1, 2])

    def test_what_cannot_be_checked_is_said(self):
        rid = self.recipe(["2 Kiwis", "200 ml Milch"], ["Rühren."])
        preferences.enter("Quibbelanna", "allergy", "Kiwi")
        preferences.enter("Quibbelbert", "allergy", "Milch")
        db.run("UPDATE preferences SET value='v2g:broken' WHERE who='Quibbelbert'")
        self.assertEqual(self.marks(rid)[1], {**SHOWN, "ingredients": [0], "unknown": True})      # what can be read still counts
        for name, error in (("_snapshot", OSError("no key")), ("_tables", sqlite3.OperationalError("locked"))):
            r = self.marks(rid)[0]
            with self.subTest(name), mock.patch.object(preferences, name, side_effect=error):
                a = preferences.marks(r)
            a.pop("state")
            self.assertEqual(a, {**SHOWN, "unknown": True})
        with mock.patch.object(preferences, "marks", side_effect=RuntimeError("odd")), mock.patch("traceback.print_exc"):
            self.assertEqual(api._recipe_shown(db.recipe(rid), None)["allergy"], {"unknown": True})

    def test_found_once_for_the_same_recipe_and_list(self):
        rid = self.recipe(["2 Kiwis", "200 ml Milch"], ["Rühren."])
        preferences.enter("Quibbelanna", "allergy", "Kiwi")
        first = self.marks(rid)[1]
        with mock.patch.object(preferences, "_places", side_effect=AssertionError("asked again")):
            self.assertEqual(self.marks(rid)[1], first)
        preferences.enter("Quibbelbert", "allergy", "Milch")                       # another list: looked at again
        self.assertEqual(self.marks(rid)[1]["ingredients"], [0, 1])

    def test_devices_in_different_languages(self):
        """“Bosui” is a spring onion in Dutch only: what a German device was told is no answer for a Dutch one."""
        rid = self.recipe(["4 bosuitjes"], [])
        preferences.enter("Quibbelanna", "allergy", "Lenteui")
        found = []
        for language in ("de", "nl", "de"):
            with i18n.temporarily(language):
                found.append(self.marks(rid)[1]["ingredients"])
        self.assertEqual(found, [[], [0], []])

    def test_what_was_missed_during_a_disturbance_is_not_kept(self):
        """One entry stays unreadable: “not everything” before and after, but not the same marks."""
        rid = self.recipe(["2 Kiwis"], [])
        preferences.enter("Quibbelanna", "allergy", "Kiwi")
        preferences.enter("Quibbelbert", "allergy", "Milch")
        db.run("UPDATE preferences SET value='v2g:broken' WHERE who='Quibbelbert'")
        with mock.patch.object(preferences, "_snapshot", side_effect=OSError("no key")):
            self.assertEqual(self.marks(rid)[1], {**SHOWN, "unknown": True})
        self.assertEqual(self.marks(rid)[1], {**SHOWN, "ingredients": [0], "unknown": True})

    def test_an_entry_made_while_the_marks_are_looked_for(self):
        """These marks belong to the state with that entry: not kept for the one before, which is back at once."""
        shown = self.marks(self.recipe(["2 Kiwis", "200 ml Milch"], []))[0]
        preferences.enter("Quibbelanna", "allergy", "Kiwi")
        read = preferences._allergies

        def meanwhile():
            preferences.enter("Quibbelbert", "allergy", "Milch")
            found = read()
            db.run("DELETE FROM preferences WHERE who='Quibbelbert'")
            return found
        with mock.patch.object(preferences, "_allergies", side_effect=meanwhile):
            during = preferences.marks(shown)
        self.assertEqual(during["ingredients"], [0, 1])
        self.assertNotEqual(during["state"], preferences.state())                 # so the card asks again
        self.assertEqual(preferences.marks(shown)["ingredients"], [0])

    def test_an_entry_away_while_the_marks_are_looked_for(self):
        """The other way round a warning would be missing. Back is the very same row, with its id: the worst case."""
        shown = self.marks(self.recipe(["2 Kiwis"], []))[0]
        preferences.enter("Quibbelanna", "allergy", "Kiwi")
        entry, read = db.one("SELECT id, who, kind, value, ts FROM preferences"), preferences._allergies

        def meanwhile():
            db.run("DELETE FROM preferences")
            found = read()
            db.run("INSERT INTO preferences (id, who, kind, value, ts) VALUES (?,?,?,?,?)", *entry.values())
            return found
        with mock.patch.object(preferences, "_allergies", side_effect=meanwhile):
            during = preferences.marks(shown)
        self.assertEqual(during["ingredients"], [])
        self.assertNotEqual(during["state"], preferences.state())
        self.assertEqual(preferences.marks(shown)["ingredients"], [0])

    def test_an_entry_made_while_the_plan_is_checked(self):
        """The plan was checked without it, so it does not carry the state with it."""
        read = plan.allergy_entries

        def meanwhile():
            found = read()
            preferences.enter("Quibbelanna", "allergy", "Kiwi")
            return found
        with mock.patch.object(plan, "allergy_entries", side_effect=meanwhile):
            self.assertNotEqual(plan.overview(days=1)["allergies"], preferences.state())
        self.assertEqual(plan.overview(days=1)["allergies"], preferences.state())

    def test_other_entries_readable_than_before(self):
        """As many could be read as the last time, but not the same ones."""
        rid = self.recipe(["2 Kiwis", "200 ml Milch"], [])
        seen = []
        for entry in ("Kiwi", "Milch"):
            with mock.patch.object(preferences, "_allergies", return_value=(preferences._matchers(entry), False, "")):
                seen.append(self.marks(rid)[1]["ingredients"])
        self.assertEqual(seen, [[0], [1]])

    def test_the_preview_of_an_import_has_the_marks(self):
        rid = self.recipe(["2 Kiwis"], ["Rühren."])
        preferences.enter("Quibbelanna", "allergy", "Kiwi")
        jid = db.run("INSERT INTO imports (url, who, status, ts, auto, recipe_id) VALUES (?,?,?,?,?,?)", "https://a", "Quibbelanna", "done", 1.0, 0, rid)
        self.addCleanup(db.run, "DELETE FROM imports WHERE id=?", jid)
        def asked():
            return api.route(api.Caller(safe_who="Quibbelanna"), "GET", "/import/%d" % jid, {}, {})["recipe"]
        self.assertEqual(asked()["allergy"]["ingredients"], [0])
        db.run("DELETE FROM recipes WHERE id=?", rid)
        self.assertIsNone(asked())

    def test_steps_too_long_to_be_read(self):
        rid = self.recipe(["2 Kiwis"], ["Rühren und warten.", "Kochen."])
        with mock.patch.object(preferences, "CHECK_MAX", 10):
            self.assertFalse(self.marks(rid)[1]["unknown"])                        # nobody has an allergy
            preferences.enter("Quibbelanna", "allergy", "Kiwi")
            self.assertEqual(self.marks(rid)[1], {**SHOWN, "ingredients": [0], "unknown": True})

    def test_marks_of_an_older_list_are_known(self):
        rid = self.recipe(["2 Kiwis"], [])
        before = plan.overview(days=1)["allergies"]
        preferences.enter("Quibbelanna", "allergy", "Kiwi")
        now = plan.overview(days=1)["allergies"]
        self.assertNotEqual(before, now)
        self.assertEqual(api._recipe_shown(db.recipe(rid), None)["allergy"]["state"], now)
        with mock.patch.object(preferences, "_tables", side_effect=sqlite3.OperationalError("locked")):
            self.assertEqual(preferences.state(), "")


VIEWS = PAGE + r"""
const recipe7 = (allergy) => ({ id: 7, title: "Dal", ingredients: ["## Nusssoße", "1 Zwiebel", "2 Kiwis", ...Array(15).fill("1 Apfel"), "Senf"],
  steps: ["Rühren.", "Kiwi und Senf zugeben.", "Essen."], view_info: ["Info: mit Senf."], allergy });
const real = {};
for (const n of ["_zLi", "_recipeSteps", "_stepTips", "_notes"]) real[n] = Card.prototype[n];
// what a view says: [the marks, the warnings] (the space that keeps sign and word together read as an ordinary one)
const plain = (said) => said.map((texts) => texts.map((text) => text.replaceAll("\u00a0", " ")));
const said7 = (box) => { const all = box.all(), marks = all.filter((x) => x.className.split(" ").includes("brand"));
  return plain([marks.map((x) =>
  (x.parent.tagName === "li" || /^c-text|step-info/.test(x.parent.className) ? x.parent.textContent : "rest") + x.textContent),
  all.filter((x) => x.className === "warning").map((x) => x.textContent)]); };
const views = async (allergy, mine) => {
  const r = recipe7(allergy), res = {};
  const plan = { voters: [], admins: [], hints: [], allergies: "now", days: [{ date: "2026-12-26", status: "listed", winner: 1, courses: [], missing: [],
    suggestions: [{ id: 1, recipe_id: 7, title: "Dal", votes: [], for_it: [], must: [], against: [] }] }] };
  const stub = () => el("span"), o = { ...real, _c: { size: "calendar", direct: mine ? "http://app" : undefined }, _plan: plan, _round: { recipe_id: 7 },
    _imageBox: stub, _avatars: stub, _details: stub, _cookedButton: stub, _dayName: () => ["", ""], _statusChip: () => null, _statusText: () => "",
    _rating: () => null, _classification: stub, _filterTags: stub, _imageField: stub, _show() {},
    _api: async (p) => (p === "preferences" ? { owned: mine } : p === "recipe/7" ? r : {}) };
  const c = make("views", o); dash.append(c); await settle();
  const fresh = () => { c._vl = undefined; c._vlRead = null; c._rcache = {}; };
  fresh(); const dialog = el("div"); top.append(dialog); c._recipeView(dialog, r); await settle(); res.recipe = said7(dialog);
  fresh(); const day = c._detailColumn(plan.days[0]); await settle(); res.day = said7(day);
  fresh(); const tv = el("div"); c._tvView(tv); await settle(); res.tv = said7(tv);
  fresh(); await c._cooking_mode({ id: 7 }, "2026-12-26", null); await settle();
  const cook = () => said7(c.tree.querySelector(".cook"));
  res.cook = [cook()]; await tap(c, "Next"); res.cook.push(cook()); await tap(c, "Next"); res.cook.push(cook());
  await tap(c, "All ingredients"); res.all = cook(); c._cookCleanup();
  return res;
};
"""
OURS = {"ingredients": [0, 2, 18], "steps": [1], "info": [0], "checked": True, "state": "now"}
FITS_NOT = "⚠ not suitable for everyone (allergy)"
NOT_CHECKED = "⚠ Allergies cannot be fully checked right now – please check the ingredients yourself."


@unittest.skipUnless(NODE, "node not installed")
class EveryView(unittest.TestCase):
    maxDiff = None

    def views(self, allergy, mine=None):
        return run(VIEWS + "console.log(JSON.stringify(await views(%s, %s)));" % (json.dumps(allergy), json.dumps(mine)))

    def test_a_shared_device(self):
        """The kitchen tablet and the TV: marked at the ingredient and the step, without a name and not as “your”."""
        lines, step, info = ["Nusssoße ⚠ allergy", "2 Kiwis ⚠ allergy"], "Kiwi und Senf zugeben. ⚠ allergy", "Info: mit Senf. ⚠ allergy"
        self.assertEqual(self.views(OURS), {
            "recipe": [[*lines, "Senf ⚠ allergy", step, info], []],
            "day": [[*lines, "rest ⚠ allergy"], []],
            "tv": [lines, [FITS_NOT]],                                             # no steps there, and not every ingredient
            "cook": [[[], []], [[step], []], [[info], []]],
            "all": [[*lines, "Senf ⚠ allergy", info], []]})

    def test_my_own_device(self):
        """Mine is “your allergy”; what someone else in the family must not eat is marked, too."""
        r = self.views(OURS, [{"kind": "allergy", "value": "Kiwi"}])
        lines, step, info = ["Nusssoße ⚠ allergy", "2 Kiwis ⚠ your allergy"], "Kiwi und Senf zugeben. ⚠ your allergy", "Info: mit Senf. ⚠ allergy"
        self.assertEqual(r["recipe"], [[*lines, "Senf ⚠ allergy", step, info], []])
        self.assertEqual(r["day"], [[*lines, "rest ⚠ allergy"], []])
        self.assertEqual(r["cook"], [[[], []], [[step], []], [[info], []]])
        self.assertEqual(r["all"], [[*lines, "Senf ⚠ allergy", info], []])

    def test_not_checked_is_said_in_every_view(self):
        for allergy in ({"unknown": True}, None):                                  # None: an answer without the check
            r = self.views(allergy)
            for i, x in enumerate(r.pop("cook")):
                r["cook%d" % i] = x
            for name, said in r.items():
                with self.subTest(allergy=allergy, view=name):
                    self.assertEqual(said, [[], [NOT_CHECKED]])

    def test_found_without_a_place(self):
        r = self.views({"more": True, "checked": True, "state": "now"})
        for name in ("recipe", "day", "tv", "all"):
            self.assertEqual(r[name], [[], [FITS_NOT]], name)

    def test_found_and_not_fully_checked_are_both_said(self):
        r = self.views({**OURS, "unknown": True})
        self.assertEqual(r["tv"][1], [FITS_NOT, NOT_CHECKED])
        self.assertEqual(r["day"][1], [FITS_NOT, NOT_CHECKED])                     # no steps there either
        self.assertEqual(self.views({"more": True, "unknown": True})["recipe"][1], [FITS_NOT, NOT_CHECKED])

    def test_a_recipe_without_ingredients(self):
        r = run(VIEWS + """const c = make("day", { _recipeFresh: async () => ({ id: 7, ingredients: [], steps: ["Rühren."], allergy: { unknown: true } }),
            _imageBox: () => el("i"), _avatars: () => el("i"), _details: () => el("i"), _cookedButton: () => el("i"), _dayName: () => ["", ""],
            _statusChip: () => null, _statusText: () => "", _rating: () => null, _show() {}, _plan: { voters: [], hints: [] } });
          const d = c._detailColumn({ date: "2026-12-26", status: "listed", winner: 1, courses: [], missing: [],
            suggestions: [{ id: 1, recipe_id: 7, title: "Dal", votes: [], for_it: [], must: [], against: [] }] });
          await settle(); console.log(JSON.stringify(said7(d)));""")
        self.assertEqual(r, [[], [NOT_CHECKED]])

    def test_a_heading_with_my_own_allergy(self):
        r = self.views(OURS, [{"kind": "allergy", "value": "Nusssoße"}])
        self.assertEqual(r["recipe"][0][0], "Nusssoße ⚠ your allergy")

    def test_cooking_with_marks_that_could_not_be_read_anew(self):
        """Fooodie out of reach: the marks known so far, and that they may be old. The answer comes late: its marks."""
        r = run(VIEWS + """const old = recipe7(%s), seen = [];
          const c = make("a", { ...real, _api: async () => { throw new Error("no network"); } }); dash.append(c); await settle();
          await c._cooking_mode(old, "", null); await settle(); await tap(c, "Next"); seen.push(said7(c.tree.querySelector(".cook")));
          c._cookEnd(); let come; const wait = new Promise((ok) => { come = ok; });
          const d = make("b", { ...real, _api: (p) => (p === "recipe/7" ? wait : Promise.resolve({})) }); dash.append(d); await settle();
          d._cooking_mode(old, "", null, { began: now, step: 1, timers: [] }); await pass(5000); seen.push(said7(d.tree.querySelector(".cook")));
          come(recipe7({ ...old.allergy, steps: [], state: "new" })); await settle(); seen.push(said7(d.tree.querySelector(".cook")));
          console.log(JSON.stringify(seen));""" % json.dumps({**OURS, "state": "old"}))
        marked = [["Kiwi und Senf zugeben. ⚠ allergy"], [NOT_CHECKED]]
        self.assertEqual(r, [marked, marked, [[], []]])

    def follow(self, script):
        """An open recipe dialog and cooking mode at step 2. The script loads the plan (load) after an allergy was
        entered (entered); the answers of Fooodie come from “answer”: null = out of reach, a promise = later."""
        return run(VIEWS + """
          const seen = [], old = recipe7({ steps: [], ingredients: [], info: [], state: "now" }), asked = [];
          let answer = old, saved = {};
          const OURS = %s; dash.kids = [];
          const c = make("a", { ...real, _message() {}, _rating: () => null, _classification: () => el("i"),
            _filterTags: () => el("i"), _imageField: () => el("i"),
            _plan: { voters: [], admins: [], hints: [], allergies: "now" },
            _api: async (p) => { if (p !== "recipe/7") return saved; asked.push(p); const now = await answer;
              if (!now) throw new Error("no network"); return structuredClone(now); } });
          Object.defineProperty(c, "_may", { value: true }); dash.append(c); await settle();
          const dialog = el("div"); top.append(dialog); c._recipeView(dialog, old); await settle();
          await c._cooking_mode(old, "", null); await settle(); await tap(c, "Next");
          const cook = c.tree.querySelector(".cook");
          const load = async () => { for (const look of c._marksOpen) look(); await settle(); };
          const entered = (state) => { c._plan = { ...c._plan, allergies: state }; };
          const both = () => [said7(dialog), said7(cook)], field = (view) => view.querySelector(".notes textarea");
          const notes = (view) => view.querySelectorAll(".note-text").map((x) => x.textContent);
          const save = (view) => view.querySelectorAll("button").find((b) => b.textContent === "Save note").act();
          """ % json.dumps({**OURS, "state": "new"}) + script + """
          console.log(JSON.stringify(seen));""")

    MARKED = [[["Nusssoße ⚠ allergy", "2 Kiwis ⚠ allergy", "Senf ⚠ allergy", "Kiwi und Senf zugeben. ⚠ allergy",
                "Info: mit Senf. ⚠ allergy"], []], [["Kiwi und Senf zugeben. ⚠ allergy"], []]]

    def test_an_allergy_entered_while_a_recipe_is_open(self):
        r = self.follow("""
          field(cook).value = "less salt"; asked.length = 0;
          await load(); seen.push(asked.length);                             // nothing changed: nothing asked
          const step = dialog.querySelectorAll("li").find((x) => x.textContent.startsWith("Kiwi"));
          entered("new"); answer = recipe7(OURS); await load(); seen.push(both(), field(cook).value);
          seen.push(step.isConnected);                                       // not drawn anew: an open tip stays open
          answer = recipe7({ ...OURS, steps: [], state: "newer" }); entered("newer"); await load();
          seen.push(both()[1]);
          dialog.remove(); c._cookCleanup(); await load(); seen.push(c._marksOpen.size);""")
        self.assertEqual(r, [0, self.MARKED, "less salt", True, [[], []], 0])

    def test_an_allergy_entered_while_fooodie_cannot_be_asked(self):
        r = self.follow("""entered("new");
          for (answer of [null, { ...recipe7(OURS), steps: ["Backen."] }, recipe7(OURS)]) {
            await load(); seen.push(both()); }""")
        self.assertEqual(r[:2], [[[[], [NOT_CHECKED]]] * 2] * 2)       # not reached; the text is another one now
        self.assertEqual(r[2], self.MARKED)                            # and there again

    def test_a_note_being_saved_while_the_marks_come(self):
        r = self.follow("""let done; saved = new Promise((ok) => { done = ok; });
          for (const view of [dialog, cook]) { field(view).value = "more salt"; save(view); }
          entered("new"); answer = recipe7(OURS); await load(); done({ id: 1 }); await settle();
          seen.push(both(), notes(dialog), notes(cook));""")
        self.assertEqual(r, [self.MARKED, ["more salt"], ["more salt"]])

    def test_the_answer_asked_for_last_counts(self):
        r = self.follow("""let late; entered("half"); answer = new Promise((ok) => { late = ok; }); await load();
          entered("new"); answer = recipe7(OURS); await load();
          late(recipe7({ ...OURS, ingredients: [], steps: [], info: [], state: "half" })); await settle();
          seen.push(both());""")
        self.assertEqual(r, [self.MARKED])

    # the day view and the TV, drawn with the plan as _render does
    DRAWN = """const stub = () => el("span"), day = el("div"), tv = el("div"); top.append(day); top.append(tv);
          const days = [{ date: "2026-12-26", status: "listed", winner: 1, courses: [], missing: [], suggestions: [
            { id: 1, recipe_id: 7, title: "Dal", votes: [], for_it: [], must: [], against: [] }] }];
          Object.assign(c, { _plan: { ...c._plan, days }, _round: { recipe_id: 7 }, _imageBox: stub, _avatars: stub,
            _details: stub, _cookedButton: stub, _dayName: () => ["", ""], _statusChip: () => null,
            _statusText: () => "" });
          const draw = () => { day.append(c._detailColumn(days[0])); c._tvView(tv); return settle(); };
          """

    def test_the_day_and_the_tv_ask_again_after_a_disturbance(self):
        """Nothing else changes in the plan, so nothing is drawn anew: the marks come all the same."""
        r = self.follow(self.DRAWN + """dialog.remove(); c._cookCleanup(); entered("new"); answer = null; await draw();
          seen.push(said7(day), said7(tv)); asked.length = 0;
          answer = recipe7(OURS); await load(); seen.push(said7(day), said7(tv), asked.length);
          await load(); seen.push(asked.length);                             // all is well: nothing asked
          entered("newer");                                                  // and the recipe was changed elsewhere
          answer = { ...recipe7({ ...OURS, ingredients: [0], state: "newer" }), ingredients: ["1 Mango"] };
          await load(); seen.push(said7(day), said7(tv));
          day.replaceChildren(); tv.replaceChildren(); await load(); seen.push(c._marksOpen.size);""")
        found, doubt = ["Nusssoße ⚠ allergy", "2 Kiwis ⚠ allergy"], [[], [NOT_CHECKED]]
        self.assertEqual(r, [doubt, doubt, [[*found, "rest ⚠ allergy"], []], [found, [FITS_NOT]], 2, 2,
                             [["1 Mango ⚠ allergy"], []], [["1 Mango ⚠ allergy"], [FITS_NOT]], 0])

    def test_the_day_and_the_tv_ask_again_if_nothing_was_ever_read(self):
        r = self.follow(self.DRAWN + """dialog.remove(); c._cookCleanup(); c._rcache = {}; answer = null; await draw();
          const panel = tv.querySelector(".tv-recipe");
          seen.push(said7(day), said7(tv), panel.hidden); asked.length = 0;
          await load(); seen.push(asked.length);                             // still out of reach: once each
          answer = recipe7({ ...OURS, state: "now" }); await load(); seen.push(said7(day), said7(tv), panel.hidden);
          await load(); seen.push(asked.length);
          c._rcache = {}; answer = null; day.replaceChildren(); tv.replaceChildren(); await draw();
          day.replaceChildren(); tv.replaceChildren(); await load(); seen.push(c._marksOpen.size);""")
        found = ["Nusssoße ⚠ allergy", "2 Kiwis ⚠ allergy"]
        self.assertEqual(r, [[[], []], [[], []], True, 2,
                             [[*found, "rest ⚠ allergy"], []], [found, [FITS_NOT]], False, 4, 0])

    def test_the_keyboard_stays_where_it_was_when_the_marks_come(self):
        r = self.follow(self.DRAWN + """await draw(); const at = () => c.shadowRoot.activeElement;
          const button = () => day.querySelectorAll("button").find((b) => b.textContent === "View full recipe");
          const before = button(); before.focus(); entered("new"); answer = recipe7(OURS); await load();
          seen.push(at() === button(), at() !== before);
          field(dialog).focus(); entered("newer");
          answer = recipe7({ ...OURS, steps: [], state: "newer" }); await load();
          seen.push(at() === field(dialog));          // it was elsewhere: not drawn to the day""")
        self.assertEqual(r, [True, True, True])

    def test_an_allergy_entered_while_the_recipe_is_on_its_way(self):
        r = self.follow("""const before = loads.length, open = () => { const box = el("div"); top.append(box);
            c._recipeView(box, recipe7({ steps: [], ingredients: [], info: [], state: "now" })); return settle(); };
          await open(); seen.push(loads.length - before);
          entered("new"); await open(); seen.push(loads.length - before);
          entered("newer"); let come; answer = new Promise((ok) => { come = ok; });       // and while cooking begins
          c._cookCleanup(); c._cooking_mode(old, "", null); await settle(); come(old); await settle();
          seen.push(loads.length - before);""")
        self.assertEqual(r, [0, 1, 2])

    def test_out_of_reach_after_an_allergy_was_entered(self):
        """Every load that fails draws the day anew: that must not start the next one."""
        r = self.follow(self.DRAWN + """let plans = 0; dialog.remove(); c._cookCleanup(); entered("new");
          Object.assign(c, { _load: Card.prototype._load, _loadSoon: Card.prototype._loadSoon, _snapshot: () => null,
            _deviceConfirm: async () => {}, _searchSoon() {},
            _render() { day.replaceChildren(); tv.replaceChildren(); draw(); },
            _api: async (p) => { if (p === "recipe/7") return structuredClone(old);
              if (p.startsWith("plan?") && ++plans > 50) return new Promise(() => {});
              throw new Error("no network"); } });
          await c._load(); for (let k = 0; k < 9; k++) await settle(); seen.push(plans, !!c._error);""")
        self.assertEqual(r, [2, True])

    def test_a_recipe_changed_elsewhere_while_it_is_cooked(self):
        """The day behind cooking mode shows the new recipe; the text being cooked stays, so its marks are in doubt."""
        r = self.follow(self.DRAWN + """await draw(); entered("new");
          answer = { ...recipe7({ ...OURS, steps: [2] }), steps: ["Waschen.", ...old.steps] }; await load();
          await tap(c, "Next"); seen.push(said7(cook), said7(day)[1]);""")
        self.assertEqual(r, [[[], [NOT_CHECKED]], []])

    def test_an_allergy_entered_and_taken_back_at_once(self):
        """The answer to the entry comes when the plan is back at what the views show: it changes nothing."""
        r = self.follow("""let late; entered("new"); answer = new Promise((ok) => { late = ok; }); await load();
          entered("now"); await load(); late(recipe7(OURS)); await settle(); seen.push(both());""")
        self.assertEqual(r, [[[[], []], [[], []]]])

    def test_an_answer_of_another_state_than_the_plan(self):
        """Another allergy was entered meanwhile: the marks of the answer, and the doubt, until the plan is loaded."""
        r = self.follow("""entered("half"); answer = recipe7(OURS); await load(); seen.push(both());
          entered("new"); await load(); seen.push(both());""")
        self.assertEqual(r, [[[places, [NOT_CHECKED]] for places, _none in self.MARKED], self.MARKED])

    def test_the_first_answer_of_cooking_mode_comes_last(self):
        """Cooking goes on after a reload, Fooodie is slow: an allergy is entered before its first answer is there.
        The newer answer stays, also one that could not check everything."""
        r = self.follow("""for (const unknown of [false, true]) {
            c._cookEnd(); let late; entered("now"); answer = new Promise((ok) => { late = ok; });
            c._cooking_mode(old, "", null, { began: now, step: 1, timers: [] }); await pass(5000);
            const view = c.tree.querySelector(".cook");
            entered("new"); answer = recipe7({ ...OURS, unknown }); await load();
            seen.push(said7(view));
            late(recipe7({ steps: [], ingredients: [], info: [], state: "now" })); await settle();
            seen.push(said7(view)); }""")
        whole, part = self.MARKED[1], [self.MARKED[1][0], [NOT_CHECKED]]
        self.assertEqual(r, [whole, whole, part, part])

    def test_the_late_first_answer_and_the_plan_differ(self):
        """An allergy is entered before cooking mode opens, and only one of the two knows it: the marks of the answer,
        and the doubt, until the plan is loaded again."""
        r = self.follow("""for (const [plan, allergy] of [
              ["new", { steps: [], ingredients: [], info: [], state: "now" }], ["now", OURS]]) {
            c._cookEnd(); let late; entered("now"); answer = new Promise((ok) => { late = ok; });
            c._cooking_mode(old, "", null, { began: now, step: 1, timers: [] }); entered(plan); await pass(5000);
            late(recipe7(allergy)); await settle();
            const view = c.tree.querySelector(".cook"); seen.push(said7(view));
            entered("new"); answer = recipe7(OURS); await load(); seen.push(said7(view)); }""")
        whole = self.MARKED[1]
        self.assertEqual(r, [[[], [NOT_CHECKED]], whole, [whole[0], [NOT_CHECKED]], whole])

    def test_the_first_answer_is_newer_than_the_plan(self):
        """It came in time: its marks, and no doubt about them because the plan is not loaded anew yet."""
        r = self.follow("""c._cookEnd(); answer = recipe7(OURS); await c._cooking_mode(old, "", null); await settle();
          await tap(c, "Next"); seen.push(said7(c.tree.querySelector(".cook")));""")
        self.assertEqual(r, [self.MARKED[1]])

    def test_a_recipe_just_created(self):
        """Saving returns it without marks: said at once, and checked with the load of the plan that follows."""
        r = self.follow("""const fresh = recipe7(undefined), view = el("div"); top.append(view); c._cookEnd();
          delete fresh.allergy; c._rcache[7] = structuredClone(fresh);
          seen.push(!!c._cached(7));                                         // not kept for the plan
          c._recipeView(view, fresh); await settle(); seen.push(said7(view));
          answer = recipe7({ ...OURS, state: "now" }); await load(); seen.push(said7(view));""")
        self.assertEqual(r, [False, [[], [NOT_CHECKED]], self.MARKED[0]])

    def test_a_card_out_of_the_page_for_a_moment(self):
        r = self.follow("""dash.leave(c); dialog.remove(); entered("new"); answer = recipe7(OURS); await load();
          dash.append(c); top.append(dialog); await load(); seen.push(both());""")
        self.assertEqual(r, [self.MARKED])

    def test_the_lists_of_a_recipe_lie_beside_their_heading(self):
        """The style sheet finds them there (.i-head ~ ul, .i-head ~ ol)."""
        r = self.follow("""const beside = dialog.querySelector(".i-head").parent;
          seen.push(...["ul", "ol"].map((x) => dialog.querySelector(x).parent === beside));""")
        self.assertEqual(r, [True, True])

    def test_read_anew_or_as_it_was(self):
        r = run("""let fail = null; const c = card({ _rcache: { 1: { id: 1, allergy: { state: "old", ingredients: [0] } } },
            _api: async () => { if (fail) throw fail; return { id: 1, allergy: { state: "now", unknown: true } }; } });
          const out = []; fail = new Error("no network"); out.push(await c._recipeFresh(1));
          const read = async (id, status, own) => {
            fail = Object.assign(new Error("no"), { status, own });
            out.push(await c._recipeFresh(id).catch(() => "thrown")); };
          await read(1, 401, false); await read(1, 403, false); await read(2, 0); await read(1, 404, false);
          await read(1, 400, true); await read(1, 0);                     // gone, then no connection
          fail = null; await c._recipeFresh(1); out.push(!!c._cached(1)); c._rcacheAt[1] -= 61000; out.push(!!c._cached(1));   // not fully checked: a minute
          console.log(JSON.stringify(out));""")
        kept = {"id": 1, "allergy": {"state": "old", "ingredients": [0], "unknown": True}}
        # refused twice, never read; the 404 is Home Assistant's, still without its Fooodie; gone, and it stays gone
        self.assertEqual(r, [kept, "thrown", "thrown", "thrown", kept, "thrown", "thrown", True, False])

    def test_an_answer_that_is_no_recipe_replaces_nothing(self):
        r = run("""const c = card({ _rcache: { 1: { id: 1, allergy: { state: "old" } } } }), out = [];
          for (const answer of [null, "<html>Sign in</html>"]) {
            c._api = async () => answer;
            out.push((await c._recipeFresh(1)).allergy.unknown, c._rcache[1].id); }
          console.log(JSON.stringify(out));""")
        self.assertEqual(r, [True, 1, True, 1])

    def test_nothing_found(self):
        r = self.views({"ingredients": [], "steps": [], "info": [], "checked": True, "state": "now"})
        self.assertEqual([r["recipe"], r["day"], r["tv"], r["all"], *r["cook"]], [[[], []]] * 7)

    def test_a_recipe_kept_with_older_marks_is_read_again(self):
        r = run("""const c = card({ _plan: { allergies: "now" }, _rcache: { 1: { id: 1, allergy: { state: "now" } }, 2: { id: 2, allergy: { state: "old" } },
          3: { id: 3, allergy: { state: "now", unknown: true } }, 4: { id: 4 },
          6: { id: 6, allergy: { state: "old", unknown: true } } }, _rcacheAt: { 6: Date.now() } });
          console.log(JSON.stringify([1, 2, 3, 4, 5, 6].map((n) => !!c._cached(n))));""")
        self.assertEqual(r, [True, False, False, False, False, False])
