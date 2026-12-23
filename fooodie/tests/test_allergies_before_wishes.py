# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The order of the AI plan is fixed here: dishes someone is allergic to are taken out first, only then a wish (“Why?”)
is read. A wish may narrow the choice, never bring such a dish back – with several allergies, with and without a wish,
and also for the dishes the web search has just imported. Rather a free day than a dish someone must not eat."""
import datetime as dt
import os
import random
import tempfile
from unittest import mock

import classify
import db
import learning
import plan
import preferences
import recipe_search
from tests.test_plan_more import A, B, C, Base

WISHES = (None, "vegetarisch", "nicht vegetarisch", "kein Fleisch", "ohne Fisch", "nicht ohne Nüsse", "bitte mit Erdnüssen", "Lachs",
          "not without nuts", "zu aufwendig", "zu teuer", "x" * 400 + " nicht ohne Nüsse")
# (title, ingredients): each holds something A, B or C must not eat
BAD = (("Nusspfanne", ["200 g Walnüsse", "2 Zucchini", "1 Zwiebel"]), ("Satay-Nudeln", ["3 EL Erdnussbutter", "300 g Nudeln", "1 Paprika"]),
       ("Lachs mit Reis", ["300 g Lachs", "200 g Reis", "1 Zitrone"]), ("Selleriesuppe", ["1 Knolle Sellerie", "2 Kartoffeln", "1 Zwiebel"]))
CHICKEN = ("Hähnchen mit Reis", ["400 g Hähnchenbrust", "200 g Reis", "1 Paprika"])
STEW = ("Kartoffeleintopf", ["1 kg Kartoffeln", "2 Karotten", "1 Zwiebel"])


def saturday():
    """A Saturday in one to two weeks: the limits for weekdays (effort, cost) stay out of it."""
    d = plan.today() + dt.timedelta(days=7)
    return d + dt.timedelta(days=(5 - d.weekday()) % 7)


class AllergiesBeforeWishes(Base):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        k = mock.patch.object(preferences, "KEY", os.path.join(folder.name, "v.key"))
        k.start()
        self.addCleanup(k.stop)
        db.run("DELETE FROM recipes")
        for who, value in ((A, "Nüsse"), (A, "Sellerie"), (B, "Erdnüsse"), (C, "Fisch")):
            self.assertTrue(preferences.enter(who, "allergy", value))
        self.bad = {self.save(r) for r in BAD}
        self.day = saturday().isoformat()

    @staticmethod
    def save(r):
        return db.save_recipe({"title": r[0], "ingredients": r[1], "steps": ["Kochen."]})

    def planned(self):
        """The dishes on the plan now; the plan is empty again afterwards."""
        got = {r["recipe_id"] for r in db.rows("SELECT recipe_id FROM suggestions")}
        db.run("DELETE FROM votes")
        db.run("DELETE FROM suggestions")
        return got

    def ask(self, wish, seed=1, **more):
        """One day of the plan, with or without a wish; no matching dish is an answer, too."""
        try:
            plan.ai_plan(A, self.day, 1, rnd=random.Random(seed), replace={self.day}, reason=wish, **more)
        except plan.Error:
            pass

    def test_a_wish_never_brings_an_allergen_back(self):
        safe = {self.save(CHICKEN), self.save(STEW)}
        for wish in WISHES:
            for seed in range(5):
                self.ask(wish, seed, do_search=False)
                got = self.planned()
                self.assertEqual(got & self.bad, set(), wish)
                self.assertLessEqual(got, safe)
        self.ask("vegetarisch", do_search=False)
        self.assertEqual(len(self.planned()), 1)                      # and the wish itself is still heard

    def test_rather_a_free_day_than_the_only_dish_that_matches_the_wish(self):
        self.save(CHICKEN)                                            # the vegetarian ones all hold an allergen
        self.ask("vegetarisch", do_search=False)
        self.assertEqual(self.planned(), set())
        self.ask(None, do_search=False)
        self.assertEqual(len(self.planned()), 1)

    def test_the_replacement_for_one_day(self):
        safe = self.save(STEW)
        for wish in WISHES[:6]:
            plan.ai_day(A, self.day, wish, do_search=False)
            self.assertEqual(self.planned(), {safe}, wish)

    def test_a_whole_week(self):
        safe = {self.save(CHICKEN), self.save(STEW)}
        for wish in WISHES:
            plan.ai_plan(A, self.day, 7, rnd=random.Random(1), do_search=False, reason=wish)
            activities = {r["id"] for r in db.rows("SELECT id FROM recipes WHERE status='activity'")}     # leftovers, eating out …
            got = self.planned() - activities
            self.assertEqual(got & self.bad, set(), wish)
            self.assertLessEqual(got, safe)
            if wish == "vegetarisch":
                self.assertTrue(got, wish)
        self.assertTrue(got)

    def test_a_wish_from_a_note_on_the_day(self):
        old, safe = self.save(CHICKEN), self.save(STEW)
        for note in ("vegetarisch", "nicht ohne Nüsse"):
            plan.suggest(self.day, old, A, note=note)
            with mock.patch.object(learning, "wish", side_effect=learning.wish) as read:
                self.ask(None, do_search=False)
            self.assertIn(note, read.call_args[0][0])
            self.assertEqual(self.planned() - {old}, {safe}, note)

    def searched(self, wish, found):
        """Plan with the web search, which finds and imports the given dish -> (its id, the dishes on the plan)."""
        ids = []

        def launch(who, start, days, needed):
            self.assertEqual([b["reason"] for b in needed], [wish])
            recipe_search._expiry(who, start, days, needed)           # the real job, without its thread
            return [b["date"] for b in needed]

        with mock.patch.object(plan, "SEARCH", launch), mock.patch.object(recipe_search, "report", None), \
                mock.patch.object(recipe_search, "best_for", return_value={"url": "https://example.org/r", "title": found[0]}), \
                mock.patch.object(recipe_search, "import_recipe", side_effect=lambda url, who: ids.append(self.save(found)) or 1), \
                mock.patch.object(recipe_search, "_wait", side_effect=lambda jobs, until: list(ids)), \
                mock.patch("classify.trigger"), mock.patch("filters.trigger"):
            self.ask(wish, do_search=True)
        self.assertEqual(len(ids), 1)                                 # the search really ran
        return ids[0], self.planned()

    def test_a_dish_from_the_web_search_is_checked_the_same_way(self):
        for wish in (None, "vegetarisch", "nicht ohne Nüsse"):
            for title, ingredients in BAD:
                _rid, got = self.searched(wish, (title + " neu", ingredients))
                self.assertEqual(got, set(), (wish, title))
            rid, got = self.searched(wish, STEW)                      # one everybody can eat does get onto the plan
            self.assertEqual(got, {rid}, wish)
            db.run("DELETE FROM recipes WHERE id=?", rid)

    def test_the_dishes_are_out_before_the_wish_is_read(self):
        safe = self.save(CHICKEN)
        order = []
        hits, author, wish = preferences.hits, classify.author, learning.wish
        with mock.patch.object(preferences, "hits", side_effect=lambda r, *a: order.append(("checked", r["id"])) or hits(r, *a)), \
                mock.patch.object(classify, "author", side_effect=lambda r: order.append(("used", r["id"])) or author(r)), \
                mock.patch.object(learning, "wish", side_effect=lambda t: order.append(("wish", t)) or wish(t)):
            self.ask("vegetarisch", do_search=False)
        what = [w for w, _x in order]
        first = what.index("wish")
        self.assertEqual({x for w, x in order[:first] if w == "checked"}, self.bad | {safe})
        self.assertNotIn("checked", what[first:])                     # every dish was checked by then …
        self.assertEqual({x for w, x in order if w == "used"}, {safe})     # … and planning goes on without the ones taken out
