# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Tests without network and without browser:  python -m unittest discover -s tests  (in the folder fooodie/)"""
import datetime as dt
import json
import os
import random
import sys
import threading
import unittest
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["FOOODIE_LOCAL_TEST"] = "1"   # requests from 127.0.0.1 count as local only in tests
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["FOOODIE_VOTERS"] = "Alex Example,Sam Example,Kim Example"
os.environ["OLLAMA_BUSY_FILE"] = os.path.join(os.path.dirname(__file__), "_gibtsnicht", ".ollama_busy")

import shopping  # noqa: E402
import plan  # noqa: E402
import recipe_import  # noqa: E402
import db as db  # noqa: E402
import keys  # noqa: E402
import ingredients  # noqa: E402

B, S, W = "Alex Example", "Sam Example", "Kim Example"
NO_AI = mock.patch("ai.question_json", side_effect=RuntimeError("off"))


def items(*lines):
    t = []
    for z in lines:
        t += ingredients.split(z)
    return {e["text"] for e in ingredients.summarize(t)}


def recipe(title, ingr):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."]})


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()



def device(who):
    """Person key as for a confirmed device (the sidebar creates it) – for tests over HTTP."""
    import secrets
    import time
    import db
    raw = "fp_" + secrets.token_urlsafe(16)
    db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES (?,?,?,?,?)",
                "Test", keys.key_hash(raw), who, "person", time.time())
    return raw

class Amounts(unittest.TestCase):
    def test_examples_off_the_plan(self):
        self.assertIn("Zucker: 40 g", items("2 TL Zucker", "1 EL Zucker", "20 g Zucker"))
        self.assertIn("3 Zwiebeln", items("1 Zwiebel", "2 Zwiebeln"))
        self.assertIn("2 Becher Sahne (je 200 ml)", items("150 ml Sahne", "200 ml Sahne"))

    def test_cans_and_piece(self):
        self.assertIn("2 Dosen Gehackte Tomaten (je 400 g)", items("1 Dose gehackte Tomaten", "400 g stückige Tomaten"))
        self.assertIn("2 Stück Butter (je 250 g)", items("1 Stück Butter", "30 g Butter"))
        self.assertIn("Knoblauch: 3 Zehen", items("2 Knoblauchzehen", "1 Zehe Knoblauch"))

    def test_exact_names_stay(self):
        found = items("500 g Rindergulasch", "500 g Spaghetti", "500 g Penne", "250 g rote Linsen", "2 Lachsfilets",
                  "800 g Kartoffeln", "3 Kartoffeln", "1 Paprika", "2 Paprikaschoten")
        for t in ("Rindergulasch: 500 g", "1 Packung Spaghetti (je 500 g)", "1 Packung Penne (je 500 g)",
                  "Rote Linsen: 250 g", "2 Lachsfilets", "Kartoffeln: 1,1 kg", "3 Paprika"):
            self.assertIn(t, found)

    def test_own_output_becomes_again_read(self):
        self.assertIn("4 Becher Sahne (je 200 ml)", items("2 Becher Sahne (je 200 ml)", "300 ml Sahne"))
        self.assertIn("Zucker: 50 g", items("Zucker: 40 g", "10 g Zucker"))

    def test_salt_and_pepper_are_two_ingredients_and_pantry_starts_empty(self):
        t = ingredients.split("Salz und Pfeffer")
        self.assertEqual([x["name"] for x in t], ["salz", "pfeffer"])
        self.assertFalse(any(ingredients.staple(x["name"]) for x in t))
        self.assertTrue(ingredients.staple("salz", {"salz": True}))

    def test_potatoes_only_in_grams_stay_weight(self):
        self.assertIn("Kartoffeln: 1,8 kg", items("800 g Kartoffeln", "1 kg Kartoffeln"))

    def test_can_with_bracket_ending(self):
        self.assertIn("2 Dosen Gehackte Tomaten (je 400 g)", items("2 Dose(n) REWE Beste Wahl stückige Tomaten (à 400 g)"))
        self.assertIn("Paniermehl: 20 g", items("2 EL ja! Paniermehl"))

    def test_unknown_stays_how_es_is(self):
        self.assertIn("Geschenk für Oma", items("Geschenk für Oma"))

    def test_sorting_after_market(self):
        t = []
        for z in ("TK-Erbsen", "Milch", "2 Zwiebeln", "500 g Spaghetti", "Hackfleisch", "Brot"):
            t += ingredients.split(z)
        row = [e["section"] for e in ingredients.sort(ingredients.summarize(t))]
        self.assertEqual(row, ["Obst & Gemüse", "Brot & Backwaren", "Kühlregal", "Fleisch & Fisch",
                                 "Nudeln, Reis & Konserven", "Tiefkühl"])


