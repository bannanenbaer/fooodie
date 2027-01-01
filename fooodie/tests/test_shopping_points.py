# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The shopping list read back and computed again: one product stays one entry, meals not computed again keep their share."""
import datetime as dt
import time
import unittest
from unittest import mock

import ai
import api
import db as db
import i18n
import ingredients
import pantry
import plan
import preferences
import prep
import settings
import shopping
from tests.test_bought import B, Base, recipe

TODAY = dt.date(2026, 12, 21)


def day(n):
    return (TODAY + dt.timedelta(days=n)).isoformat()


def fill(*lines):
    """The lines as the list writes them."""
    return [e["text"] for e in ingredients.summarize([x for z in lines for x in ingredients.split(z)])]


def names(line):
    return [x["name"] for x in ingredients.split(line)]


class ReadBack(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.apply, None)

    def test_every_product_of_the_catalogue_adds_up_and_stays_itself(self):
        # “2 leche de coco” was “2 leches” (milk) at the next fill, “2 mozzarelle” became “2 mozzarelli”, and
        # “1 Apfel” stood beside “2 Äpfel”
        for language in ingredients.CATALOG_LANGUAGES:
            i18n.apply(language)
            words = [w for key, e in ingredients.K.items() for w in dict.fromkeys([key, *e["w"]])
                     if (ingredients.entry_language(e) == language or language in (e.get("spr") or {}))
                     and (language, w) != ("de", "eieren") and " para " not in w]      # Dutch; cut at “para” (“for”)
            self.assertGreater(len(words), 70)
            for w in words:
                with self.subTest(language=language, word=w):
                    one, two = fill("1 " + w), fill("2 " + w)
                    self.assertEqual((names(one[0]), names(two[0])), (names("1 " + w), names("1 " + w)))
                    self.assertEqual(len(fill(*one, *two)), 1)
                    twice = fill(*two)
                    self.assertEqual(fill(*twice), twice)

    def test_some_of_them_in_words(self):
        for language, lines, text in (("de", ("1 Apfel", "2 Äpfel"), "3 Äpfel"), ("de", ("1 Karotte", "2 Karotten"), "3 Karotten"),
                                      ("de", ("1 Dose Tomate", "1 Dose Tomaten"), "2 Dosen Tomate"), ("de", ("2 Gläser Pesto",), "2 Gläser Pesto"),
                                      ("en", ("1 bread", "2 loaves"), "3 loaves"), ("en", ("2 stock cubes",), "2 stock cubes"),
                                      ("en", ("2 cloves", "3 cloves, crushed"), "Cloves"), ("en", ("2 pomegranate",), "2 pomegranates"),
                                      ("es", ("2 leche de coco",), "2 leche de coco"), ("it", ("1 banana", "2 banane"), "3 banane"),
                                      ("fr", ("1 oignon rouge", "2 oignons rouges"), "3 oignons rouges")):
            with self.subTest(lines):
                i18n.apply(language)
                self.assertEqual(fill(*lines), [text])
                self.assertEqual(fill(text), [text])

    def test_other_products_with_the_plural_in_their_name_stay(self):
        # independent review: “chou” must not swallow the Brussels sprouts, nor English the German chillies
        for language, line, name in (("de", "2 Chilischoten", "chilischote"), ("de", "2 Kürbisse", "kürbis"), ("fr", "2 choux", "chou"),
                                     ("fr", "500 g choux de Bruxelles", "choux de bruxelles"), ("fr", "2 choux-raves", "choux-raves"),
                                     ("it", "300 g cavoli di Bruxelles", "cavoli di bruxelles"), ("nl", "2 rode kolen", "rode kolen"),
                                     ("es", "4 panes de pita", "pita")):
            with self.subTest(line):
                i18n.apply(language)
                self.assertEqual(names(line), [name])
        i18n.apply("de")
        self.assertEqual(fill("1 Chilischote", "2 Chilischoten"), ["3 Chilischoten"])

    def test_a_loaf_of_something_else_is_no_bread(self):
        i18n.apply("en")
        for line, text in (("1 meat loaf", "1 meat loaf"), ("2 meat loaves", "2 meat loaves"), ("1 ham loaf", "1 ham loaf")):
            with self.subTest(line):
                self.assertEqual(fill(line), [text])
                self.assertEqual(fill(text), [text])
                self.assertEqual(ingredients.section(names(line)[0]), ingredients.MEAT)
        self.assertEqual(fill("1 meat loaf", "2 meatloaves", "1 meat-loaf"), ["4 meat loaves"])
        for line in ("1 loaf", "1 crusty loaf", "1 loaf of sourdough bread", "2 loaves of bread"):
            with self.subTest(line):
                self.assertEqual(names(line), ["bread"])


class OneForm(Base):
    def test_stored_names_follow_once(self):
        pantry.setup()
        db.run("INSERT INTO pantry VALUES ('äpfel',1,0), ('kürbisse',1,0), ('loaves',NULL,2), ('bread',0,1), ('salz',1,0)")
        db.run("INSERT INTO stock (ingredient, amount) VALUES ('äpfel',3), ('banane',1)")
        db.run("INSERT INTO min_stock VALUES ('äpfel',2,'stk'), ('apfel',5,'stk')")
        db.run("INSERT INTO fresh_later VALUES (?,1,'loaves','Toast',0,'en')", day(5))
        for _x in range(2):                                                   # the next start changes nothing more
            pantry.setup()
            self.assertEqual({r["name"]: (r["staple"], r["used_up"]) for r in db.rows("SELECT * FROM pantry")},
                             {"apfel": (1, 0), "kürbis": (1, 0), "bread": (0, 2), "salz": (1, 0)})
            self.assertEqual([r["ingredient"] for r in db.rows("SELECT * FROM stock")], ["apfel", "banane"])
            self.assertEqual([(r["ingredient"], r["amount"]) for r in db.rows("SELECT * FROM min_stock")], [("apfel", 5)])
            self.assertEqual([r["name"] for r in db.rows("SELECT * FROM fresh_later")], ["bread"])


class OfTwoPurchases(Base):
    def test_the_one_that_covers_more_days_stays(self):
        pantry.setup()
        early, late = "2026-12-27", "2027-01-03"
        for old, now, left in (((3, late), (2, early), (3, late)), ((3, early), (2, late), (2, late)), ((None, late), (2, late), (None, late)),
                               ((3, late), (None, late), (None, late)), ((3, late), (2, late), (2, late)), ((3, late), None, (3, late))):
            with self.subTest(old=old, now=now):
                db.run("DELETE FROM bought")
                for name, row in (("äpfel", old), ("apfel", now)):
                    if row:
                        db.run("INSERT INTO bought (name, amount, unit, day, until) VALUES (?,?,'',?,?)", name, row[0], "2026-12-21", row[1])
                pantry._one_form()
                self.assertEqual([(r["name"], r["amount"], r["until"]) for r in db.rows("SELECT * FROM bought")], [("apfel", *left)])


