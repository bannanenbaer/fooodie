# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ready side dishes: the list of the settings, their sign in the plan, the amount on the shopping list, allergies."""
import datetime as dt
import json
import os
import time
import unittest
from unittest import mock

import activities
import allergens
import api
import bought
import db
import ingredients
import ingredients_ai
import plan
import shopping
import sides
from tests.test_http_api import A, Base

B = "Alex Example"


def german(prompt, **_options):
    """The AI: “Arroz” is “Reis”."""
    lines = json.loads(prompt.rsplit("Lines (JSON):\n", 1)[1])
    return {i: z.replace("Arroz", "Reis") for i, z in lines.items()}, "test"


class Sides(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.forget()
        self.addCleanup(self.forget)
        db.con().executescript(
            "CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        self.d = (plan.today() + dt.timedelta(days=1)).isoformat()

    @staticmethod
    def forget():
        ingredients_ai._cache.clear()
        ingredients_ai._loaded.clear()

    def dish(self, servings):
        rid = db.save_recipe({"title": "Gulasch", "ingredients": ["500 g Rindergulasch"], "steps": ["Kochen."],
                              "servings": servings})
        plan.suggest(self.d, rid, B)

    def side(self, text):
        plan.course_add(self.d, "side", B, text=text)

    def bought(self):
        return [t for t in shopping.compute([], start=self.d, days=1)["items"] if "gulasch" not in t]

    def save(self, *entries):
        return sides.save([dict(zip(("emoji", "name", "amount"), e, strict=True)) for e in entries],
                          sides.listing()["revision"])

    def test_the_defaults_in_every_language(self):
        for language, first in (("de", "Reis"), ("en", "Rice"), ("es", "Arroz"), ("fr", "Riz"), ("it", "Riso"),
                                ("nl", "Rijst"), ("pl", "Rice")):
            with mock.patch("i18n.default", return_value=language):
                names = [s["name"] for s in sides.listing()["sides"]]
                self.assertEqual((names[0], len(names)), (first, 8))

    def test_save_and_conflict(self):
        old = sides.listing()["revision"]
        now = sides.save([{"emoji": "🌽", "name": "  Mais \n süß ", "amount": "1 Kolben"}], old)
        self.assertEqual(now["sides"], [{"emoji": "🌽", "name": "Mais süß", "amount": "1 Kolben"}])
        late = sides.save([], old)
        self.assertTrue(late["conflict"])
        self.assertEqual((late["sides"], late["revision"]), (now["sides"], now["revision"]))
        self.assertEqual(sides.save([], now["revision"])["sides"], [])      # an empty list stays empty
        self.assertIsNone(sides.find("Reis"))

    def test_what_cannot_be_saved(self):
        for wrong in (None, [{"name": "x%d" % i} for i in range(31)], ["Reis"], [{"name": " "}],
                      [{"name": "Reis"}, {"name": "reis"}], [{"name": "Reis", "amount": "etwas"}],
                      [{"name": "Reis und Bohnen", "amount": "75 g"}]):
            with self.assertRaises(ValueError):
                sides.save(wrong, sides.listing()["revision"])
        self.assertEqual(len(sides.listing()["sides"]), 8)
        self.assertEqual(len(self.save(("🍚", "Reis und Bohnen", ""))["sides"]), 1)
        long = self.save(("🍚" * 9, "n" * 50, "1" + "g" * 30))["sides"][0]
        self.assertEqual([len(long[k]) for k in ("emoji", "name", "amount")], [8, 40, 20])

    def test_the_sign_in_the_plan(self):
        rid = db.save_recipe({"title": "Pudding", "ingredients": ["1 l Milch"], "steps": ["Kochen."]})
        plan.course_add(self.d, "starter", B, text="Reis")
        for text in ("Kartoffeln", "rice", "Eigener Dip"):       # a default in any language, whatever is set now
            self.side(text)
        plan.course_add(self.d, "side", B, recipe_id=rid)
        plan.course_add(self.d, "dessert", B, text="Obst")
        self.assertEqual([g["emoji"] for g in plan.courses(self.d)], ["🥗", "🥔", "🍚", "🍽️", "🍽️", "🍰"])
        self.save(("🥔", "Salzkartoffeln", ""), ("", "Rice", ""))      # renamed: the plan keeps the name
        self.assertEqual([(g["title"], g["emoji"]) for g in plan.courses(self.d)][1:3],
                         [("Kartoffeln", "🍽️"), ("rice", "🍽️")])

    def test_the_amount_for_the_servings_of_the_dish(self):
        self.dish(4)
        for text in ("Reis", "Kartoffeln", "Salat"):
            self.side(text)
        self.assertEqual(sorted(self.bought()), ["Kartoffeln: 1 kg", "Reis: 300 g", "Salat"])
        self.assertEqual(sorted(t for t in shopping.new_compute(["Reis: 300 g", "Seife"], start=self.d, days=1)["items"]
                                if "Reis" in t or "Seife" in t), ["Reis: 300 g", "Seife"])

    def test_the_amount_is_not_rounded_as_for_cooking(self):
        """0.2 kg was ¼ kg on the list, 22.5 g were 22 g."""
        self.save(("", "Mais", "0,05 kg"), ("", "Erbsen", "7,5 g"), ("", "Hirse", "1–1,1 kg"), ("", "Bulgur", "1/3 kg"),
                  ("", "Quinoa", "0.125 kg"), ("", "Gerste", "1.250 kg"), ("", "Dinkel", "1.000 g"),
                  ("", "Safran", "0,0001 g"))
        self.assertEqual([sides.to_buy(name, n) for name, n in
                          (("Mais", 4), ("Erbsen", 3), ("Erbsen", 4), ("Hirse", 2), ("Bulgur", 4), ("Mais", 1),
                           ("Quinoa", 4), ("Gerste", 2),
                           ("Dinkel", 2), ("Safran", 2), ("Safran", 100))],
                         ["0,2 kg Mais", "22,5 g Erbsen", "30 g Erbsen", "2–2,2 kg Hirse", "1,333 kg Bulgur",
                          "0,05 kg Mais",
                          "0,5 kg Quinoa", "2,5 kg Gerste", "2000 g Dinkel", "0,0002 g Safran",
                          "0,01 g Safran"])

    def test_without_servings_or_dish(self):
        self.dish(None)
        self.side("Reis")
        self.assertEqual(self.bought(), ["Reis: 300 g"])
        db.run("DELETE FROM suggestions")
        with mock.patch("plan.voters", return_value=["A", "B"]), mock.patch("plan.read_only", return_value=["B", "C"]):
            self.assertEqual(plan.persons(self.d), 3)
        with mock.patch("plan.voters", return_value=[]), mock.patch("plan.read_only", return_value=[]):
            self.assertEqual(plan.persons(self.d), 1)
        plan.suggest(self.d, activities.items()[0]["recipe_id"], B)      # leftovers have no servings
        self.assertEqual(plan.persons(self.d), len(plan.voters() + plan.read_only()))

    def test_allergies(self):
        def warned(allergy):
            with mock.patch("plan.allergy_entries", return_value=[(B, "allergy", allergens.GROUPS[allergy])]):
                return [c["title"] for c in plan.overview(self.d, 1)["days"][0]["courses"] if c["fits_not"]]
        for text in ("Reis", "Nudeln", "Kartoffelpüree", "Brot"):
            self.side(text)
        self.assertEqual(warned("gluten"), ["Nudeln", "Brot"])
        self.assertEqual(warned("milk"), ["Kartoffelpüree"])
        mash = ["Püree", "Mash", "Mash potatoes", "Püree, selbstgemacht", "Purée maison", "Puré casero",
                "Hausgemachtes Püree"]
        for text in (*mash, "Tomatenpüree", "Purée de carottes"):       # alone it is made of potatoes
            db.run("DELETE FROM courses")
            self.side(text)
            self.assertEqual(warned("milk"), [text] if text in mash else [])

    def test_a_dish_chosen_later_takes_nobodys_rice(self):
        """The first day is computed again, now for four: what the other day needs stays on the list."""
        self.side("Reis")
        other = (dt.date.fromisoformat(self.d) + dt.timedelta(days=2)).isoformat()
        plan.course_add(other, "side", B, text="Reis")
        with mock.patch("plan.voters", return_value=["A", B]), mock.patch("plan.read_only", return_value=[]):
            self.assertEqual(shopping.compute([], start=self.d, days=3)["items"], ["Reis: 300 g"])
            self.dish(4)
            again = shopping.new_compute(["Reis: 300 g"], start=self.d, days=1)["items"]
        self.assertIn("Reis: 450 g", again)

    def test_mash_in_the_plan_warns_about_milk(self):
        """With and without the word for potatoes – but not what is mashed of something else."""
        for text in ("Kartoffelpüree", "Kartoffelbrei", "Kartoffelstampf", "Tomatenpüree", "Apfelbrei"):
            self.side(text)
        with mock.patch("plan.allergy_entries", return_value=[(B, "allergy", allergens.GROUPS["milk"])]):
            courses = plan.overview(self.d, 1)["days"][0]["courses"]
        self.assertEqual({c["title"]: c["fits_not"] for c in courses},
                         {"Kartoffelpüree": True, "Kartoffelbrei": True, "Kartoffelstampf": True,
                          "Tomatenpüree": False, "Apfelbrei": False})

    def test_computed_again_under_the_name_of_the_ai(self):
        """The AI wrote “Arroz” as “Reis” on the list: that entry is computed again, not taken for one added by hand."""
        self.dish(2)
        self.side("Arroz")
        real = ingredients.split
        with mock.patch("ingredients_ai.split", side_effect=lambda z, _scope="": real(z.replace("Arroz", "Reis"))):
            again = shopping.new_compute(self.bought(), start=self.d, days=1)["items"]
        self.assertEqual([t for t in again if "Reis" in t or "Arroz" in t], ["Reis: 150 g"])

    def test_computed_again_for_other_servings(self):
        """The line with the new amount is asked for before the old entry is looked for."""
        self.dish(2)
        self.side("Arroz")
        with mock.patch("ai.question_json", side_effect=german):
            had = self.bought()
            self.assertEqual([t for t in had if "Reis" in t], ["Reis: 150 g"])
            db.run("UPDATE recipes SET servings='4'")
            again = shopping.new_compute(had, start=self.d, days=1)["items"]
        self.assertEqual([t for t in again if "Reis" in t or "Arroz" in t], ["Reis: 300 g"])

    def test_a_fixed_amount_brings_nothing_back(self):
        """Rice of a later dish was unticked. “150 g Reis” of another day says how much of the entry is its own."""
        later = (dt.date.fromisoformat(self.d) + dt.timedelta(days=2)).isoformat()
        rid = db.save_recipe({"title": "Chili", "ingredients": ["200 g Reis", "2 Paprika"], "steps": ["Kochen."]})
        plan.suggest(later, rid, B)
        for text, again in (("150 g Reis", "Reis: 150 g"), ("Reis", "Reis: 350 g")):   # nobody knows: rather too much
            db.run("DELETE FROM courses")
            db.run("DELETE FROM shopped")
            self.side(text)
            db.run("INSERT INTO shopped (date, recipe_id) VALUES (?,?)", later, rid)
            with mock.patch("plan.persons", return_value=2):
                self.assertIn("Reis: 150 g", self.bought())
                self.assertEqual(sorted(shopping.new_compute(["Reis: 150 g", "2 Paprika"], start=self.d,
                                                             days=1)["items"]), ["2 Paprika", again], text)

    def test_what_was_bought_for_a_side_may_be_unknown(self):
        """The ready side is gone from the settings since; a starter was never multiplied: its share is known."""
        later, latest = ((dt.date.fromisoformat(self.d) + dt.timedelta(days=n)).isoformat() for n in (2, 3))
        rid = db.save_recipe({"title": "Chili", "ingredients": ["200 g Reis"], "steps": ["Kochen."]})
        plan.suggest(later, rid, B)
        self.save(("", "Reis", "20 g"))
        plan.course_add(latest, "side", B, text="150 g Reis")
        other = -db.one("SELECT id FROM courses WHERE date=?", latest)["id"]
        for kind, entry, left, again in (("side", "Reis: 40 g", [rid], "Reis: 200 g"),
                                         ("starter", "Reis: 150 g", [rid, other], "Reis: 150 g")):
            db.run("DELETE FROM courses WHERE date=?", self.d)
            db.run("DELETE FROM shopped")
            plan.course_add(self.d, kind, B, text="Reis")
            with mock.patch("plan.persons", return_value=2):
                self.bought()
                for key in left:
                    db.run("INSERT INTO shopped (date, recipe_id) VALUES (?,?)", later if key == rid else latest, key)
                if kind == "side":
                    self.save()
                self.assertEqual(shopping.new_compute([entry], start=self.d, days=1)["items"], [again], kind)
        self.save(("", "7-Korn-Brot", "1 Stück"))
        self.assertTrue(sides.amount_varies("7-Korn-Brot"))      # its number is no amount

    def step1(self, entity="todo.shopping"):
        me, asked = api.Caller(sidebar_who=B, safe_who=B, admin=True), {"start": self.d, "days": 1, "only_days": True}
        with mock.patch("api._items", return_value=entity), mock.patch.dict(os.environ, {"FOOODIE_VOTERS": B}):
            code, answer = api.handle(me, "POST", "/shopping", {}, asked)
        self.assertEqual(code, 200, answer)
        return answer

    def test_worked_out_again_from_the_card(self):
        """Another dish with other servings, then step 1 and 2 as the card sends them: replaced, own things stay."""
        self.dish(2)
        self.side("Reis")
        self.assertFalse(self.step1()["again"])
        had = [t.replace("150", "650") for t in self.bought()] + ["Seife"]        # half a kilo of it typed by hand
        self.assertTrue(self.step1()["again"])
        self.assertFalse(self.step1("einkaufsliste")["again"])                    # only added to
        self.assertFalse(self.step1(None)["again"])
        other = db.save_recipe({"title": "Chili", "ingredients": ["2 Paprika"], "steps": ["Kochen."], "servings": 6})
        plan.suggest(self.d, other, B)
        plan.fix(db.one("SELECT id FROM suggestions WHERE recipe_id=?", other)["id"], B)
        first = self.step1()
        chosen = ["%s|%s" % (t["date"], t["key"]) for t in first["days"] + first["already"]]
        preview = shopping.compute([], start=self.d, days=1, days_choice=chosen, remember=False)
        ticked = [p["name"] for g in preview["sections"] for p in g["post"]]
        again = shopping.new_compute(had, start=self.d, days=1, days_choice=chosen,
                                     classify=[*ticked, "shown:"])["items"]
        self.assertEqual(sorted(again), ["2 Paprika", "Reis: 450 g", "Seife"])

    def test_a_dish_no_longer_planned_can_still_come_off(self):
        self.dish(2)
        self.bought()
        other = db.save_recipe({"title": "Chili", "ingredients": ["2 Paprika"], "steps": ["Kochen."]})
        plan.suggest(self.d, other, B)
        plan.fix(db.one("SELECT id FROM suggestions WHERE recipe_id=?", other)["id"], B)
        self.assertEqual((self.step1()["already"], self.step1()["again"]), ([], True))

    def test_nothing_to_work_out_for_a_day_with_everything_at_home(self):
        """… while its dish is planned; another one chosen since still comes off."""
        self.dish(2)
        self.bought()
        with mock.patch("shopping.home_dates", return_value={self.d}):
            self.assertFalse(self.step1()["again"])
            db.run("DELETE FROM suggestions")
            self.assertTrue(self.step1()["again"])

    def test_computed_again_while_the_ai_is_away(self):
        self.dish(2)
        self.side("Reis")
        with mock.patch("ingredients_ai.prepare", side_effect=RuntimeError("away")) as prepare:
            shopping.new_compute([], start=self.d, days=1)
            self.assertEqual(prepare.call_count, 1)          # nothing of it is on the list: not asked for beforehand
            self.assertIn("Reis: 150 g", shopping.new_compute(["Reis: 150 g"], start=self.d, days=1)["items"])

    def test_used_up_as_it_was_bought(self):
        """What is bought is found again by the line with the amount: an AI may have renamed just that one."""
        self.dish(2)
        self.side("Arroz")
        with mock.patch("ingredients_ai.split", return_value=[]) as split:
            bought._used_by("reis", dt.date.fromisoformat(self.d))
        self.assertIn(mock.call("150 g Arroz", ""), split.call_args_list)

    def test_used_up_under_the_name_it_was_bought_under(self):
        """Bought as “Reis”, then the dish is for more people: found without asking the AI, also after a restart."""
        self.dish(2)
        self.side("Arroz")
        with mock.patch("ai.question_json", side_effect=german) as ai:
            self.bought()
            db.run("UPDATE recipes SET servings='4'")
            self.forget()
            self.assertTrue(bought._used_by("reis", dt.date.fromisoformat(self.d)))
            self.assertIn("Reis: 300 g", self.bought_anew())
        self.assertEqual(ai.call_count, 1)

    def bought_anew(self):
        db.run("DELETE FROM shopped")
        return self.bought()

    def test_the_amount_of_another_line(self):
        """What a line takes over from one with another amount – and what it does not."""
        key = ingredients_ai._target()
        ingredients_ai._loaded.add(key)
        ingredients_ai._cache.update({("2 kg Zxq", key): "2 kg Reis", ("2 Zxr", key): "Reis", ("2 Zxs", key): "2 Zxs",
                                      ("ca. Zxt", key): "Reis", ("0 Zxv", key): "2 Reis",
                                      ("2 x 200 g Zxw", key): "2 x 200 g Reis",
                                      ("2 g Zxu", "other"): "2 g Reis"})
        for line, name, amount in (("500 g Zxq", "zxq", 500), ("3 kg Zxq", "reis", 3000), ("3 Zxr", "zxr", 3),
                                   ("3 Zxs", "zxs", 3), ("Zxt", "zxt", None), ("3 Zxv", "zxv", 3),
                                   ("3 x 200 g Zxw", "reis", 600),
                                   ("1,5 x 200 g Zxw", "reis", 300),
                                   ("3 g Zxu", "zxu", 3),
                                   ("3 kg rote Zxq", "rote zxq", 3000), ("## 3 kg Zxq", None, None)):
            with self.subTest(line):
                found = [(x["name"], x["amount"], x["original"]) for x in ingredients_ai.split(line)]
                self.assertEqual(found, [(name, amount, line)] if name else [])
        self.assertNotEqual(ingredients_ai.split("1.5.2 x 200 g Zxw")[0]["name"], "reis")   # an amount not understood
        ingredients_ai._cache[("2 kg Zxq", key + "|r1")] = "2 kg Reis"
        self.assertEqual(ingredients_ai.split("3 kg Zxq", "r1")[0]["name"], "zxq")     # a recipe: only its own line
        # an answer that left the line as it was says nothing about another amount: the AI is asked
        db.run("INSERT INTO ingredient_line_cache (raw, language, new, ts) VALUES (?,?,?,?)", "2 Zxs", key, "2 Zxs",
               time.time())
        with mock.patch("ai.question_json", side_effect=german) as ai:
            ingredients_ai.prepare(["3 Zxs"])
        self.assertEqual(ai.call_count, 1)

    def test_another_day_computed_again(self):
        """The side of a later day keeps its share, though its amount per person has changed."""
        later = (plan.today() + dt.timedelta(days=2)).isoformat()
        for day, title, line in ((self.d, "Milchreis", "100 g Reis"), (later, "Gulasch", "500 g Rindergulasch")):
            plan.suggest(day, db.save_recipe({"title": title, "ingredients": [line], "steps": ["Kochen."],
                                              "servings": 2}), B)
        plan.course_add(later, "side", B, text="Arroz")
        with mock.patch("ai.question_json", side_effect=german):
            had = shopping.compute([], start=self.d, days=2)["items"]
            self.assertIn("Reis: 250 g", had)
            self.save(("🍚", "Arroz", "0,125 kg"))        # in another unit: only the AI knows the name
            again = shopping.new_compute(had, start=self.d, days=1)["items"]
        self.assertEqual([t for t in again if "Reis" in t or "Arroz" in t], ["Reis: 350 g"])

    def test_past_days_are_not_asked_for(self):
        past = (plan.today() - dt.timedelta(days=1)).isoformat()
        for day in (past, self.d):
            plan.course_add(day, "side", B, text="Arroz " + ("alt" if day == past else "neu"))
            key = db.one("SELECT MAX(id) n FROM courses")["n"]
            db.run("INSERT INTO shopped VALUES (?,?,0)", day, -key)
        with mock.patch("ingredients_ai.prepare") as prepare:
            shopping._name_sides([])
        prepare.assert_called_once_with(["Arroz neu"])

    def test_mashed_potatoes_hold_milk_in_every_language(self):
        mash = [names for emoji, _amount, names in sides.DEFAULT if emoji == "🥣"][0]
        for name in (*mash, "Kartoffelbrei", "Kartoffelstampf", "Puré de papas", "Stamppot", "Erdapfelpüree",
                     "Écrasé de pommes de terre", "Aardappel puree", "Kartoffel-Püree", "Kartoffel Stampf",
                     "Süßkartoffel-Püree", "Püree aus Kartoffeln", "Mashed sweet potatoes", "Puree di patate"):
            self.assertTrue(allergens.GROUPS["milk"].hits(name), name)

    def test_the_potato_masher_holds_no_milk(self):
        for step in ("Mit dem Kartoffelstampfer zerdrücken.", "Use a potato masher.",
                     "Mash potatoes with a fork and olive oil."):
            self.assertFalse(allergens.GROUPS["milk"].hits(step), step)

    def test_noodles_in_every_language(self):
        gluten = allergens.GROUPS["gluten"]
        for name in ("Nudeln", "Noodles", "Nouilles", "Fideos", "Espaguetis", "Noedels", "Eiernoedels"):
            self.assertTrue(gluten.hits(name), name)
        for name in ("Reisnudeln", "Nouilles de riz", "Rijstnoedels", "Glasnoedels"):
            self.assertFalse(gluten.hits(name), name)


class Interface(Base):
    def test_only_administrators_change_the_list(self):
        code, now = self.ingress(A, "/api/sides")
        self.assertEqual((code, len(now["sides"])), (200, 8))
        self.assertEqual(self.ingress(A, "/api/sides", admin=False), (code, now))     # everybody sees the buttons
        self.assertEqual(self.as_device(A, "/api/sides"), (code, now))
        new = {"sides": [{"emoji": "🌽", "name": "Mais", "amount": ""}], "revision": now["revision"]}
        self.assertEqual(self.as_device(A, "/api/sides", new)[0], 400)
        self.assertEqual(self.ingress(A, "/api/sides", new, admin=False)[0], 400)
        self.assertEqual(self.ingress(A, "/api/sides", dict(new, sides=[{}]))[0], 400)
        self.assertEqual(len(sides.listing()["sides"]), 8)
        self.assertEqual(self.ingress(A, "/api/sides", new)[1]["sides"], new["sides"])


if __name__ == "__main__":
    unittest.main()
