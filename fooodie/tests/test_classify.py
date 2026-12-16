# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""1.16.0: classification (main dish/effort/cost), AI plan rules, recipe search on the web (tested without network)."""
import datetime as dt
import json
import random
import unittest
from unittest import mock

import classify
import db as db
import plan
import recipe_search

B = "Alex Example"
NO_AI = mock.patch("ai.question_json", side_effect=RuntimeError("off"))


def recipe(title, ingr, minutes=None):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."], "minutes": minutes})


def monday_in_weeks(n=1):
    h = plan.today()
    return h + dt.timedelta(days=7 * n - h.weekday())


class Classification(unittest.TestCase):
    def test_estimate(self):
        def kind(t, m=None, z=()):
            return classify.estimate({"title": t, "minutes": m, "ingredients": list(z)})

        for t in ("Omas Apfelkuchen mit Rührteig", "Mutzen mit Ingwer-Birnenkompott", "Saftiges Brownie Rezept",
                  "Zitronen-Tiramisu", "Klassischer Käsekuchen"):
            with self.subTest(t):
                self.assertEqual(kind(t)["kind"], "sweet", t)
        for t in ("Eierkuchen", "Flammkuchen mit Birne", "Spaghetti alla carbonara", "Milchreis - Grundrezept",
                  "Chicken Teriyaki – schnell und einfach"):
            with self.subTest(t):
                self.assertEqual(kind(t)["kind"], "main", t)
        self.assertEqual(kind("Naan Brot")["kind"], "side")
        self.assertEqual(kind("Mango-Chili Grill-Dip")["kind"], "side")
        self.assertEqual(kind("Pizza Donuts / Fingerfood")["kind"], "snack")
        self.assertEqual(kind("Haferbrei")["kind"], "breakfast")
        self.assertEqual(kind("Reste")["kind"], "other")
        r = kind("Rinderbraten mit Glühweinsoße, Wurzelgemüse und Polenta", 150, ["1 kg Rinderbraten"])
        self.assertEqual((r["effort"], r["cost"]), ("elaborate", "expensive"))
        r = kind("Linsensuppe", 30, ["250 g rote Linsen", "2 Möhren"])
        self.assertEqual((r["effort"], r["cost"]), ("simple", "cheap"))

    def test_by_manual_stays(self):
        db.reconnect(":memory:")
        rid = recipe("Pfannkuchen", ["Mehl", "Eier", "Milch"], 20)
        classify.rules_catch_up()
        classify.by_manual(rid, {"kind": "sweet"})
        self.assertEqual(db.recipe(rid)["classification"], "manual")
        with mock.patch("ai.question_json", return_value=({"recipes": [{"id": rid, "kind": "main", "effort": "simple", "cost": "cheap"}]}, "ollama")):
            classify.ai_classify([rid])
        self.assertEqual(db.recipe(rid)["kind"], "sweet")

    def test_ai_mistake_becomes_corrected(self):
        def r(t, z=()):
            return {"title": t, "ingredients": list(z)}

        self.assertEqual(classify.plausible("sweet", r("Korean Fried Chicken", ["500 g Hähnchen"])), "main")
        self.assertEqual(classify.plausible("sweet", r("Pulled Pork Sandwiches", ["1 kg Schweinenacken"])), "main")
        self.assertEqual(classify.plausible("snack", r("Burger Hawaii", ["Rinderhack", "Ananas"])), "main")
        self.assertEqual(classify.plausible("sweet", r("Milchreis", ["Milchreis", "Zucker"])), "main")
        self.assertEqual(classify.plausible("sweet", r("Zitronen-Tiramisu", ["Zucker"])), "sweet")
        self.assertEqual(classify.plausible("side", r("Naan Brot", ["Mehl"])), "side")

    def test_ai_classification_checks_values(self):
        db.reconnect(":memory:")
        rid = recipe("Gulasch", ["Rindfleisch"], 120)
        classify.rules_catch_up()
        with mock.patch("ai.question_json", return_value=({"recipes": [{"id": rid, "kind": "quatsch", "effort": "elaborate", "cost": "expensive"}]}, "ollama")):
            classify.ai_classify([rid])
        r = db.recipe(rid)
        self.assertEqual((r["kind"], r["effort"], r["cost"], r["classification"]), ("main", "elaborate", "expensive", "ai"))