class Rebuild(Base):
    def setUp(self):
        super().setUp()
        for p in (mock.patch.object(plan, "today", return_value=TODAY),
                  mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI"))):
            p.start()
            self.addCleanup(p.stop)
        self.stew = recipe("Eintopf", ["1 kg Kartoffeln", "200 g Speck"])
        self.gratin = recipe("Gratin", ["2 kg Kartoffeln", "200 g Käse"])
        plan.suggest(day(2), self.stew, B)
        plan.suggest(day(9), self.gratin, B)

    def shopped(self):
        return [(r["date"], r["recipe_id"]) for r in db.rows("SELECT * FROM shopped ORDER BY date, recipe_id")]

    def test_a_meal_after_the_period_keeps_its_share(self):
        first = shopping.compute([], start=day(0), days=14)["items"]
        self.assertIn("Kartoffeln: 3 kg", first)
        again = shopping.new_compute([*first, "Kaffee"], start=day(0), days=7, classify=["kartoffel", "speck"])
        self.assertEqual(sorted(again["items"]), sorted([*first, "Kaffee"]))
        self.assertEqual(again["descriptions"]["Kartoffeln: 3 kg"], "für Eintopf · Gratin")
        self.assertEqual(self.shopped(), [(day(2), self.stew), (day(9), self.gratin)])

    def test_a_partial_choice_leaves_the_other_meals(self):
        first = shopping.compute([], start=day(0), days=14)["items"]
        for choice in ([day(2)], ["%s|%d" % (day(2), self.stew)]):
            again = shopping.new_compute(first, start=day(0), days=14, days_choice=choice)
            self.assertEqual(sorted(again["items"]), sorted(first))
            self.assertEqual(self.shopped(), [(day(2), self.stew), (day(9), self.gratin)])

    def test_a_replaced_dish_goes_and_the_new_one_comes(self):
        # independent review: the row of the dish that was on that day before is in no choice
        first = shopping.compute([], start=day(0), days=3)["items"]
        new = recipe("Pfanne", ["300 g Tofu"])
        db.run("UPDATE suggestions SET recipe_id=? WHERE date=?", new, day(2))
        items = shopping.new_compute([*first, "Kaffee"], start=day(0), days=7, days_choice=["%s|%d" % (day(2), new)])["items"]
        self.assertEqual(sorted(items), ["Kaffee", "Tofu: 300 g"])
        self.assertEqual(self.shopped(), [(day(2), new)])

    def test_what_was_unticked_is_not_put_back(self):
        # independent review: the entry held one meal's amount only – the other's was unticked when the list was made
        for one, two, once, both in (("200 ml Sahne", "400 ml Sahne", "1 Becher Sahne (je 200 ml)", "3 Becher Sahne (je 200 ml)"),
                                     ("5 Kartoffeln", "2 kg Kartoffeln", "Kartoffeln: 500 g", "Kartoffeln: 2,5 kg"),
                                     ("160 g Zwiebeln", "5 Zwiebeln", "2 Zwiebeln", "7 Zwiebeln"), ("Salz", "1 Prise Salz", "Salz", "Salz")):
            with self.subTest(one):
                db.run("DELETE FROM suggestions")
                db.run("DELETE FROM shopped")
                plan.suggest(day(1), recipe("Eins " + one, [one]), B)
                plan.suggest(day(6), recipe("Zwei " + two, [two]), B)
                first = shopping.compute([], start=day(0), days=7)["items"]
                self.assertEqual(first, [both])
                self.assertEqual(shopping.new_compute(first, start=day(0), days=7, days_choice=[day(1)])["items"], [both])
                self.assertEqual(shopping.new_compute([once], start=day(0), days=7, days_choice=[day(1)])["items"], [once])

    def test_an_entry_never_gets_smaller_than_it_was(self):
        # independent review: a share that did not fit whole was dropped, although the meal still needs it
        for lines, entry, after in ((("200 g Kartoffeln", "800 g Kartoffeln"), "Kartoffeln: 600 g", "Kartoffeln: 600 g"),       # edited since
                                    (("100 g Kartoffeln", "1 kg Kartoffeln", "2,5 kg Kartoffeln"), "Kartoffeln: 2,6 kg", "Kartoffeln: 2,6 kg"),
                                    (("1 kg Kartoffeln", "2 kg Kartoffeln"), "Kartoffeln: 1,5 kg", "Kartoffeln: 1,5 kg"),       # lowered by hand
                                    (("1 kg Kartoffeln", "2 kg Kartoffeln"), "Kartoffeln", "Kartoffeln: 3 kg"),                 # no amount in it
                                    (("1 kg Reis", "2 Tassen Reis"), "Reis: 1 kg + 2 Tassen", None)):                           # in several units
            with self.subTest(entry, lines=lines):
                db.run("DELETE FROM suggestions")
                db.run("DELETE FROM shopped")
                for i, z in enumerate(lines):
                    plan.suggest(day(1 + i), recipe("%d %s" % (i, z), [z]), B)
                whole = shopping.compute([], start=day(0), days=7)["items"]
                again = shopping.new_compute([entry], start=day(0), days=7, days_choice=[day(1)])["items"]
                self.assertEqual(again, [after] if after else whole)

    def test_a_meal_that_is_new_or_bigger_takes_nobodys_share(self):
        # independent review: the new meal's amount used up the room of the one not chosen
        for how, after in (("new", "Kartoffeln: 1,1 kg"), ("replaced", "Kartoffeln: 1,1 kg"), ("edited", "Kartoffeln: 1,2 kg"),
                           ("unticked before", "Kartoffeln: 600 g")):
            with self.subTest(how):
                db.run("DELETE FROM suggestions")
                db.run("DELETE FROM shopped")
                one = recipe("Eins " + how, ["200 g Kartoffeln"])
                plan.suggest(day(1), one, B)
                plan.suggest(day(6), recipe("Zwei " + how, ["400 g Kartoffeln"]), B)
                entry = shopping.compute([], start=day(0), days=7)["items"]
                self.assertEqual(entry, ["Kartoffeln: 600 g"])
                choice = [day(1), day(2)]
                if how == "new":
                    plan.suggest(day(2), recipe("Neu", ["500 g Kartoffeln"]), B)
                elif how == "replaced":
                    db.run("UPDATE suggestions SET recipe_id=? WHERE date=?", recipe("Statt", ["700 g Kartoffeln"]), day(1))
                elif how == "edited":
                    db.run("UPDATE recipes SET ingredients=? WHERE id=?", '["800 g Kartoffeln"]', one)
                else:
                    entry = ["Kartoffeln: 400 g"]
                self.assertEqual(shopping.new_compute(entry, start=day(0), days=7, days_choice=choice)["items"], [after])

    def test_an_entry_in_two_units_keeps_both(self):
        # independent review: every fill cut what stood behind the “+”
        for language, entry in (("de", "Reis: 200 g + 2 Tassen"), ("de", "Petersilie: 2 EL + 1 Bund"), ("en", "Parsley: 2 tbsp + 1 bunch"),
                                ("de", "Tee: Kanne + 2 Tassen"), ("de", "2 Sorten: 1 + 2")):      # not in our words: as it is
            with self.subTest(entry):
                i18n.apply(language)
                self.addCleanup(i18n.apply, "de")
                first = shopping.compute([entry], start=day(0), days=0)["items"]
                self.assertEqual(shopping.compute(first, start=day(0), days=0)["items"], first)
                if "Sorten" not in entry and "Kanne" not in entry:
                    self.assertEqual(first, [entry])
                    self.assertEqual(shopping.fresh_due([entry])["items"], [entry])
        i18n.apply("de")
        db.run("DELETE FROM suggestions")
        plan.suggest(day(1), recipe("Neu", ["200 g Reis"]), B)
        self.assertEqual(shopping.new_compute(["Reis: 100 g + 2 Tassen"], start=day(0), days=7)["items"], ["Reis: 300 g + 2 Tassen"])

    def test_equally_likely_means_put_back(self):
        # two meals with the same amount, one of them unticked: nobody knows which – rather too much
        db.run("DELETE FROM suggestions")
        plan.suggest(day(1), recipe("Eins", ["200 g Kartoffeln"]), B)
        plan.suggest(day(6), recipe("Zwei", ["200 g Kartoffeln"]), B)
        shopping.compute([], start=day(0), days=7)
        self.assertEqual(shopping.new_compute(["Kartoffeln: 200 g"], start=day(0), days=7, days_choice=[day(1)])["items"], ["Kartoffeln: 400 g"])

    def test_a_share_not_computed_now_takes_no_room(self):
        # the first meal's cream is unticked again: the entry was the second meal's alone
        plan.suggest(day(1), recipe("Eins", ["200 ml Sahne"]), B)
        plan.suggest(day(6), recipe("Zwei", ["400 ml Sahne"]), B)
        shopping.compute([], start=day(0), days=7)
        entry = "2 Becher Sahne (je 200 ml)"
        self.assertEqual(shopping.new_compute([entry], start=day(0), days=7, days_choice=[day(1)], classify=[])["items"], [entry])

    def test_nothing_is_put_back_that_is_not_needed(self):
        settings.current["home_days"] = True
        first = shopping.compute([], start=day(0), days=14)["items"]
        for sql, args in (("INSERT INTO left_out VALUES (?,?,'kartoffel')", (day(9), self.gratin)),          # was at home
                          ("INSERT INTO fresh_later VALUES (?,?,'kartoffel','Gratin',0,'de')", (day(9), self.gratin)),   # comes later
                          ("INSERT INTO home_days VALUES (?,?,?,0)", (day(9), plan.meals_of(day(9)), B)),     # everything there
                          ("INSERT INTO bought VALUES ('kartoffel',NULL,NULL,?,?)", (day(3), day(20))),
                          ("INSERT INTO pantry VALUES ('kartoffel',1,0)", ()),
                          ("DELETE FROM suggestions WHERE date=?", (day(9),))):                              # no longer planned
            with self.subTest(sql):
                db.run("SAVEPOINT here")
                db.run(sql, *args)
                items = shopping.new_compute(first, start=day(0), days=7, days_choice=[day(2)])["items"]
                self.assertFalse([x for x in items if "3 kg" in x], items)
                db.run("ROLLBACK TO here")
                db.run("RELEASE here")


class OnlySorted(Base):
    def setUp(self):
        super().setUp()
        p = mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI"))
        p.start()
        self.addCleanup(p.stop)

    def test_no_amount_changes(self):
        # Benno's automation sorts after every entry typed by hand: nothing is converted, rounded, shortened or lost
        for entry in ("300 ml Sahne", "3 Kartoffeln", "800 g Zwiebeln", "10 g Pfeffer", "2 Äpfel (rote)", "Reis: 200 g + 2 Tassen",
                      "Salz und Pfeffer", "Für die Party:", "## Party", "2-3 Möhren", "REWE Butter 250 g", "1/2 Gurke", "Geschenk für Oma", "2 kg mehl"):
            with self.subTest(entry):
                self.assertEqual(shopping.resort([entry])["items"], [entry])
                self.assertEqual(shopping.resort(["Klopapier", entry, "2 Eier"])["items"].count(entry), 1)

    def test_by_section_and_together_where_it_is_exact(self):
        self.assertEqual(shopping.resort(["Hackfleisch: 500 g", "2 Äpfel", "Party:", "1 Apfel"])["items"], ["3 Äpfel", "Hackfleisch: 500 g", "Party:"])
        for lines, now in ((["500 g Mehl", "Mehl: 1 kg"], ["Mehl: 1,5 kg"]), (["Milch", "Milch"], ["Milch"]),
                           (["Milch", "2 l Milch"], None), (["2 Äpfel (rote)", "1 Apfel"], None), (["3 Kartoffeln", "2 Kartoffeln"], None),
                           (["300 ml Sahne", "1 Becher Sahne"], None), (["1 Prise Zimt", "2 Prisen Zimt"], None),
                           (["Salz und Pfeffer", "Salz"], None)):
            with self.subTest(lines):
                self.assertEqual(shopping.resort(lines)["items"], now or lines)
                self.assertEqual(shopping.resort(lines, merge=False)["items"], lines)

    def test_the_call_of_the_automation(self):
        # through the route's function: also what is below its minimum comes along
        db.run("INSERT INTO pantry VALUES ('butter',0,1)")
        lists = []

        def write(entity, items, written, fill, sorting):
            lists.append((items(["3 Kartoffeln", "2 Eier", "300 ml Sahne"])["items"], fill))
            return {"items": lists[-1][0], "days": [], "left_out": []}
        with mock.patch.object(api.ha, "available", return_value=True), mock.patch.object(api, "_items", return_value="todo.x"), \
                mock.patch.object(api.ha, "shopping_list_new", write):
            self.assertEqual(api.shopping_fill(only_sort=True, days=7, new=True)["entries"], 4)
        items, fill = lists[0]
        self.assertFalse(fill)
        self.assertEqual({"3 Kartoffeln", "2 Eier", "300 ml Sahne"} - set(items), set())
        self.assertTrue([x for x in items if "Butter" in x])


class FrozenBesideFresh(Base):
    def test_each_line_stands_in_its_own_section(self):
        lines = ["TK-Spinat: 200 g", "Spinat: 300 g", "2 Äpfel", "Fischstäbchen", "Milch"]
        for order in (lines, lines[::-1]):
            res = shopping.resort(order)
            self.assertEqual(sorted(res["items"]), sorted(lines))                     # nothing added up, nothing lost
            sections = {g["name"]: g["entries"] for g in res["sections"]}
            self.assertEqual(sections["Tiefkühl"], ["Fischstäbchen", "TK-Spinat: 200 g"])
            self.assertIn("Spinat: 300 g", sections["Obst & Gemüse"])
            names = [name for name in ingredients.SECTIONS if name in sections]
            self.assertEqual(list(sections), names)                                   # in the order of the supermarket
        res = shopping.resort(["TK-Spinat: 200 g", "Spinat: 300 g"])                  # no other frozen product yet
        self.assertEqual([g["name"] for g in res["sections"]], ["Obst & Gemüse", "Tiefkühl"])
        (section,) = shopping.resort(["200 g TK-Rinderhack", "200 g gemischtes TK-Hack"])["sections"]
        self.assertEqual(section["name"], "Tiefkühl")


class Merged(Base):
    def setUp(self):
        super().setUp()
        p = mock.patch.object(plan, "today", return_value=TODAY)
        p.start()
        self.addCleanup(p.stop)
        settings.current.update(fresh_later=True, fresh_days=2)

    def held(self):
        return sorted((r["recipe_id"], r["name"]) for r in db.rows("SELECT * FROM fresh_later"))

    def test_held_back_things_follow_the_kept_recipe(self):
        keep = recipe("Curry", ["500 g Hähnchenbrust", "200 ml Sahne", "1 Bund Koriander", "1 Zwiebel"])
        away = recipe("Curry 2", ["500 g Putenbrust", "200 ml Sahne", "1 Bund Koriander"])
        plan.suggest(day(5), away, B)
        course = plan.course_add(day(6), "side", B, recipe_id=away)
        key = -db.one("SELECT id FROM courses")["id"]
        self.assertTrue(course)
        poultry = names("500 g Putenbrust")[0]
        for k in (away, key):                                     # coriander was unticked: wanted at once, it is on the list
            for n in (poultry, "sahne"):
                db.run("INSERT INTO fresh_later VALUES (?,?,?,'Curry 2',0,'de')", day(5 if k == away else 6), k, n)
        preferences.merge(keep, away)
        self.assertEqual(self.held(), sorted([(keep, "hähnchenbrust"), (keep, "sahne"), (key, "hähnchenbrust"), (key, "sahne")]))
        with mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=3)):
            parts, _done, _sent = shopping._held(shopping._due_rows())
        self.assertEqual({x["name"] for x in parts}, {"hähnchenbrust", "sahne"})


