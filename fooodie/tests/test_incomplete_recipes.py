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
        return api.route(self.me, "POST", "/recipe/%d/%s" % (rid, act), {}, data)

    def shown(self, rid):
        return api.route(self.me, "GET", "/recipe/%d" % rid, {}, {})

    def imported(self, not_read, auto=False):
        """One import of the page -> the id of its recipe."""
        found = {"title": "Quibbeldal", "ingredients": ["200 g Linsen"], "steps": ["Kochen."], "image": None, "source": URL,
                 "hint": "x", "not_read": not_read}
        jid = db.run("INSERT INTO imports (url, who, status, ts, auto) VALUES (?,?,?,?,?)", URL, A, "open", 0, int(auto))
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

    def test_deleted_while_it_is_confirmed(self):
        rid = self.imported(["text"])
        with mock.patch.object(db, "compared_now", side_effect=lambda r, _who: db.run("DELETE FROM recipes WHERE id=?", r)), \
                self.assertRaises(plan.Error):
            self.post(rid, "compared")

    def test_who_only_looks_cannot_confirm(self):
        rid = self.imported(["text"])
        with mock.patch.object(plan, "check_who", side_effect=plan.Error("only look")), self.assertRaises(plan.Error):
            self.post(rid, "compared")
        with self.assertRaises(plan.Error):
            api.route(self.me, "GET", "/recipe/%d/compared" % rid, {}, {})
        self.assertIsNone(db.compared(rid))

    def test_imported_again(self):
        """Read in part again: the old confirmation is gone. Read completely: the warning stays until somebody confirms."""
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
        with mock.patch.object(preferences, "marks", side_effect=RuntimeError("odd")), mock.patch("traceback.print_exc"):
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
        return [tuple(r) for r in c.execute("SELECT id, title, ingredients, read_partly, compared_by, compared_at FROM recipes")]

    def old(self):
        c = old_database()
        self.addCleanup(c.close)
        c.execute("INSERT INTO recipes (id, title, ingredients) VALUES (1, 'A', '[\"1 Ei\"]'), (3, 'C', '[]')")
        return c

    def test_an_older_database_and_the_start_after_it(self):
        c = self.old()
        self.assertEqual(self.columns(c), [])
        db._upgrade(c)
        want = [(1, "A", '["1 Ei"]', None, None, None), (3, "C", "[]", None, None, None)]      # as they were, no warning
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
            c.execute("INSERT INTO recipes (title, read_partly, compared_by, compared_at) VALUES ('A','text',NULL,NULL), "
                      "('B','pages','Alex',5.0)")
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
        both = run(VIEWS + "console.log(JSON.stringify([await views(%s), await views(%s)]));" % (json.dumps(OURS), json.dumps(allergy)))
        views = [{**x, **{"cook%d" % i: step for i, step in enumerate(x["cook"])}} for x in both]
        for name in views[0].keys() - {"cook"}:
            marks, warnings = views[0][name]
            self.assertEqual(views[1][name], [marks, [*warnings, NOTE]], name)               # the marks are as before

    def test_a_day(self):
        got = run(VIEWS + """const c = make("day", {}), warned = [];
          const bad = { fits_not: true, read_partly: true }, partly = { read_partly: true };
          for (const [t, g, short] of [[{}, bad], [{}, bad, true], [{}, partly, true], [{ courses: [partly] }, {}], [{}, {}, true]])
            warned.push(c._dayWarning(t, g, short).map((x) => [x.textContent, x.title || ""]));
          console.log(JSON.stringify(warned));""")
        fits = "⚠ not suitable for everyone (allergy)"
        self.assertEqual(got, [[[fits, ""], [NOTE, ""]], [["⚠", fits + " " + NOTE]], [["⚠", NOTE]], [[NOTE, ""]], []])

    def test_confirmed_with_two_taps(self):
        got = run(VIEWS + """const asked = [], drawn = [], got = {};
          const c = make("confirm", { _api: async (p) => { asked.push(p); return answer; }, _recipeStored() {} });
          Object.defineProperty(c, "_may", { value: true, writable: true });
          let answer = null;
          const r = { id: 7, allergy: { read_partly: ["text", "pages", "later"] } };
          const texts = (x) => x.map((n) => n.textContent);
          const [why, button] = c._comparedWithOriginal(r, () => drawn.push(1));
          got.first = texts([why, button]);
          await button.act(); await settle(); got.sure = [button.textContent, asked.length];
          await button.act(); await settle(); got.failed = [button.textContent, asked.length, drawn.length];
          answer = { allergy: {}, compared: { who: "Alex", ts: 1000 } };
          await button.act(); await button.act(); await settle();
          got.done = [asked, drawn.length, texts(c._comparedWithOriginal(r, () => {})).map((x) => x.split(" on ")[0])];
          c._may = false; got.looks = texts(c._comparedWithOriginal({ id: 7, allergy: { read_partly: ["pictures"] } }, () => {}));
          got.never = c._comparedWithOriginal({ id: 7 }, () => {}).length;
          console.log(JSON.stringify(got));""")
        label = "Compared with the original, the ingredients are complete"
        self.assertEqual(got, {
            "first": ["The AI only read a part of the long text. Not all pages of the PDF could be read.", label],
            "sure": ["Really complete? Tap again to confirm", 0],
            "failed": [label, 1, 0],
            "done": [["recipe/7/compared"] * 2, 1, ["Compared with the original by Alex"]],
            "looks": ["Not all pictures could be read."], "never": 0})


if __name__ == "__main__":
    unittest.main()