class AiPlanRules(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        self.cake = recipe("Omas Apfelkuchen", ["Äpfel", "Mehl", "Zucker"], 60)
        self.roast = recipe("Rinderbraten mit Rotkohl", ["1 kg Rinderbraten", "Rotkohl"], 180)
        # only two dishes fit for weekdays, but many elaborate ones (so something is missing for Mon–Fri)
        self.simple = [recipe(t, z, 30) for t, z in (("Linsensuppe", ["250 g rote Linsen"]), ("Pasta mit Tomaten", ["500 g Penne"]))]
        self.elaborate = [recipe(t, z, 150) for t, z in (
            ("Rinderrouladen", ["4 Rinderrouladen"]), ("Gulasch", ["1 kg Rindergulasch"]), ("Sauerbraten", ["1 kg Rinderbraten"]),
            ("Schweinebraten", ["1 kg Schweinenacken", "Kartoffeln"]), ("Kartoffelgratin", ["1 kg Kartoffeln", "Sahne"]),
            ("Gemüselasagne", ["Lasagneplatten", "Zucchini"]))]
        classify.rules_catch_up()
        plan.SEARCH = None

    def tearDown(self):
        plan.SEARCH = None

    def test_none_cake_and_weekday_none_roast(self):
        mo = monday_in_weeks()
        for seed in range(15):
            with self.subTest(seed=seed):
                db.run("DELETE FROM suggestions")
                info = plan.ai_plan(B, mo.isoformat(), 7, rnd=random.Random(seed), do_search=False)
                for t in info["days"]:
                    self.assertNotEqual(t["recipe_id"], self.cake)
                    if plan._date(t["date"]).weekday() < 5:
                        self.assertNotEqual(t["recipe_id"], self.roast)

    def test_missing_days_become_searched(self):
        import settings
        settings.current["search_recipes"] = True            # off by default since 0.9.3.3
        self.addCleanup(settings.current.pop, "search_recipes", None)
        calls = []
        plan.SEARCH = lambda who, start, days, needed: calls.append(needed) or [b["date"] for b in needed]
        mo = monday_in_weeks()
        info = plan.ai_plan(B, mo.isoformat(), 7, rnd=random.Random(1))
        self.assertEqual(len(calls), 1)
        free = [b["date"] for b in calls[0]]
        self.assertTrue(free)
        self.assertTrue(all(b["weekday"] for b in calls[0] if plan._date(b["date"]).weekday() < 5))
        self.assertEqual(sorted(free + [t["date"] for t in info["days"]]), [(mo + dt.timedelta(days=i)).isoformat() for i in range(7)])
        self.assertIn("suche im Netz", info["hints"][0]["text"])

    def test_without_search_stay_days_free_with_hint(self):
        mo = monday_in_weeks()
        info = plan.ai_plan(B, mo.isoformat(), 7, rnd=random.Random(2), do_search=False)
        self.assertLess(len(info["days"]), 7)
        self.assertIn("kein passendes Rezept", " ".join(h["text"] for h in info["hints"]))


class Variety(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        self.burger = [recipe(t, ["Brötchen", "Rinderhack"], 30) for t in ("Klassischer Hamburger", "Smashburger", "Schweizer Burger")]
        self.other = [recipe(t, z, 30) for t, z in (
            ("Linsensuppe", ["Linsen"]), ("Pasta mit Tomaten", ["Penne"]), ("Hähnchencurry", ["Hähnchen", "Reis"]),
            ("Kartoffelgratin", ["Kartoffeln"]), ("Gemüsepfanne", ["Paprika"]), ("Pfannkuchen", ["Mehl", "Eier"]),
            ("Käsespätzle", ["Spätzle", "Käse"]), ("Frikadellen", ["Hack"]), ("Flammkuchen", ["Teig", "Speck"]),
            ("Gemüselasagne", ["Lasagneplatten"]), ("Ofengemüse", ["Kürbis"]), ("Milchreis", ["Reis", "Milch"]),
            ("Wraps", ["Tortilla"]), ("Gnocchi mit Salbei", ["Gnocchi"]))]
        classify.rules_catch_up()

    def test_dish_kind(self):
        self.assertEqual(plan.dish_kind({"title": "Saftiger Smashburger"}), "Burger/Sandwich")
        self.assertEqual(plan.dish_kind({"title": "Korean Fried Chicken"}), "Paniertes")
        self.assertIsNone(plan.dish_kind({"title": "Käsespätzle"}))

    def test_burger_at_most_once_pro_week(self):
        mo = monday_in_weeks()
        for seed in range(10):
            with self.subTest(seed=seed):
                db.run("DELETE FROM suggestions")
                info = plan.ai_plan(B, mo.isoformat(), 14, rnd=random.Random(seed), do_search=False)
                days = sorted(plan._date(t["date"]) for t in info["days"] if plan.dish_kind(db.recipe(t["recipe_id"])) == "Burger/Sandwich")
                for a, b in zip(days, days[1:], strict=False):
                    self.assertGreaterEqual((b - a).days, 7, "seed %d" % seed)

    def test_before_recently_eaten_comes_not(self):
        before14 = (plan.today() - dt.timedelta(days=14)).isoformat()
        plan.suggest(before14, self.other[0], B)
        db.run("UPDATE suggestions SET fixed=? WHERE date=?", B, before14)
        self.assertEqual(plan.winner_recipe(before14), self.other[0])
        for seed in range(10):
            with self.subTest(seed=seed):
                db.run("DELETE FROM suggestions WHERE date>?", before14)
                info = plan.ai_plan(B, None, 7, rnd=random.Random(seed), do_search=False)
                self.assertNotIn(self.other[0], [t["recipe_id"] for t in info["days"]])


PAGE = """<html><script type="application/ld+json">%s</script></html>"""


def ld(name, value, votes, minutes=30, ingr=("500 g Nudeln", "1 Brokkoli", "Sahne")):
    return PAGE % json.dumps({"@type": "Recipe", "name": name, "recipeIngredient": list(ingr), "totalTime": "PT%dM" % minutes,
                               "aggregateRating": {"ratingValue": value, "ratingCount": votes}})


class RecipeSearch(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_duckduckgo_left(self):
        h = '<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fa.de%2Fx&amp;rut=1">x</a>'
        with mock.patch.object(recipe_search, "_fetch", return_value=("", h)):
            self.assertEqual(recipe_search.ddg_left("x"), ["https://a.de/x"])

    def test_rating_and_selection(self):
        pages = {"https://a.de/1": ld("Brokkoli-Nudeln", "4,8", 3), "https://b.de/2": ld("Nudeln mit Brokkoli", 4.6, 250),
                  "https://www.chefkoch.de/3": ld("Brokkolinudeln", 5, 9999),
                  "https://c.de/4": ld("Nudelauflauf mit Garnelen", 4.9, 500), "https://d.de/5": "<html>kein Rezept</html>"}
        with mock.patch.object(recipe_search, "_fetch", side_effect=lambda u, timeout=20: (u, pages[u])), \
                mock.patch.object(recipe_search, "do_search", return_value=list(pages)), NO_AI:
            k = recipe_search.best_for({"date": "2026-11-23", "weekday": True}, tries=1)
        self.assertEqual(k["url"], "https://b.de/2")       # many good ratings beat three very good ones; Chefkoch/expensive out
        self.assertEqual(k["votes"], 250)

    def test_already_existing_not_still_times(self):
        db.save_recipe({"title": "Nudeln mit Brokkoli", "ingredients": ["x"], "steps": ["y"], "source": "https://b.de/2"})
        k = {"url": "https://b.de/2", "title": "Nudeln mit Brokkoli", "stars": 4.6, "votes": 9, "minutes": 20,
             "ingredients": ["a", "b", "c"]}
        self.assertFalse(recipe_search.fits(k, {}))


if __name__ == "__main__":
    unittest.main()