class Rewritten(Base):
    def test_an_entry_in_two_units_is_prepared_as_it_is_read(self):
        """The AI's wording is remembered per line: “Ryż: 200 g + 2 Tassen” is looked up as two of them."""
        with mock.patch.object(shopping.ingredients_ai, "prepare") as prepare:
            shopping.compute(["Ryż: 200 g + 2 Tassen", "Milch: 1 l"], start="2026-12-21", days=1)
        self.assertEqual(prepare.call_args.args[0][""], ["Ryż: 200 g", "Ryż: 2 Tassen", "Milch: 1 l"])


class Choice(Base):
    def test_too_many_are_named_as_such(self):
        self.assertIsNone(api._days_choice({}))
        self.assertEqual(api._days_choice({"days_choice": ["x"] * 400}), ["x"] * 400)
        with self.assertRaisesRegex(plan.Error, "400"):
            api._days_choice({"days_choice": ["x"] * 401})
        with self.assertRaisesRegex(plan.Error, "tage_wahl"):
            api._days_choice({"days_choice": "x"})


class Jars(unittest.TestCase):
    def test_the_liquid_stays_when_it_comes_from_elsewhere(self):
        for lines in (["1 jar pickles in oil", "2 tbsp brine from the pickles"], ["1 jar pickles, no brine", "brine from the pickles"],
                      ["1 Glas Honig; Oliven", "3 EL Einlegeflüssigkeit"],
                      ["1 Glas Gewürzgurken", "100 ml Aquafaba, 2 EL Gurkenwasser"],
                      *[["1 jar pickles (%s)" % note, "2 tbsp brine from the pickles"] for note in (
                          "in oil", "in extra-virgin olive oil", "in sunflower or olive oil", "marinated in garlic and olive oil", "oil-cured",
                          "mit Öl", "in Sonnenblumen- oder Olivenöl", "in coarse salt", "in Meersalz", "no brine")],
                      ["1 Glas Honig; Oliven)", "3 EL Einlegeflüssigkeit"],
                      ["200 g olives (from a jar in oil)", "50 ml brine from the olives"],
                      *[["1 jar olives (%s)" % note, "50 ml brine from the olives"] for note in (
                          "in oil or capers", "with garlic or peppers in oil", "green or black olives in oil", "or in oil",
                          "or in oil with peppers", "or whole and pitted, in oil", "or garlic and onions, in oil", "oder klein wie Kapern, in Öl",
                          "or plain and no peppers, in oil", "or without peppers, in oil", "or capers; both in oil",
                          "pitted or whole olives, no brine", "mit Mandeln oder Paprika gefüllt, in Olivenöl")],
                      ["250 g Hummus (aus Olivenöl und Kichererbsen aus der Dose)", "100 ml Aquafaba"],
                      ["250 g Hummus aus Kichererbsen (aus Wasser und 1 Glas Tahin)", "100 ml Aquafaba"],
                      ["250 g Hummus (from water and a can of chickpeas)", "100 ml aquafaba"],
                      ["250 g Hummus (aus Kichererbsen aus der Dose)", "100 ml Aquafaba"]):
            with self.subTest(lines):
                self.assertEqual(prep.to_buy(lines), lines)

    def test_and_goes_when_the_jar_brings_it(self):
        for jar, liquid in (("1 jar pickles", "2 tbsp brine from the pickles"), ("1 can corn", "2 tbsp brine from the corn"),
                            ("1 jar pickles, do not drain", "2 tbsp brine from the pickles"), ("1 can corn, no salt added", "brine from the corn"),
                            ("1 jar pickles (for the dressing)", "2 tbsp brine from the pickles"),
                            ("1 jar pickles (in water with salt)", "2 tbsp brine from the pickles"),
                            ("200 g Oliven (entsteint; im Glas)", "3 EL Einlegeflüssigkeit"),
                            ("1 Glas Gurken; abgetropft", "3 EL Einlegeflüssigkeit"), ("Gurken (aus dem Glas)", "2 EL Gurkenwasser"),
                            ("200 g olives (from a jar in brine)", "50 ml brine from the olives"),
                            ("200 g Oliven (aus dem Glas in Salzlake)", "3 EL Einlegeflüssigkeit"),
                            *[("1 jar pickles (%s)" % note, "50 ml brine from the pickles") for note in (
                                "or capers in oil", "or pitted black olives in oil", "or garlic and herb olives in oil",
                                "oder entsteinte schwarze griechische Oliven in Öl",
                                "alternativ: sun-dried black olives in oil")],
                            ("1 Dose Kichererbsen", "100 ml Kichererbsenwasser/Aquafaba"),
                            ("1 Dose Kichererbsen", "100 ml Kichererbsenwasser (Aquafaba)")):
            with self.subTest(liquid, jar=jar):
                self.assertEqual(prep.to_buy([jar, liquid]), [jar])

    def test_the_brine_of_corn_stays_off_only_with_corn_from_a_can_or_jar(self):
        """The same in German and English, also mixed. When in doubt the brine is on the list."""
        brines = ("2 EL Lake vom Mais", "2 EL Maislake", "2 EL Abtropfwasser vom Mais",
                  "2 EL Lake vom Mais für das Dressing", "2 tbsp brine from the corn", "2 tbsp corn brine",
                  "2 tbsp brine from the can of corn")
        for corn, brought in (("1 Dose Mais", True), ("1 Glas Gemüsemais", True), ("200 g Mais (aus der Dose)", True),
                              ("1 can corn", True), ("1 jar sweet corn, drained", True), ("200 g canned corn", True),
                              ("200 g corn (canned)", True), ("200 g corn from a can", True),
                              ("200 g corn, canned", True),
                              ("200 g Mais, aus der Dose", True), ("corn (not canned)", False),
                              ("200 g Mais (nicht aus der Dose)", False),
                              ("1 15-oz can corn", True), ("1 can corn, drained and rinsed", True),
                              ("1 Dose Mais und 1 Dose Bohnen", True),
                              ("200 g Mais und 1 Dose Bohnen", False), ("corn and canned beans", False),
                              ("Mais, Dosentomaten", False), ("1 can corn or 2 cups corn kernels", False),
                              ("1 Dose Mais (oder selbst gekocht)", False), ("1 can cream corn", False),
                              ("300 g TK-Mais", False), ("1 bag frozen corn", False), ("2 Maiskolben", False),
                              ("2 ears of corn", False), ("200 g Mais", False), ("200 g corn", False),
                              ("canned or frozen corn", False), ("1 Dose Mais oder 300 g TK-Mais", False),
                              ("1 Dose Mais und 200 g TK-Mais-Körner", False),
                              ("200 g corn in canned tomato sauce", False), ("200 g Mais in Dosentomaten", False),
                              ("200 g corn in jarred salsa", False), ("200 g corn from canned soup", False),
                              ("1 can tomato corn", False), ("1 can corn kernels in water, drained", True),
                              ("1 Dose Bio-Mais à 285 g, abgetropft", True), ("1 Dose Mais (in Salzlake)", True),
                              ("1 can whole kernel corn", True), ("1 Dose/n Mais", True), ("1 kl. Dose Mais", True),
                              ("1 can corn, no water added", False), ("200 g Mais in einer Dose Wasser", False),
                              ("1 can corn, no added salt", True), ("200 g corn in 1 can water", False),
                              ("1 can corn, vacuum packed", False), ("1 Dose Mais (vakuumverpackt)", False),
                              ("1 can candy corn", False), ("1 Glas eingelegter Mais", False),
                              ("1 Dose Mais (in Sahnesauce)", False), ("1 can corn with peppers", False),
                              ("1 can corn and 200 g frozen corn-kernels", False),
                              ("1 can corn and 1 fresh tomato", True), ("1 can corn, 300 g frozen peas", True),
                              ("1 can corn and 1 tomato (fresh)", True), ("1 can corn, frozen", False),
                              ("1 can corn (creamed, sweet)", False), ("1 can corn and 2 ears of corn", False),
                              ("1 can creamed corn", False), ("1 can corn chowder", False),
                              ("1 can corn, preferably frozen", False), ("1 Dose Mais, lieber frisch", False),
                              ("1 can corn, drained and frozen", False), ("1 can corn, in cream", False),
                              ("fresh, canned corn", False), ("1 can corn & 2 cobs", False),
                              ("1 Dose Mais und 1 frischer Maiskolben", False), ("1 Dose Mais, vom Kolben", False),
                              ("1 Dose Kichererbsen", False), ("1 Glas Gewürzgurken", False)):
            for brine in brines:
                with self.subTest(corn, brine=brine):
                    self.assertEqual(prep.to_buy([corn, brine]), [corn] if brought else [corn, brine])
        for brine in brines:                                        # no corn at all
            self.assertEqual(prep.to_buy([brine]), [brine])

    def test_frozen_corn_is_no_can_of_corn(self):
        for language, lines, text in (
                ("de", ["300 g TK-Mais", "200 g Tiefkühlmais", "100 g gefrorener Mais", "100 g Mais (TK)",
                        "50 g Mais, tiefgekühlt", "50 g gefrorener Zuckermais", "50 g TK-Gemüsemais",
                        "50 g TK-Maiskörner", "50 g Maiskörner (TK)"], "TK-Mais: 950 g"),
                ("en", ["1 cup frozen corn", "1 cup corn, frozen", "1 cup corn (frozen)", "1 cup corn, frozen.",
                        "1 cup frozen corn kernels", "1 cup corn kernels, frozen", "1 cup frozen sweetcorn",
                        "1 cup corn (frozen, thawed)", "1 cup corn (frozen.)", "1 cup frozen white corn",
                        "1 cup frozen whole kernel corn", "1 cup frozen super sweet corn",
                        "1 cup corn niblets, frozen"],
                 "Frozen corn: 13 cups"),
                ("es", ["100 g de maíz congelado", "100 g maíz dulce congelado", "100 g maíz dulce, congelado"],
                 "Maíz congelado: 300 g"),
                ("fr", ["100 g maïs doux surgelé", "100 g maïs doux (surgelé)"], "Maïs surgelé: 200 g"),
                ("it", ["100 g mais dolce surgelato", "100 g mais, surgelato"], "Mais surgelato: 200 g"),
                ("nl", ["100 g diepvriesmaïs", "100 g maïs, diepvries", "100 g diepvries maïskorrels"],
                 "Diepvriesmaïs: 300 g"),
                ("en", ["300 g TK-Mais"], "TK-Mais: 300 g")):       # a German recipe on an English list
            with self.subTest(language), mock.patch.object(ingredients, "list_language", return_value=language), \
                    mock.patch.object(ingredients, "_language", return_value=language):
                (entry,) = ingredients.summarize([z for line in lines for z in ingredients.split(line)])
                self.assertEqual((entry["text"], ingredients.section(entry["name"])), (text, "Tiefkühl"))
        for line in ("300 g maíz congelado", "300 g maïs surgelé", "300 g mais surgelato", "300 g diepvriesmaïs",
                     "granos de maíz congelados", "chicchi di mais surgelati",
                     "maíz (congelado)", "maïs (surgelé)", "mais (surgelato)", "maïs congelé", "mais congelato",
                     "maïs (diepvries)",
                     "diepvries maïskorrels",
                     "corn kernels, frozen", "1 cup frozen white corn", "corn, frozen and thawed", "Zuckermais, TK",
                     "Mais TK, aufgetaut",
                     "frozen qzxv or frozen qzxv", "TK- oder gefrorene Qzxv", "qzxv congelado o qzxv congelado",
                     "frozen qzxv pies with fresh herbs", "bag of frozen qzxv", "frozen qzxv (or frozen kale)",
                     "qzxv congeladas o col", "frozen qzxv or not frozen kale", "frozen qzxv (or not frozen kale)",
                     "frozen qzxv or kale, not frozen", "frozen qzxv and not frozen kale",
                     "dumplings or pierogi, frozen", "large or small frozen dumplings",
                     "vegane oder vegetarische TK-Gyoza"):
            self.assertEqual(ingredients.section(ingredients.split(line)[0]["name"]), "Tiefkühl", line)
        for line in ("1 can corn", "corn, frozen or canned", "1 Dose Mais oder 300 g TK-Mais", "300 g Mais",
                     "1 cup corn, frozen peas and carrots", "300 g Mais, TK-Erbsen", "frozen corn tortillas",
                     "1 lb frozen corn bread", "4 frozen corn dogs", "frozen corn flour tortillas",
                     "poulet de maïs surgelé", "frozen white corn tortillas", "200 g rice (or corn, frozen)",
                     "200 g rice (or corn (frozen))",
                     "8 tortillas de maïs surgelées", "1 paquet de tortillas de maïs surgelé",
                     "1 paquet de tortillas de maïs congelé", "300 g de maïs congelé ou en boîte",
                     "300 g de maïs congelé (ou en boîte)", "300 g Mais TK, oder frisch",
                     "300 g Mais TK (oder eine Dose)",
                     "300 g de maïs congelé ou du maïs en boîte", "300 g de maïs congelé ou 300 g de maïs en boîte",
                     "salade de maïs congelé",
                     "mais congelato o fresco",
                     "200 g frozen corn flakes", "1 paquete de tortillas de maíz congelado",
                     "4 pains de maïs surgelés", "2 pollos de maíz congelados", "4 panini di mais surgelati",
                     "200 g frozen corn flour", "1 pollo de maíz congelado", "harina de maíz congelado",
                     "1 pollo di mais surgelato", "tortillas di mais surgelato", "tortillas de maíz (congeladas)",
                     "frozen qzxv or fresh qzxv", "frozen qzxv or not frozen qzxv", "qzxv, not frozen",
                     "un-frozen qzxv", "ungefrorene Qzxv",
                     "qzxv or not frozen kale", "qzxv no congeladas o col congeladas", "TK-Qzxv oder frische Qzxv"):
            self.assertNotEqual(ingredients.section(ingredients.split(line)[0]["name"]), "Tiefkühl", line)

    def test_frozen_products_keep_their_capitals_behind_an_amount(self):
        names = ("TK-Mais", "TK-Erbsen", "TK-Beeren", "TK-Kräuter", "TK Gyoza", "BBQ Sauce")
        for language, pack in (("de", "1 Packung"), ("en", "1 pack"), ("es", "1 paquete de"), ("fr", "1 paquet de"),
                               ("it", "1 confezione di"), ("nl", "1 pak")):
            with self.subTest(language), mock.patch.object(ingredients, "list_language", return_value=language), \
                    mock.patch.object(ingredients, "_language", return_value=language):
                texts = [ingredients.summarize(ingredients.split("1 Packung " + name))[0]["text"]
                         for name in names]
                self.assertEqual(texts, [f"{pack} {name}" for name in names])
                self.assertEqual(ingredients.display(None, "tk-gyoza"), "TK-Gyoza")       # not in the catalogue

    def test_a_frozen_product_says_so_on_the_list(self):
        """“TK-Himbeeren” became “Beeren”: for pantry and scanner it stays that product, the list says it is frozen."""
        self.addCleanup(i18n.apply, None)
        for language, line, name, text in (
                ("de", "400 g TK-Blattspinat", "blattspinat", "TK-Blattspinat: 400 g"),
                ("de", "300 g gefrorene Himbeeren", "beeren", "TK-Himbeeren: 300 g"),
                ("de", "1 Packung Tiefkühl-Blätterteig", "blätterteig", "1 Packung TK-Blätterteig"),
                ("de", "6 TK-Brötchen", "brötchen", "6 TK-Brötchen"),
                ("de", "300 g Spinat (TK), aufgetaut", "spinat", "TK-Spinat: 300 g"),
                ("de", "300 g TK-Bohnen", "bohnen", "TK-Bohnen: 300 g"),                # no cans
                ("de", "500 g TK-Zwiebeln", "zwiebel", "TK-Zwiebeln: 500 g"),           # not counted
                ("de", "3 Stiele TK-Petersilie", "petersilie", "TK-Petersilie: 3 Stiele"),
                ("de", "2 Zehen TK-Knoblauch", "knoblauch", "TK-Knoblauch: 2 Zehen"),
                ("de", "1 Packung TK-Bohnen", "bohnen", "1 Packung TK-Bohnen"),
                ("en", "300 g TK-Spinat", "spinat", "TK-Spinat: 300 g"),        # a German recipe on an English list
                ("en", "4 frozen salmon fillets", "salmon fillet", "4 frozen salmon fillets"),
                ("en", "300 g spinach (frozen, thawed)", "spinach", "Frozen spinach: 300 g"),
                ("es", "300 g de espinacas congeladas", "espinaca", "Espinacas congeladas: 300 g"),
                ("fr", "300 g d'épinards hachés surgelés", "épinards", "Épinards surgelés: 300 g"),
                ("it", "300 g di spinaci (surgelati)", "spinaci", "Spinaci surgelati: 300 g"),
                ("nl", "300 g spinazie, bevroren", "spinazie", "Diepvries spinazie: 300 g")):
            with self.subTest(line):
                i18n.apply(language)
                self.assertEqual((names(line), fill(line)), ([name], [text]))
                self.assertEqual(fill(text), [text])                              # and read back
                (entry,) = ingredients.sort(ingredients.summarize(ingredients.split(line)))
                self.assertEqual(entry["section"], "Tiefkühl")

    def test_a_choice_of_two_kinds_keeps_the_name(self):
        for lang, line, text in (
                ("de", "300 g frische oder TK-Himbeeren", "Beeren: 300 g"),
                ("de", "300 g TK- oder frischer Spinat", "Spinat: 300 g"),
                ("de", "2 EL frische oder getrocknete Petersilie", "Petersilie: 2 EL"),
                ("de", "2 rote, gelbe oder grüne Paprika", "2 Paprika"),
                ("de", "1 große oder 2 kleine, rote Zwiebeln", "1 Rote Zwiebel"),
                ("de", "1 große oder zwei kleine Mangos", "1 Mango"),
                ("de", "300 g weiße oder blaue Trauben", "Weiße Trauben: 300 g"),
                ("de", "2 große, Saft davon", "2"),
                ("de", "1 große oder 1,5 kleine Gurken", "1 Gurke"),
                ("de", "2 große, in Scheiben", "2"),
                ("de", "1 große oder 2 kleine Zwiebeln", "1 Zwiebel"),
                ("de", "300 g frischer oder TK-Mais", "2 Dosen Mais (je 285 g)"),
                ("de", "250 g weiche oder geschmolzene Butter", "1 Stück Butter (je 250 g)"),
                ("de", "1 Bund Petersilie oder Schnittlauch", "Petersilie: 1 Bund"),
                ("de", "50 g gemahlene, geschälte Mandeln", "Mandeln: 50 g"),
                ("de", "1, 500 g", "1"),
                ("en", "300 g frozen or fresh spinach", "Spinach: 300 g"),
                ("en", "2 red, yellow or green peppers", "2 bell peppers"),
                ("en", "2 red, yellow, or green peppers", "2 bell peppers"),
                ("en", "2 red or orange bell peppers", "2 bell peppers"),
                ("en", "1 large or 2 small pastries", "1 pastries"),
                ("en", "1 large or 2 small blueberries", "1 blueberries"),
                ("en", "2 orange or red bell peppers", "2 bell peppers"),
                ("de", "2 orange oder rote Paprika", "2 Paprika"),
                ("en", "1 orange or 1 red apple", "1 orange"),
                ("en", "1 orange or red apple", "1 orange"),
                ("en", "1 orange or 1 large lemon", "1 orange"),
                ("de", "1 Orange oder 2 kleine Mandarinen", "1 Orange"),
                ("de", "1 Orange, geriebene Schale und Saft", "1 Orange"),
                ("en", "200 g fresh or frozen fillets of cod", "Cod: 200 g"),
                ("en", "1 cup raw or roasted cashews", "Cashews: 1 cup"),
                ("de", "200 g frischer oder geräucherter Lachs", "Lachs: 200 g"),
                ("en", "1 cup light or dark brown sugar", "Brown sugar: 200 g"),
                ("en", "1 tsp dried or 1 tbsp fresh thyme", "Dried thyme"),
                ("de", "2 EL frischer oder 1 TL getrockneter Oregano", "Oregano"),
                ("en", "1 large or 2 small cans of black beans", "1"),
                ("de", "1 große oder 2 kleine Dosen Tomaten", "1"),
                ("en", "1 large or 2 small brioches", "1 brioches"),
                ("en", "1 large or 2 small papayas", "1 papaya"),
                ("en", "1 cup fresh, frozen or canned corn", "Corn: 1 cup"),
                ("en", "300 g frozen, chopped spinach", "Frozen spinach: 300 g"),
                ("en", "50 g ground, peeled almonds", "Almonds: 50 g"),
                ("en", "300 g frozen or fresh raspberries", "Raspberries: 300 g"),
                ("en", "1 can black or kidney beans", "1 can black"),
                ("es", "200 g de tomates pelados o picados", "1 lata de tomate triturado (de 400 g)"),
                ("en", "300 g fresh or frozen raspberries", "Raspberries: 300 g"),
                ("fr", "300 g de framboises fraîches ou surgelées", "Framboises: 300 g"),
                ("it", "1 peperone rosso o giallo", "1 peperone"),
                ("nl", "300 g verse of bevroren frambozen", "Frambozen: 300 g"),
                ("nl", "300 g verse of diepvries spinazie", "Spinazie: 300 g")):
            with self.subTest(line):
                i18n.apply(lang)
                self.addCleanup(i18n.apply, None)
                self.assertEqual(ingredients.summarize(ingredients.split(line))[0]["text"], text)

    def test_what_a_comma_adds_counts_in_any_order(self):
        for lang, line, text in (
                ("de", "300 g gehackter, TK-Spinat", "TK-Spinat: 300 g"),
                ("de", "300 g TK, gehackter Spinat", "TK-Spinat: 300 g"),
                ("de", "2 große, rote Zwiebeln", "2 rote Zwiebeln"),
                ("de", "2 rote, große Zwiebeln", "2 rote Zwiebeln"),
                ("de", "2 große, rote oder gelbe Zwiebeln", "2 rote Zwiebeln"),
                ("en", "300 g chopped, frozen spinach", "Frozen spinach: 300 g"),
                ("en", "2 large, red onions", "2 red onions"),
                ("en", "2 red, large onions", "2 red onions"),
                ("en", "1 large or 2 small, ripe mangoes", "1 mango"),
                ("en", "2 large or 3 small, peeled and sliced", "2"),
                ("nl", "300 g gesneden, bevroren spinazie", "Diepvries spinazie: 300 g"),
                ("nl", "300 g bevroren, gehakte spinazie", "Diepvries spinazie: 300 g"),
                ("en", "300 g diced, frozen mango", "Frozen mango: 300 g"),
                ("en", "2 large, ripe mangoes", "2 mangoes"),
                ("en", "2 large, finely cut", "2"),
                ("en", "2 large, about 1 lb", "2"),
                ("en", "2 medium, chopped fine", "2"),
                ("en", "2 medium, rinsed under water", "2"),
                ("en", "2 medium, peeled & diced", "2"),
                ("de", "2 große, frisch vom Markt", "2"),
                ("de", "2 große, gekocht am Vortag", "2"),
                ("en", "2 medium, cooked as directions", "2"),
                ("en", "2 dried, red chilies", "2 red chilies"),
                ("en", "2 large, peeled whole", "2"),
                ("en", "500 g ground, frozen beef", "Frozen ground beef: 500 g"),
                ("en", "500 g frozen, ground beef", "Frozen ground beef: 500 g"),
                ("en", "300 g frozen, whole kernel corn", "Frozen corn: 300 g"),
                ("en", "2 medium, drained of oil", "2"),
                ("en", "4 large or 6 small, chopped fine", "4"),
                ("en", "300 g frozen, yellow corn", "Frozen corn: 300 g"),
                ("en", "300 g yellow, frozen corn", "Frozen corn: 300 g"),
                ("en", "300 g frozen yellow corn", "Frozen corn: 300 g"),
                ("de", "300 g gelber, TK-Mais", "TK-Mais: 300 g"),
                ("de", "300 g TK, gehackte Tomaten", "TK-Tomaten: 300 g"),
                ("nl", "2 grote, rode of gele uien", "2 rode uien"),
                ("en", "400 g peeled, chopped tomatoes", "1 can chopped tomatoes (400 g each)"),
                ("en", "400 g chopped, peeled tomatoes", "1 can chopped tomatoes (400 g each)"),
                ("nl", "2 rode, grote uien", "2 rode uien"),
                ("nl", "2 grote, rode uien", "2 rode uien")):
            with self.subTest(line):
                i18n.apply(lang)
                self.addCleanup(i18n.apply, None)
                self.assertEqual(ingredients.summarize(ingredients.split(line))[0]["text"], text)

    def test_only_the_choice_of_this_product_leaves_frozen_open(self):
        for lang, line, text in (
                ("en", "300 g frozen, chopped spinach or kale", "Frozen spinach: 300 g"),
                ("en", "300 g frozen spinach or fresh kale", "Frozen spinach: 300 g"),
                ("en", "300 g freshly chopped frozen spinach", "Frozen spinach: 300 g"),
                ("de", "300 g frisch gehackter TK-Spinat", "TK-Spinat: 300 g"),
                ("nl", "300 g vers gehakte, bevroren spinazie", "Diepvries spinazie: 300 g"),
                ("en", "300 g frozen chopped or canned spinach", "Spinach: 300 g"),
                ("en", "300 g frozen chopped or sliced spinach", "Frozen spinach: 300 g"),
                ("en", "400 g chopped or frozen tomatoes", "1 can chopped tomatoes (400 g each)"),
                ("de", "400 g gehackte oder TK-Tomaten", "1 Dose Gehackte Tomaten (je 400 g)"),
                ("de", "300 g TK-Spinat oder 500 g frischer", "Spinat: 300 g"),
                ("en", "300 g frozen spinach or 1 bunch fresh", "Spinach: 300 g"),
                ("es", "300 g de espinacas congeladas o 500 g frescas", "Espinaca: 300 g"),
                ("fr", "300 g d'épinards surgelés ou 500 g frais", "Épinards: 300 g"),
                ("it", "300 g di spinaci surgelati o 500 g freschi", "Spinaci: 300 g"),
                ("nl", "300 g diepvries spinazie of 500 g verse", "Spinazie: 300 g"),
                ("nl", "300 g diepvriesspinazie of verse", "Spinazie: 300 g"),
                ("nl", "300 g verse of diepvriesspinazie", "Spinazie: 300 g"),
                ("nl", "300 g bevroren aardbeien of verse aardbeien", "Aardbeien: 300 g"),
                ("en", "300 g frozen spinach or same amount fresh", "Spinach: 300 g"),
                ("en", "300 g frozen pineapple or fresh apple", "Frozen pineapple: 300 g"),
                ("en", "300 g frozen whole kernel corn or not frozen peas", "Frozen corn: 300 g"),
                ("de", "300 g TK-Mais oder nicht gefrorene Erbsen", "TK-Mais: 300 g"),
                ("en", "300 g frozen spinach or not frozen", "Spinach: 300 g"),
                ("de", "300 g TK-Spinat oder nicht gefroren", "Spinat: 300 g"),
                ("es", "300 g de espinacas congeladas o no congeladas", "Espinaca: 300 g"),
                ("fr", "300 g d'épinards surgelés ou non surgelés", "Épinards: 300 g"),
                ("it", "300 g di spinaci surgelati o non surgelati", "Spinaci: 300 g"),
                ("nl", "300 g diepvries spinazie of niet bevroren", "Spinazie: 300 g"),
                ("en", "300 g frozen peaches or fresh peaches", "Peaches: 300 g"),
                ("en", "300 g frozen peaches or not frozen", "Peaches: 300 g"),
                ("nl", "300 g bevroren aardbeien of niet bevroren", "Aardbeien: 300 g"),
                ("en", "300 g frozen cherries or fresh cherry tomatoes", "Frozen cherries: 300 g"),
                ("en", "300 g frozen salmon or fresh salmon fillets", "Salmon: 300 g"),
                ("en", "300 g frozen tuna or fresh tuna steaks", "Tuna: 300 g"),
                ("en", "300 g frozen salmon fillets or fresh salmon", "Salmon fillet: 300 g"),
                ("it", "300 g di filetti di salmone surgelati o salmone fresco", "Filetti di salmone: 300 g"),
                ("en", "300 g frozen spring rolls or fresh rolls", "Frozen spring rolls: 300 g"),
                ("en", "300 g frozen peaches or frozen sliced peaches", "Frozen peaches: 300 g"),
                ("en", "300 g frozen peaches or not frozen peaches", "Peaches: 300 g"),
                ("en", "300 g fresh peaches or frozen peaches", "Peaches: 300 g"),
                ("de", "300 g TK oder tiefgefrorene Himbeeren", "TK-Himbeeren: 300 g"),
                ("de", "300 g TK-Kichererbsen oder frische Erbsen", "TK-Kichererbsen: 300 g"),
                ("de", "300 g TK- oder gefrorener Spinat", "TK-Spinat: 300 g"),
                ("de", "300 g TK- oder nicht gefrorener Spinat", "Spinat: 300 g"),
                ("de", "300 g TK- oder nicht gefrorener Mais", "2 Dosen Mais (je 285 g)"),
                ("de", "300 g nicht gefrorene oder TK-Feigen", "Feigen: 300 g"),
                ("en", "300 g not frozen, or frozen peaches", "Peaches: 300 g"),
                ("en", "300 g frozen chopped spinach or frozen whole spinach", "Frozen spinach: 300 g"),
                ("en", "300 g frozen spinach or frozen spinach or unfrozen spinach", "Spinach: 300 g"),
                ("en", "300 g frozen or unfrozen peaches", "Peaches: 300 g"),
                ("en", "300 g frozen spinach or unfrozen spinach", "Spinach: 300 g"),
                ("en", "300 g frozen spinach, thawed", "Frozen spinach: 300 g"),
                ("en", "300 g shrimp (previously frozen)", "Shrimp: 300 g"),
                ("en", "300 g shrimp ( previously frozen)", "Shrimp: 300 g"),
                ("en", "2 cups of frozen peaches", "Frozen peaches: 2 cups"),
                ("en", "1 bag of sliced frozen peaches", "1 pack frozen peaches"),
                ("en", "300 g spinach (frozen or canned or fresh)", "Spinach: 300 g"),
                ("de", "300 g Spinat (TK oder Dose)", "Spinat: 300 g"),
                ("en", "1 handful of frozen spinach", "Frozen spinach: 1 handful"),
                ("en", "300 g spinach (frozen or fresh)", "Spinach: 300 g"),
                ("de", "300 g Spinat (TK oder getrocknet)", "Spinat: 300 g"),
                ("en", "300 g frozen qzxv (or fresh)", "Qzxv: 300 g"),
                ("fr", "300 g de maïs congelé (ou en boîte)", "2 boîtes de maïs (de 285 g)"),
                ("fr", "300 g de maïs congelé ou 1 boîte de 300 g", "2 boîtes de maïs (de 285 g)"),
                ("fr", "300 g d'épinards surgelés ou une boîte", "Épinards: 300 g"),
                ("en", "300 g frozen spinach or 1 can of beans", "Frozen spinach: 300 g"),
                ("de", "1 Dose oder Mais TK", "1 Dose Mais (je 285 g)"),
                ("en", "2 canned or frozen peaches", "2 canned peaches"),
                ("en", "300 g un-frozen peaches or frozen peaches", "Peaches: 300 g"),
                ("en", "300 g quick-frozen peaches or fresh peaches", "Peaches: 300 g"),
                ("en", "300 g frozen peaches or frozen sliced peaches or frozen diced peaches",
                 "Frozen peaches: 300 g"),
                ("de", "300 g TK-Spinat oder schockgefrorener Spinat", "TK-Spinat: 300 g"),
                ("es", "300 g de espinacas congeladas o espinacas ultracongeladas", "Espinacas congeladas: 300 g"),
                ("de", "300 g TK-Spinat oder TK-Spinat oder ungefrorener Spinat", "Spinat: 300 g"),
                ("es", "300 g de espinacas congeladas o espinacas congeladas", "Espinacas congeladas: 300 g"),
                ("de", "300 g TK-gehackter oder gefrorener ganzer Spinat", "TK-Spinat: 300 g"),
                ("en", "300 g frozen or partially frozen spinach", "Spinach: 300 g"),
                ("en", "300 g frozen chopped or frozen whole spinach", "Frozen spinach: 300 g"),
                ("nl", "300 g diepvries bloemkool of verse bloemkoolroosjes", "1 bloemkool"),
                ("en", "300 g frozen cherry pie or fresh cherries", "Frozen cherry pie: 300 g"),
                ("en", "300 g frozen sweet potatoes or fresh potatoes", "Frozen sweet potatoes: 300 g"),
                ("it", "300 g di salmone surgelato o filetti di salmone fresco", "Salmone: 300 g"),
                ("de", "300 g TK-Mango oder frischer Mangold", "TK-Mango: 300 g"),
                ("en", "300 g frozen peaches or fresh plums", "Frozen peaches: 300 g"),
                ("es", "300 g de fresas congeladas o fresas frescas", "Fresas: 300 g"),
                ("nl", "300 g bevroren aardbeien of verse kersen", "Bevroren aardbeien of kersen: 300 g"),
                ("es", "300 g de espinacas congeladas o espinacas frescas", "Espinaca: 300 g"),
                ("de", "300 g TK-Blattspinat oder frischer Spinat", "Blattspinat: 300 g"),
                ("de", "300 g TK-Lachsfilet oder frischer Lachs", "Lachsfilet: 300 g"),
                ("es", "300 g de fresas congeladas o frescas", "Fresas: 300 g"),
                ("de", "300 g TK-Mango oder frische", "Mango: 300 g"),
                ("en", "300 g frozen peaches or fresh", "Peaches: 300 g"),
                ("en", "1 cup fresh, frozen, or canned corn", "Corn: 1 cup"),
                ("de", "300 g frische, oder TK-Himbeeren", "Beeren: 300 g"),
                ("de", "300 g rohe oder TK-Garnelen", "Garnelen: 300 g"),
                ("en", "300 g fresh or frozen ground beef", "Ground beef: 300 g"),
                ("it", "300 g di spinaci surgelati o freschi", "Spinaci: 300 g"),
                ("nl", "300 g bevroren spinazie of vers", "Spinazie: 300 g"),
                ("es", "300 g de espinacas congeladas o muy frescas", "Espinaca: 300 g"),
                ("fr", "300 g d'épinards surgelés ou du marché", "Épinards: 300 g"),
                ("de", "300 g Spinat TK oder vom Markt", "Spinat: 300 g"),
                ("de", "300 g TK-Spinat oder frisch gepflückt", "Spinat: 300 g"),
                ("en", "300 g frozen spinach or freshly picked", "Spinach: 300 g"),
                ("nl", "500 g gehakt, rode ui", "Gehakt: 500 g"),
                ("es", "300 g de espinacas congeladas o acelgas frescas", "Espinacas congeladas: 300 g"),
                ("fr", "300 g d'épinards surgelés ou de blettes fraîches", "Épinards surgelés: 300 g"),
                ("it", "300 g di spinaci surgelati o bietole fresche", "Spinaci surgelati: 300 g"),
                ("es", "300 g de espinacas congeladas o kale", "Espinacas congeladas: 300 g"),
                ("fr", "300 g d'épinards surgelés ou de blettes", "Épinards surgelés: 300 g"),
                ("it", "300 g di spinaci surgelati o bietole", "Spinaci surgelati: 300 g"),
                ("en", "300 g frozen spinach or fresh peas", "Frozen spinach: 300 g"),
                ("en", "300 g spinach, frozen or fresh, with butter", "Spinach: 300 g"),
                ("en", "300 g fresh or thawed, frozen spinach", "Spinach: 300 g"),
                ("de", "300 g TK-Spinat oder frischer Grünkohl", "TK-Spinat: 300 g"),
                ("de", "300 g Spinat, TK oder frisch gepflückt", "Spinat: 300 g"),
                ("nl", "300 g bevroren, gesneden spinazie of boerenkool", "Diepvries spinazie: 300 g")):
            with self.subTest(line):
                i18n.apply(lang)
                self.addCleanup(i18n.apply, None)
                self.assertEqual(ingredients.summarize(ingredients.split(line))[0]["text"], text)

    def test_thawed_and_not_frozen_is_no_frozen_product(self):
        frozen = ("TK-Kirschtaschen", "TK-Kirschtaschen mit frischer Füllung", "halbgefrorene Kirschtaschen",
                  "fresh frozen gooseberries", "eingefrorene Kirschtaschen", "frozen gooseberries", "fresas congeladas",
                  "fraises surgelées", "fraises congelées", "fragole congelate", "bevroren aardbeien",
                  "diepvriesaardbeien")
        other = ("nicht gefrorene Kirschtaschen", "ungefrorene Kirschtaschen", "aufgetaute Kirschtaschen",
                 "unfrozen gooseberries", "gooseberries, not frozen", "fresas descongeladas", "fresas no congeladas",
                 "fraises décongelées", "fraises non congelées", "fragole scongelate", "fragole non congelate",
                 "ontdooide aardbeien", "niet bevroren aardbeien", "onbevroren aardbeien")
        for name in frozen + other:
            with self.subTest(name):
                self.assertEqual(ingredients.section(name) == ingredients.TK, name in frozen)
        self.addCleanup(i18n.apply, None)
        for lang, line, name in (("de", "nicht gefrorener Mais", "mais"), ("en", "not frozen corn", "corn"),
                                 ("nl", "niet bevroren maïs", "maïs"),
                                 ("en", "partially frozen corn", "frozen corn")):
            i18n.apply(lang)
            self.assertEqual(ingredients.split(line)[0]["name"], name)

    def test_a_long_row_of_kinds_is_read_at_once(self):
        """Up to the 400 characters that are read of a line, in every language and with every way to go on."""
        self.addCleanup(i18n.apply, None)
        for lang, words, product in (
                ("de", ("kleine", "fein", "gefrorene", "rote"), "Kartoffeln"),
                ("en", ("medium", "good quality", "frozen", "red"), "potatoes"),
                ("es", ("grandes", "congelados", "rojos"), "patatas"),
                ("fr", ("petites", "surgelées", "rouges"), "pommes"),
                ("it", ("grandi", "surgelate", "rosse"), "patate"), ("nl", ("kleine", "bevroren", "rode"), "uien")):
            i18n.apply(lang)
            for word in (*words, " ".join(words)):
                for between in (" ", ", ", "-", " or ", " oder ", " o ", " ou ", " of "):
                    for end in (product, "", "?"):
                        line = "1 " + (word + between) * 200
                        line = line[:400 - len(end)] + end
                        with self.subTest(lang=lang, word=word, between=between, end=end):
                            start = time.thread_time()                 # its own work: a busy machine does not count
                            ingredients.split(line)
                            self.assertLess(time.thread_time() - start, 1)

    def test_what_is_not_surely_frozen_is_written_as_before(self):
        self.addCleanup(i18n.apply, None)
        for language, lines, text in (
                ("de", ["200 g TK-Spinat", "300 g Spinat"], "Spinat: 500 g"),             # one entry for both
                ("de", ["300 g Spinat, TK oder frisch"], "Spinat: 300 g"),
                ("de", ["300 g nicht gefrorener Spinat"], "Spinat: 300 g"),
                ("de", ["300 g Erbsen (TK)"], "Erbsen: 300 g"),          # “TK-Erbsen” are a product of their own
                ("de", ["200 g TK-Himbeeren", "300 g TK-Erdbeeren"], "Beeren: 500 g"),
                ("de", ["1 TK-Zwiebel", "1 TK-Zwiebel"], "2 Zwiebeln"),
                ("de", ["200 g TK-Hähnchenbrust", "300 g TK-Hähnchenbrustfilet"], "Hähnchenbrust: 500 g"),
                ("de", ["1 Packung TK-Bohnen", "1 Dose Bohnen"], "2 Dosen Bohnen (je 400 g)"),
                ("de", ["200 g Spinat, kein TK-Spinat"], "Spinat: 200 g"),
                ("de", ["300 g teilweise gefrorener Spinat"], "Spinat: 300 g"),
                ("de", ["300 g nicht mehr gefrorener Spinat"], "Spinat: 300 g"),
                ("en", ["300 g never been frozen spinach"], "Spinach: 300 g"),
                ("en", ["300 g almost frozen spinach"], "Spinach: 300 g"),
                ("es", ["300 g de espinacas parcialmente congeladas"], "Espinaca: 300 g"),
                ("en", ["1 lb never frozen shrimp"], "Shrimp: 500 g"),
                ("en", ["2 not previously frozen salmon fillets"], "2 salmon fillets"),
                ("en", ["500 g frozen ground beef", "450 g frozen ground pork"], "Ground beef: 950 g"),
                ("fr", ["6 crevettes jamais surgelées"], "6 crevettes"),
                ("en", ["100 g frozen butter, grated"], "1 pack butter (250 g each)"),
                ("es", ["300 g de espinacas congeladas o frescas"], "Espinaca: 300 g"),
                ("nl", ["200 g spinazie, diepvries of vers"], "Spinazie: 200 g"),
                ("de", ["1 Hähnchen mit TK-Spinat"], "1 Hähnchen"),
                ("en", ["200 g rice (or corn (frozen))"], "Rice: 200 g")):
            with self.subTest(lines):
                i18n.apply(language)
                self.assertEqual(fill(*lines), [text])
        i18n.apply("de")
        self.assertEqual(fill("Salz und TK-Spinat"), ["Salz", "TK-Spinat"])

    def test_frozen_lines_add_up_in_any_order(self):
        self.addCleanup(i18n.apply, None)
        for language, lines, text in (
                ("de", ["1 TK-Lachsfilet", "2 TK-Lachsfilets"], "3 TK-Lachsfilets"),
                ("de", ["1 TK-Zwiebel", "1 TK-Zwiebel", "2 TK-Zwiebeln"], "4 TK-Zwiebeln"),
                ("de", ["500 g TK-Zwiebeln", "1 TK-Zwiebel"], "TK-Zwiebeln: 500 g + 1"),
                ("de", ["200 g TK-Spinat", "300 g TK-SPINAT"], "TK-Spinat: 500 g"),
                ("de", ["500 g Brokkoli TK"], "TK-Brokkoli: 500 g"),
                ("de", ["150 g Mais TK"], "TK-Mais: 150 g"),
                ("fr", ["2 bananes congelées"], "2 bananes congelées"),
                ("it", ["300 g di spinaci congelati"], "Spinaci congelati: 300 g"),
                ("de", ["300 g teilweise aufgetaute TK-Garnelen"], "TK-Garnelen: 300 g"),
                ("es", ["1 medio pollo congelado"], "1 pollo congelado"),
                ("en", ["300 g frozen courgette"], "Frozen courgette: 300 g"),      # listed as zucchini
                ("en", ["300 g non-GMO frozen spinach"], "Frozen spinach: 300 g"),
                ("en", ["300 g fast-frozen spinach"], "Frozen spinach: 300 g"),
                ("de", ["1 TK-Apfel", "2 TK-Äpfel"], "3 TK-Äpfel"),
                ("de", ["2 TK-Zwiebel"], "2 TK-Zwiebeln"),
                ("de", ["1 TK-Apfel", "2 TK-Apfel"], "3 TK-Äpfel"),
                ("de", ["2 TK-Himbeeren"], "2 TK-Himbeeren"),
                ("de", ["2 TK-Kürbis"], "2 TK-Kürbis"),
                ("de", ["2 TK-Hähnchenbrüste"], "2 TK-Hähnchenbrüste"),
                ("en", ["2 TK-Zwiebelns"], "2 TK-Zwiebelns"),
                ("it", ["1 banana surgelata", "2 banane surgelate"], "3 banane surgelate"),
                ("it", ["1 uovo surgelato", "2 uova surgelate"], "3 uova surgelate"),
                ("it", ["1 zucchina surgelata", "2 zucchine surgelate"], "3 zucchine surgelate"),
                ("en", ["4 frozen onion"], "4 frozen onions"),
                ("fr", ["1 chou-fleur surgelé", "2 choux-fleurs surgelés"], "3 choux-fleurs surgelés"),
                ("es", ["1 plátano congelado", "2 plátanos congelados"], "3 plátanos congelados"),
                ("nl", ["1 diepvries banaan", "2 bevroren bananen"], "3 diepvries bananen"),
                ("de", ["200 g TK-Spinat, nicht aufgetaut", "100 g Spinat (TK)"], "TK-Spinat: 300 g"),
                ("fr", ["1 banane surgelée", "2 bananes surgelées"], "3 bananes surgelées"),
                ("en", ["1 frozen banana", "2 frozen bananas, partially thawed"], "3 frozen bananas")):
            for order in (lines, lines[::-1]):
                with self.subTest(order):
                    i18n.apply(language)
                    self.assertEqual(fill(*order), [text])
                    self.assertEqual(fill(*ingredients.entry_lines(text)), [text])          # and read back

    def test_sorting_the_list_does_not_mix_fresh_and_frozen(self):
        self.addCleanup(i18n.apply, None)
        i18n.apply("de")
        for lines, one in ((["TK-Spinat: 200 g", "Spinat: 300 g"], None),
                           (["TK-Himbeeren: 200 g", "TK-Erdbeeren: 300 g"], None),
                           (["TK-Spinat: 200 g", "TK-Spinat: 300 g"], "TK-Spinat: 500 g")):
            self.assertEqual(shopping._one_line(lines), one, lines)

    def test_a_note_about_the_can_of_another_product_brings_no_liquid(self):
        lines = ["200 g falafel (canned chickpeas)", "100 ml aquafaba"]
        self.assertEqual(prep.to_buy(lines), lines)
        self.assertEqual(prep.to_buy(["200 g chickpeas (canned)", "100 ml aquafaba"]), ["200 g chickpeas (canned)"])

    def test_a_brine_that_names_no_source_is_not_the_corns(self):
        for brine in ("2 EL Lake", "2 EL Lake aus der Dose", "2 tbsp brine", "2 tbsp brine from the can"):
            for corn in ("1 Dose Mais", "1 can corn", "1 Dose Mais in Lake", "1 can corn in brine",
                         "1 can corn, brine reserved"):
                self.assertEqual(prep.to_buy([corn, brine]), [corn, brine])
            for pickles in ("1 Glas Gewürzgurken", "1 jar pickles"):          # they lie in brine
                self.assertEqual(prep.to_buy([pickles, brine]), [pickles])

    def test_a_brine_stays_a_product_of_its_own_on_the_list(self):
        """It was added up with what lies in it (“Mais: 50 ml”), and left out when that was at home."""
        self.addCleanup(i18n.apply, None)
        for language, product, brine, text in (
                ("de", "300 g TK-Mais", "50 ml Lake vom Mais", "Lake vom Mais: 50 ml"),
                ("de", "2 Maiskolben", "50 ml Mais-Lake", "Mais-Lake: 50 ml"),
                ("de", "300 g Gurken", "100 ml Lake der Gurken", "Lake der Gurken: 100 ml"),
                ("en", "300 g frozen corn", "50 ml brine from the corn", "Brine from the corn: 50 ml"),
                ("en", "300 g frozen corn", "50 ml corn brine", "Corn brine: 50 ml")):
            with self.subTest(brine):
                i18n.apply(language)
                self.assertEqual(sorted(fill(*prep.to_buy([product, brine]))), sorted([*fill(product), text]))
                self.assertEqual(fill(text), [text])                              # and read back

    def test_what_lies_in_brine_is_not_the_brine(self):
        for line, name in (("200 g Feta in Lake", "feta"), ("1 lake trout", "trout"),
                           ("1 jar pickles in brine", "pickle"), ("200 g brine shrimp", "shrimp"),
                           ("1 can corn, brine reserved", "corn"), ("200 g Feta aus der Lake", "feta"),
                           ("200 g feta from the brine", "feta"), ("1 Dose Mais inkl. Lake", "mais"),
                           ("1 Dose Kichererbsen ohne Aquafaba", "kichererbsen"),
                           ("1 can chickpeas plus aquafaba", "chickpeas"), ("1 can corn + brine", "corn")):
            self.assertEqual(names(line), [name])

    def test_a_brine_without_an_amount_is_named_without_the_rest_of_its_line(self):
        for line in ("Lake vom Mais, aufgefangen", "etwas Lake vom Mais"):
            self.assertEqual(names(line), ["lake vom mais"])
        self.assertEqual(names("Salz und Lake vom Mais"), ["salz", "lake vom mais"])

    def test_the_ai_is_not_asked_for_another_name_of_a_brine(self):
        with mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI")) as asked:
            shopping.ingredients_ai.prepare(["50 ml Holunderlikör"])
            asked.assert_called_once()                                            # other unknown lines still are
            asked.reset_mock()
            shopping.ingredients_ai.prepare(["50 ml Lake vom Mais"])
        asked.assert_not_called()

    def test_a_brine_still_counts_as_its_product_for_someones_own_word(self):
        for line, word in (("50 ml Lake der Cornichons", "Gewürzgurken"), ("50 ml brine from the gherkins", "pickles"),
                           ("50 ml gherkin brine", "pickle")):
            with self.subTest(line):
                hits = preferences.hits({"ingredients": [line]}, [("A", "allergy", preferences._matcher(word))])
                self.assertEqual(hits["allergy"], {"A"})

    def test_a_brine_stands_in_the_section_of_what_lies_in_it(self):
        for line, product in (("50 ml Lake vom Mais", "mais"), ("50 ml pickle juice", "pickle")):
            self.assertEqual(ingredients.section(names(line)[0]), ingredients.section(product))


if __name__ == "__main__":
    unittest.main()
