# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""A recipe an import could only read in part keeps its warning – in every view, on paper, in the PDF and from the voice
assistant – until a person says that they compared it with the original."""
import json
import os
import sqlite3
import tempfile
import unittest
from unittest import mock

import api
import assist
import db
import i18n
import plan
import preferences
import recipe_print
import server
from tests.test_allergy_every_view import OURS, VIEWS
from tests.test_card_startup import NODE, run
from tests.test_plan_more import A, Base, day_in
from tests.test_recipe_ids import old_database

NOTE = "⚠ The ingredients were not read completely – please compare them with the original."
SPOKEN = NOTE.removeprefix("⚠ ")
URL = "https://x.example/dal"
COLUMNS = ("read_partly", "compared_by", "compared_at")


class Case(Base):
    def setUp(self):
        super().setUp()
        self.me = api.Caller(sidebar_who=A, sidebar_id="x", admin=True)
        i18n.apply("en")
        self.addCleanup(i18n.apply, None)

    def post(self, rid, act, **data):
        if act == "compared":
            data.setdefault("ingredients", db.recipe(rid)["ingredients"])
        return api.route(self.me, "POST", "/recipe/%d/%s" % (rid, act), {}, data)

    def shown(self, rid):
        return api.route(self.me, "GET", "/recipe/%d" % rid, {}, {})

    def imported(self, not_read, auto=False, **more):
        """One import of the page -> the id of its recipe."""
        found = {"title": "Quibbeldal", "ingredients": ["200 g Linsen"], "steps": ["Kochen."], "image": None,
                 "source": URL, "hint": "x", "not_read": not_read, **more}
        jid = db.run("INSERT INTO imports (url, who, status, ts, auto) VALUES (?,?,'open',0,?)", URL, A, int(auto))
        with mock.patch("recipe_import.import_recipe", return_value=found), mock.patch("classify.trigger"), \
                mock.patch("filters.trigger"):
            api._import_job(jid, db.one("SELECT * FROM imports WHERE id=?", jid))
        return db.one("SELECT recipe_id FROM imports WHERE id=?", jid)["recipe_id"]

    def stored(self, rid):
        return tuple(db.one("SELECT read_partly, compared_by, compared_at FROM recipes WHERE id=?", rid).values())


class Kept(Case):
    def test_only_the_confirmation_takes_it_away(self):
        rid = self.imported(["pictures", "text"])
        self.assertEqual(self.stored(rid), ("text,pictures", None, None))                    # keys, no sentence
        self.post(rid, "accept", ingredients=["200 g Linsen", "1 Zwiebel"])
        self.post(rid, "edit", ingredients=["200 g Linsen"], steps=["Gut kochen."], title="Dal 2")
        shown = self.shown(rid)
        self.assertEqual((shown["allergy"]["read_partly"], shown["compared"]), (["text", "pictures"], None))
        with mock.patch("db.time.time", return_value=1000.0):
            confirmed = self.post(rid, "compared")
        self.assertEqual(confirmed["compared"], {"who": A, "ts": 1000.0})
        self.assertNotIn("read_partly", confirmed["allergy"])
        self.post(rid, "compared")                                                          # the first one stays
        self.post(rid, "edit", title="Dal 3")
        self.assertEqual(self.stored(rid), ("text,pictures", A, 1000.0))

    def test_a_recipe_read_completely_has_nothing_to_confirm(self):
        rid = self.imported([])
        self.assertIsNone(self.post(rid, "compared")["compared"])
        self.assertEqual(self.stored(rid), (None, None, None))

    def test_only_the_list_that_was_seen(self):
        """Edited on another device, or deleted, while the recipe was open: nobody has compared what is stored now."""
        rid = self.imported(["text"])
        seen = self.shown(rid)["ingredients"]
        self.post(rid, "edit", ingredients=["Wasser"])
        for sent in ({"ingredients": seen}, {"ingredients": None}):
            self.assertRaisesRegex(plan.Error, "changed in the meantime", self.post, rid, "compared", **sent)
        self.assertIsNone(db.compared(rid))
        self.assertFalse(db.compared_now(0, A, seen))

    def test_more_than_a_recipe_keeps(self):
        sauce, few, step = "1 EL Öl, " * 34 + "50 g Erdnüsse", ["1 Ei"], ["Kochen."]
        for lines, steps, cut in (([sauce], step, True), (["%d Eier" % i for i in range(1, 202)], step, True),
                                  (few, ["Schritt %d." % i for i in range(151)], True), (few, ["x" * 60_000], True),
                                  (few, step, False)):
            rid = self.imported([], ingredients=lines, steps=steps)
            self.assertEqual(db.recipe(rid)["read_partly"], ["length"] * cut)
        brand = ["1 tbsp Backin, " + "2 eggs, " * 34 + "1 tsp salt", "2 cups flour"]       # “baking powder” is longer
        self.assertLessEqual(len(brand[0]), 300)
        self.assertEqual(db.recipe(self.imported([], ingredients=brand))["read_partly"], ["length"])
        rid = self.imported(["text"], ingredients=[sauce])
        self.assertEqual(db.recipe(rid)["read_partly"], ["text", "length"])

    def test_deleted_right_after(self):
        rid = self.imported(["text"])
        gone = mock.Mock(side_effect=lambda r, *_x: db.run("DELETE FROM recipes WHERE id=?", r) is not None)
        with mock.patch.object(db, "compared_now", gone):
            self.assertRaisesRegex(plan.Error, "does not exist", self.post, rid, "compared")

    def test_saved_but_the_view_fails(self):
        rid = self.imported(["text"])
        with mock.patch.object(api, "_recipe_shown", side_effect=sqlite3.OperationalError("locked")):
            saved = self.post(rid, "edit", title="Dal")
        self.assertEqual(saved["allergy"], {"unknown": True, "read_partly": ["text"]})

    def test_who_only_looks_cannot_confirm(self):
        rid = self.imported(["text"])
        with mock.patch.object(plan, "check_who", side_effect=plan.Error("only look")), self.assertRaises(plan.Error):
            self.post(rid, "compared")
        with self.assertRaises(plan.Error):
            api.route(self.me, "GET", "/recipe/%d/compared" % rid, {}, {})
        self.assertIsNone(db.compared(rid))

    def test_imported_again(self):
        """Read in part again: the old confirmation is gone. Read completely: the warning stays until confirmed."""
        rid = self.imported(["pages"])
        self.post(rid, "compared")
        for not_read, want in ((["pictures"], ("pictures", None, None)), ([], ("pictures", None, None))):
            db.run("UPDATE recipes SET mealie_slug='dal', source=?, status='import_error' WHERE id=?", URL, rid)
            self.assertEqual(self.imported(not_read, auto=True), rid)
            self.assertEqual(self.stored(rid), want)

    def test_the_name_is_for_people_fooodie_knows(self):
        rid = self.imported(["text"])
        self.post(rid, "compared")
        self.assertIsNone(api._recipe_shown(db.recipe(rid), None)["compared"])
        self.assertFalse(set(COLUMNS[1:]) & set(db.recipe(rid)))
        self.assertNotIn(A, repr(api._recipe_document(rid, None)[0]))

    def test_put_together(self):
        """The ingredients of the recipe that stays count, and so does what is known about them."""
        for not_read, other, want in ((["text"], [], "text"), ([], ["text"], None)):
            keep, away = self.imported(not_read), self.imported(other)
            preferences.merge(keep, away)
            self.assertEqual(self.stored(keep), (want, None, None))


class Said(Case):
    def test_on_paper_and_in_the_pdf(self):
        rid = self.imported(["text"])
        sheet = api._recipe_document(rid, None)[0]
        self.assertEqual(sheet["allergy_notes"][0], (NOTE, True))
        self.assertIn(SPOKEN.split(" ", 1)[1], recipe_print.html(sheet))
        self.post(rid, "compared")
        self.assertNotIn(NOTE, [note for note, _warns in api._recipe_document(rid, None)[0]["allergy_notes"]])

    def test_even_if_the_allergies_cannot_be_checked(self):
        recipe = db.recipe(self.imported(["text"]))
        with mock.patch.object(preferences, "marks", side_effect=RuntimeError("odd")), \
                mock.patch("traceback.print_exc"):
            self.assertEqual(preferences.marks_or_unknown(recipe), {"unknown": True, "read_partly": ["text"]})

    def test_by_the_voice_assistant(self):
        rid = self.imported(["text"])
        self.post(rid, "accept", steps=["Kochen.", "Essen."])
        self.addCleanup(assist._cook.clear)
        self.assertIn(SPOKEN, assist.cook("kitchen", "Quibbeldal", None, "en"))
        self.assertNotIn(SPOKEN, assist.step("kitchen", "next"))                              # once while it is cooked
        self.assertTrue(assist.ingredients("Quibbeldal", None, "en").endswith(SPOKEN))
        self.post(rid, "compared")
        self.assertNotIn(SPOKEN, assist.cook("kitchen", "Quibbeldal", None, "en"))
        self.assertNotIn(SPOKEN, assist.ingredients("Quibbeldal", None, "en"))

    def test_in_the_plan(self):
        rid, day = self.imported(["text"]), day_in(0)
        db.run("UPDATE recipes SET status='ok' WHERE id=?", rid)
        plan.suggest(day, rid, A)
        db.run("INSERT INTO courses (date, kind, recipe_id, text) VALUES (?,?,?,?)", day, "dessert", rid, "Dal")
        for confirmed in (False, True):
            shown = plan.overview(days=1)["days"][0]
            self.assertEqual([bool(x.get("read_partly")) for x in (*shown["suggestions"], *shown["courses"])],
                             [not confirmed] * 2)
            self.post(rid, "compared")


class Database(unittest.TestCase):
    def columns(self, c):
        return [r[1] for r in c.execute("PRAGMA table_info(recipes)") if r[1] in COLUMNS]

    def rows(self, c):
        columns = ", ".join(("id", "title", "ingredients", *COLUMNS))
        return [tuple(r) for r in c.execute("SELECT %s FROM recipes" % columns)]

    def old(self):
        c = old_database()
        self.addCleanup(c.close)
        c.execute("INSERT INTO recipes (id, title, ingredients) VALUES (1, 'A', '[\"1 Ei\"]'), (3, 'C', '[]')")
        return c

    def test_an_older_database_and_the_start_after_it(self):
        c = self.old()
        self.assertEqual(self.columns(c), [])
        db._upgrade(c)
        want = [(1, "A", '["1 Ei"]', None, None, None), (3, "C", "[]", None, None, None)]          # no warning
        self.assertEqual(self.rows(c), want)
        c.execute("UPDATE recipes SET read_partly='text', compared_by='A', compared_at=1.0 WHERE id=1")
        db._upgrade(c)
        self.assertEqual(self.columns(c), list(COLUMNS))
        self.assertEqual(self.rows(c), [(1, "A", '["1 Ei"]', "text", "A", 1.0), want[1]])

    def test_stopped_in_the_middle(self):
        """After any of the columns: the next start adds the rest, and no recipe is lost."""
        for last in COLUMNS:
            with self.subTest(last=last):
                real = self.old()
                stopping = mock.Mock(wraps=real)

                def execute(sql, *args, real=real, last=last):
                    if sql.startswith("ALTER TABLE recipes ADD COLUMN %s " % last):
                        raise sqlite3.OperationalError("disk full")
                    return real.execute(sql, *args)
                stopping.execute.side_effect = execute
                self.assertRaises(sqlite3.OperationalError, db._upgrade, stopping)
                self.assertEqual(self.columns(real), list(COLUMNS[:COLUMNS.index(last)]))
                db._upgrade(real)
                self.assertEqual(self.columns(real), list(COLUMNS))
                self.assertEqual([r[:3] for r in self.rows(real)], [(1, "A", '["1 Ei"]'), (3, "C", "[]")])

    def test_a_backup_put_back(self):
        with tempfile.TemporaryDirectory() as folder:
            path, copies = os.path.join(folder, "f.db"), []
            c = sqlite3.connect(path)
            c.executescript(db.SCHEMA)
            db._upgrade(c)
            c.execute("INSERT INTO recipes (title, read_partly, compared_by, compared_at) "
                      "VALUES ('A','text',NULL,NULL), ('B','pages','Alex',5.0)")
            c.commit()
            c.close()
            with mock.patch.object(db, "PATH", path), mock.patch("recipe_import.free_mb", return_value=0):
                server._backup_copy(sqlite3, copies.append)
            again = sqlite3.connect(":memory:")
            again.deserialize(copies[0])
            db._upgrade(again)
            self.assertEqual([r[3:] for r in self.rows(again)], [("text", None, None), ("pages", "Alex", 5.0)])
            again.close()


@unittest.skipUnless(NODE, "node not installed")
class Card(unittest.TestCase):
    maxDiff = None

    def test_said_in_every_view(self):
        allergy = {**OURS, "read_partly": ["text"]}
        both = run(VIEWS + "console.log(JSON.stringify([await views(%s), await views(%s)]));"
                   % (json.dumps(OURS), json.dumps(allergy)))
        views = [{**x, **{"cook%d" % i: step for i, step in enumerate(x["cook"])}} for x in both]
        for name in views[0].keys() - {"cook"}:
            marks, warnings = views[0][name]
            self.assertEqual(views[1][name], [marks, [*warnings, NOTE]], name)               # the marks are as before

    def test_a_day(self):
        got = run(VIEWS + """const c = make("day", {}), warned = [];
          const bad = { fits_not: true, read_partly: true }, partly = { read_partly: true };
          for (const [t, g, short] of [[{}, bad], [{}, bad, true], [{}, partly, true], [{ courses: [partly] }, {}],
            [{}, {}, true]])
            warned.push(c._dayWarning(t, g, short).map((x) => [x.textContent, x.title || ""]));
          console.log(JSON.stringify(warned));""")
        fits = "⚠ not suitable for everyone (allergy)"
        self.assertEqual(got, [[[fits, ""], [NOTE, ""]], [["⚠", fits + " " + NOTE]], [["⚠", NOTE]], [[NOTE, ""]], []])

    def test_the_day_says_it_once(self):
        """The plan and the recipe both know it: said above the dish and not again above the ingredients."""
        page = VIEWS.replace('title: "Dal", votes', 'read_partly: true, title: "Dal", votes')
        self.assertNotEqual(page, VIEWS)
        allergy = json.dumps({**OURS, "read_partly": ["text"]})
        got = run(page + "console.log(JSON.stringify(await views(%s)));" % allergy)
        self.assertEqual(got["day"][1], [NOTE])
        self.assertEqual(got["recipe"][1], [NOTE])

    def test_a_kept_copy_is_asked_for_again(self):
        """Somebody may have compared it on another device."""
        got = run("""const partly = { read_partly: ["text"] }, kept = (allergy, ago) =>
            !!card({ _rcache: { 7: { allergy } }, _rcacheAt: { 7: Date.now() - ago } })._cached(7);
          console.log(JSON.stringify([kept(partly, 0), kept(partly, 61000), kept({}, 61000)]));""")
        self.assertEqual(got, [True, False, True])

    def test_confirmed_with_two_taps(self):
        got = run(VIEWS + """const asked = [], kept = [], drawn = [], got = {};
          let answer = null, late = null, clock = 0; Date.now = () => clock;
          const c = make("confirm", { _api: async (...x) => { asked.push(x); return answer; },
            _recipeFresh: async () => late, _recipeStored: (x) => kept.push(x.id),
            _imageBox: () => el("span"), _imageField: () => el("span"),
            _rating: () => null, _classification: () => el("span") });
          Object.defineProperty(c, "_may", { value: true, writable: true });
          const texts = (x) => x.map((n) => n.textContent);
          const r = { ...recipe7({ read_partly: ["text", "pages", "later"] }), comments: [] };
          const box = el("div"); top.append(box); c._recipeView(box, r, (n) => drawn.push(n.id));
          const note = box.children.at(-1);
          const ours = box.all().filter((x) => /^Compared|^The AI/.test(x.textContent) && !x.children.length);
          got.first = texts(ours);
          const button = ours[1], tap2 = async (ms) => { clock += ms; await button.act(); await settle(); };
          await tap2(1000); got.sure = [button.textContent, asked.length];
          await tap2(100); got.doubled = [button.textContent, asked.length];
          await tap2(1000); got.failed = [button.textContent, asked.length, kept.length, drawn.length];
          late = { ...r, id: 8, ingredients: ["Wasser"] };
          button.disabled = true;                                    // “Accept” is on its way
          await tap2(1000); await tap2(1000); got.accepting = drawn.length;
          button.disabled = false;
          await tap2(1000); await tap2(1000); got.changed = [asked.length, kept.length, [...drawn]];
          top.children.length = 0; Object.defineProperty(button, "isConnected", { value: false, configurable: true });
          await tap2(1000); await tap2(1000); got.editing = drawn.length;            // the editor is open by now
          delete button.isConnected; top.append(box);
          answer = { ...r, id: 9, allergy: {}, compared: { who: "Alex", ts: 1000 } };
          answer.steps = ["Anders"];                                 // confirmed, but its steps were changed elsewhere
          await tap2(1000); await tap2(1000); got.steps = [drawn.at(-1), !!(r.allergy || {}).read_partly];
          answer.steps = r.steps; button.focus();
          await tap2(1000); await tap2(1000); got.focus = c.shadowRoot.activeElement.textContent.split(" on ")[0];
          const by = box.all().filter((x) => /^Compared/.test(x.textContent) && !x.children.length);
          got.done = [asked.at(-1), kept, drawn, texts(by).map((x) => x.split(" on ")[0]),
            box.children.at(-1) === note];
          c._may = false;
          got.looks = texts(c._comparedWithOriginal({ id: 7, allergy: { read_partly: ["pictures"] } }, () => {}));
          got.never = c._comparedWithOriginal({ id: 7 }, () => {}).length;
          console.log(JSON.stringify(got));""")
        label = "Compared with the original, the ingredients are complete"
        sure = "Really complete? Tap again to confirm"
        lines = ["## Nusssoße", "1 Zwiebel", "2 Kiwis", *["1 Apfel"] * 15, "Senf"]
        self.assertEqual(got, {
            "first": ["The AI only read a part of the long text. Not all pages of the PDF could be read.", label],
            "sure": [sure, 0], "doubled": [sure, 0], "failed": [label, 1, 0, 0],
            "accepting": 0, "editing": 1, "steps": [9, True], "focus": "Compared with the original by Alex",
            "changed": [3, 0, [8]],                                        # refused: the list as it is now is drawn
            "done": [["recipe/7/compared", {"ingredients": lines}], [9, 9], [8, 9],
                     ["Compared with the original by Alex"], True],
            "looks": ["Not all pictures could be read."], "never": 0})


if __name__ == "__main__":
    unittest.main()