class Poll(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.a, self.b, self.c = recipe("Gulasch", ["500 g Rindergulasch"]), recipe("Pizza", ["Mehl"]), recipe("Suppe", ["Möhren"])

    def test_kiosk_may_not(self):
        d = day_in(3)
        with self.assertRaises(plan.Error):
            plan.suggest(d, self.a, "Kiosk")
        v = plan.suggest(d, self.a, B)
        with self.assertRaises(plan.Error):
            plan.vote(v, "Kiosk", "yes")

    def test_majority(self):
        d = day_in(5)
        v1 = plan.suggest(d, self.a, B)
        plan.suggest(d, self.b, S)
        plan.vote(v1, W, "yes")
        t = plan.day(d)
        self.assertEqual((t["winner"], t["status"]), (v1, "majority"))

    def test_only_one_yes_vote_pro_day(self):
        d = day_in(5)
        v1 = plan.suggest(d, self.a, B)
        v2 = plan.suggest(d, self.b, B)
        t = plan.day(d)
        self.assertEqual([v["for_it"] for v in t["suggestions"]], [[], [B]])
        self.assertNotEqual(v1, v2)

    def test_one_one_one_becomes_drawn_and_stays_same(self):
        d = day_in(5)
        ids = {plan.suggest(d, self.a, B), plan.suggest(d, self.b, S), plan.suggest(d, self.c, W)}
        t1, t2 = plan.day(d), plan.day(d)
        self.assertEqual(t1["status"], "drawn")
        self.assertIn(t1["winner"], ids)
        self.assertEqual(t1["winner"], t2["winner"])

    def test_open_while_votes_missing(self):
        d = day_in(5)
        plan.suggest(d, self.a, B)
        plan.suggest(d, self.b, S)
        self.assertEqual(plan.day(d)["status"], "pending")
        # lots are drawn tomorrow at the latest
        d2 = day_in(1)
        plan.suggest(d2, self.a, B)
        plan.suggest(d2, self.b, S)
        self.assertEqual(plan.day(d2)["status"], "drawn")

    def test_majority_against_drops_out(self):
        d = day_in(5)
        v1 = plan.suggest(d, self.a, B)
        with mock.patch("plan.fallback"):          # without the automatic AI replacement (own test in test_learning.py)
            plan.vote(v1, S, "no")
            plan.vote(v1, W, "no")
        self.assertEqual(plan.day(d)["status"], "rejected")


class Plans(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.r = {
            "gulasch": recipe("Gulasch mit Kartoffeln", ["500 g Rindergulasch", "800 g Kartoffeln"]),
            "schnitzel": recipe("Schnitzel mit Pommes", ["4 Schnitzel", "TK-Pommes"]),
            "bolo": recipe("Spaghetti Bolognese", ["400 g Hackfleisch", "500 g Spaghetti"]),
            "risotto": recipe("Pilzrisotto", ["300 g Risottoreis", "250 g Champignons"]),
            "gratin": recipe("Kartoffelgratin", ["1 kg Kartoffeln", "200 ml Sahne"]),
            "lachs": recipe("Lachs mit Reis", ["2 Lachsfilets", "200 g Reis"]),
            "pasta": recipe("Pasta mit Tomaten", ["500 g Penne", "1 Dose Tomaten"]),
            "suppe": recipe("Linsensuppe", ["250 g rote Linsen", "2 Möhren"]),
            "curry": recipe("Hähnchencurry", ["500 g Hähnchenbrust", "Kokosmilch", "Reis"]),
        }

    def test_classification(self):
        e = plan.classification(db.recipe(self.r["gulasch"]))
        self.assertEqual(e, {"meat": "meat", "side": "kartoffel"})
        self.assertEqual(plan.classification(db.recipe(self.r["suppe"])), {"meat": None, "side": None})

    def test_ai_plan_without_repeat(self):
        import activities
        activities.save([])          # only recipes here (activities: test_activities)
        for seed in range(30):
            db.run("DELETE FROM suggestions")
            info = plan.ai_plan(B, days=7, rnd=random.Random(seed))
            sequence = [(t["date"], db.recipe(t["recipe_id"])) for t in info["days"]]
            self.assertEqual(plan.variety(sequence), [], "seed %d" % seed)
            self.assertEqual(len({t["recipe_id"] for t in info["days"]}), 7)

    def test_ai_plan_lets_taken_days_in_quiet(self):
        plan.suggest(day_in(0), self.r["gulasch"], B)
        info = plan.ai_plan(B, days=3, rnd=random.Random(1))
        self.assertEqual([t["date"] for t in info["days"]], [day_in(1), day_in(2)])
        tomorrow = db.recipe(info["days"][0]["recipe_id"])
        self.assertEqual(plan._conflict(plan.classification(db.recipe(self.r["gulasch"])), plan.classification(tomorrow)), [])

    def test_manual_plan_approve_and_change(self):
        p = plan.manual_plan(B, {day_in(2): self.r["gulasch"], day_in(3): self.r["schnitzel"], day_in(4): self.r["suppe"]})
        self.assertFalse(p["approved"])
        self.assertEqual(p["hints"][0]["text"].split(": ")[1], "zweimal Fleisch hintereinander")
        # Sam suggests something else for day 3 and approves the rest
        plan.change(day_in(3), self.r["pasta"], S)
        p = plan.approve(p["id"], S)
        self.assertTrue(p["approved"])
        self.assertEqual(plan.day(day_in(2))["status"], "majority")
        t3 = plan.day(day_in(3))
        self.assertEqual(t3["status"], "pending")          # 1:1, Kim is still missing
        v_pasta = next(v["id"] for v in t3["suggestions"] if v["recipe_id"] == self.r["pasta"])
        plan.vote(v_pasta, W, "yes")
        self.assertEqual(plan.day(day_in(3))["winner"], v_pasta)


class Shopping(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_list_off_plan_without_pantry_and_only_once(self):
        for n in ("Salz", "Pfeffer", "Zucker"):
            shopping.pantry_set(n, True)            # marked “always at home” yourself
        a = recipe("A", ["2 Zwiebeln", "150 ml Sahne", "Salz und Pfeffer", "2 TL Zucker"])
        b = recipe("B", ["1 Zwiebel", "200 ml Sahne", "1 Prise Salz"])
        plan.suggest(day_in(0), a, B)
        plan.suggest(day_in(1), b, B)
        with NO_AI:
            e = shopping.compute(["Milch", "Geschenk für Oma"], days=2)
            self.assertEqual(e["items"], ["3 Zwiebeln", "2 Becher Sahne (je 200 ml)", "Milch", "Geschenk für Oma"])
            self.assertIn("Salz", e["left_out"])
            # second run: the days are already taken over, only the open entries stay
            e2 = shopping.compute(e["items"], days=2)
            self.assertEqual(e2["items"], e["items"])
            # list emptied: days already taken over appear in step 1 as “already” and only come back when chosen explicitly
            t = shopping.compute([], days=2, remember=False, only_days=True)
            self.assertEqual((t["days"], [x["title"] for x in t["already"]]), ([], ["A", "B"]))
            e3 = shopping.compute([], days=2, days_choice=[day_in(1)])
            self.assertEqual(e3["items"], ["1 Zwiebel", "1 Becher Sahne (je 200 ml)"])

    def test_selection_only_checked(self):
        a = recipe("A", ["2 Zwiebeln", "150 ml Sahne", "1 Prise Salz"])
        plan.suggest(day_in(0), a, B)
        with NO_AI:
            preview = shopping.compute([], days=1, remember=False)
            self.assertEqual(preview["items"], ["2 Zwiebeln", "1 Becher Sahne (je 200 ml)", "Salz"])   # nothing hidden
            self.assertEqual([p["name"] for g in preview["sections"] for p in g["post"]], ["zwiebel", "sahne", "salz"])
            e = shopping.compute(["Brot"], days=1, classify=["zwiebel"])
            self.assertEqual(e["items"], ["2 Zwiebeln", "Brot"])        # entries added by hand always stay
        self.assertEqual(shopping.pantry_list(), [])

    def test_is_all(self):
        shopping.pantry_set("Salz", True)
        shopping.is_all("Salz")
        with NO_AI:
            self.assertEqual(shopping.compute([], days=0)["items"], ["Salz"])
            self.assertEqual(shopping.compute([], days=0)["items"], [])

    def test_unknown_learns_ai_once(self):
        with mock.patch("ai.question_json", return_value=({"tahin": "Nudeln, Reis & Konserven"}, "ollama")) as k:
            e = shopping.compute(["Tahin"], days=0)
            shopping.compute(["Tahin"], days=0)
        self.assertEqual(e["sections"][0]["name"], "Nudeln, Reis & Konserven")
        self.assertEqual(k.call_count, 2)          # understand the line once, the section once – nothing more the second time


class Import(unittest.TestCase):
    def test_jsonld_with_graph_and_sections(self):
        block = json.dumps({"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "name": "x"},
            {"@type": ["Recipe"], "name": "Kartoffelsuppe &amp; Würstchen", "recipeYield": ["4", "4 Portionen"],
             "totalTime": "PT1H5M", "image": [{"url": "https://bild/x.jpg"}],
             "recipeIngredient": ["1 kg Kartoffeln", "2 Würstchen"],
             "recipeInstructions": [{"@type": "HowToSection", "name": "Suppe", "itemListElement": [
                 {"@type": "HowToStep", "text": "Kartoffeln <b>schälen</b>."}, {"@type": "HowToStep", "text": "Kochen."}]}]}]})
        r = recipe_import.off_jsonld(["kaputt{", block])
        self.assertEqual(r["title"], "Kartoffelsuppe & Würstchen")
        self.assertEqual(r["steps"], ["Kartoffeln schälen .", "Kochen."])
        self.assertEqual((r["servings"], r["minutes"], r["image_url"]), (4, 65, "https://bild/x.jpg"))
        self.assertTrue(recipe_import.complete(r))

    def test_steps_as_text(self):
        r = recipe_import.off_jsonld([json.dumps({"@type": "Recipe", "name": "X", "recipeIngredient": ["a", "b"],
                                                 "recipeInstructions": "1. Erst das. 2. Dann das.<br>3. Fertig"})])
        self.assertEqual(r["steps"], ["Erst das.", "Dann das.", "Fertig"])


class AiGuard(unittest.TestCase):
    TEXT = ("Spaghetti Bolognese Zutaten 500 g Spaghetti 400 g Hackfleisch 1 Zwiebel 1 Dose Tomaten "
            "Zubereitung Zwiebel würfeln, Hack anbraten, Tomaten dazu, mit Spaghetti servieren. " * 2)

    def test_invented_recipe_becomes_discarded(self):
        invented = {"recipe_found": True, "title": "Rührkuchen", "ingredients": ["200 g Mehl", "2 Eier", "125 g Zucker"],
                    "steps": ["Backen."]}
        with mock.patch("ai.question_json", return_value=(invented, "ollama")):
            with self.assertRaises(RuntimeError):
                recipe_import.off_text_with_ai(self.TEXT)

    def test_none_recipe_in_text(self):
        with mock.patch("ai.question_json", return_value=({"recipe_found": False}, "ollama")):
            with self.assertRaises(RuntimeError):
                recipe_import.off_text_with_ai("Nur einen Moment … Zeig uns, dass du kein Roboter bist. " * 5)

    def test_pasted_text(self):
        real = {"recipe_found": True, "title": "Spaghetti Bolognese", "servings": 4,
                "ingredients": ["500 g Spaghetti", "400 g Hackfleisch", "1 Zwiebel", "1 Dose Tomaten"],
                "steps": ["Zwiebel würfeln.", "Hack anbraten.", "Mit Spaghetti servieren."]}
        with mock.patch("ai.question_json", return_value=(real, "ollama")):
            r = recipe_import.off_pasted(self.TEXT, "https://www.rewe.de/rezepte/x/")
        self.assertEqual((r["title"], len(r["ingredients"]), r["source"]), ("Spaghetti Bolognese", 4, "https://www.rewe.de/rezepte/x/"))

    def test_pasted_jsonld_without_ai(self):
        j = json.dumps({"@type": "Recipe", "name": "X", "recipeIngredient": ["1 Ei", "100 g Mehl"], "recipeInstructions": "Rühren."})
        with NO_AI:
            self.assertEqual(recipe_import.off_pasted(j)["title"], "X")


class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import server
        db.reconnect(":memory:")
        cls.srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/api" % cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def call(self, path, data=None, without_key=False):
        if data and data.get("who") and not without_key:          # like a confirmed device
            data = dict(data, key=device(data["who"]))
        req = urllib.request.Request(self.url + path, json.dumps(data).encode() if data is not None else None,
                                     {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode())

    def test_only_confirmed_people(self):
        rid = recipe("Linsen", ["200 g Linsen"])
        code, v = self.call("/suggestion", {"who": B, "date": day_in(3), "recipe_id": rid}, without_key=True)
        self.assertEqual(code, 400)
        self.assertIn("Seitenleiste", v["error"])
        code, v = self.call("/suggestion", {"who": B, "date": day_in(3), "recipe_id": rid})
        self.assertEqual(code, 200)
        # foreign name with own key: counts as the key owner, not as the given name
        code, t = self.call("/vote", {"who": B, "suggestion_id": v["id"], "value": "no", "key": device(S)}, without_key=True)
        self.assertEqual(code, 200)
        self.assertEqual([s["who"] for s in t["day"]["suggestions"][0]["votes"] if s["value"] == "no"], [S])
        # invalid key: as without
        code, _ = self.call("/vote", {"who": B, "suggestion_id": v["id"], "value": "yes", "key": "fp_wrong"}, without_key=True)
        self.assertEqual(code, 400)

    def test_about_only_versions(self):
        with mock.patch("ha.versions", return_value={"version": "0.8.2", "ha_version": "2026.12.0"}):
            self.assertEqual(self.call("/about"), (200, {"version": "0.8.2", "ha_version": "2026.12.0"}))

    def test_expiry(self):
        before = self.call("/status")[1]["recipes"]          # the class shares one database (other tests may run first)
        rid = recipe("Gulasch", ["500 g Gulasch"])
        self.assertEqual(self.call("/status")[1]["recipes"], before + 1)
        code, v = self.call("/suggestion", {"who": B, "date": day_in(2), "recipe_id": rid})
        self.assertEqual(code, 200)
        self.assertEqual(self.call("/vote", {"who": "Kiosk", "suggestion_id": v["id"], "value": "yes"})[0], 400)
        code, t = self.call("/vote", {"who": S, "suggestion_id": v["id"], "value": "must"})
        self.assertEqual(t["day"]["status"], "majority")
        p = self.call("/plan?days=3")[1]
        self.assertEqual(p["days"][2]["recipe_id"], rid)
        self.assertEqual(self.call("/recipe/%d" % rid)[1]["classification"]["meat"], "meat")
        self.assertEqual(self.call("/gibtsnicht")[0], 404)


if __name__ == "__main__":
    unittest.main()


class ShoppingSelection(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_only_chosen_dishes_and_rest_stays_open(self):
        a = recipe("A", ["2 Zwiebeln"])
        b = recipe("B", ["500 g Penne"])
        plan.suggest(day_in(0), a, B)
        plan.suggest(day_in(1), b, B)
        with NO_AI:
            everything = shopping.compute([], days=2, remember=False)
            self.assertEqual([t["title"] for t in everything["days"]], ["A", "B"])
            e = shopping.compute([], days=2, days_choice=[day_in(1)])
            self.assertEqual(e["items"], ["1 Packung Penne (je 500 g)"])
            self.assertEqual([t["title"] for t in e["days"]], ["B"])
            later = shopping.compute([], days=2, remember=False)          # A still comes next time
            self.assertEqual([t["title"] for t in later["days"]], ["A"])
            empty = shopping.compute([], days=2, days_choice=[], remember=False)
            self.assertEqual(empty["items"], [])
