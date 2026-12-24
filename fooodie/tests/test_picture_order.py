# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The order for the picture AI, written by the text AI: checked closely, kept with the recipe, never without a fallback."""
import json
import sqlite3
import threading
import unittest
from unittest import mock

import ai
import db
import dish_picture
import ingredients
import ingredients_en
import picture_order
import runtime

SOUP = {"title": "Hühnersuppe", "ingredients": ["## Brühe", "1 Suppenhuhn", "2–3 l Wasser", "1–2 TL Salz", "3 Möhren", "200 g Suppennudeln"],
        "steps": ["Alles kochen."]}
GOOD = "A clear golden chicken soup with pieces of cooked chicken, sliced carrots and thin noodles, served in a deep bowl."
DAL = {"title": "Vegetarisches Linsen-Dal", "ingredients": ["250 g rote Linsen", "1 Zwiebel", "400 ml Gemüsebrühe"], "steps": []}


class Check(unittest.TestCase):
    def setUp(self):
        for p in (mock.patch.object(ingredients, "_language", return_value="de"), mock.patch.object(picture_order, "_", str)):
            p.start()
            self.addCleanup(p.stop)

    def refused(self, text, r=SOUP):
        with self.assertRaises(ai.Unusable) as e:
            picture_order.check(text, r)
        return str(e.exception)

    def test_a_dish_in_broth_shows_no_meat(self):
        def meat(title):
            return any(picture_order._animals({"title": title, "ingredients": ["200 g Nudeln"]}))
        self.assertEqual([meat(t) for t in ("Nudeln in Rinderbrühe", "Tortellini in brodo di manzo", "Noodles in a beef broth",
                                            "Hühnerbrühe mit Nudeln", "Rind in Rinderbrühe")], [False, False, False, True, True])

    def test_good_ones(self):
        self.assertEqual(picture_order.check(' "' + GOOD[:-1].replace(" with", "\n with") + '" ', SOUP), GOOD)
        for text, title, *lines in (
                ("Thick slices of beef in a dark gravy with raisins, served with potato dumplings and red cabbage on a plate.",
                 "Sauerbraten", "1,5 kg Rinderbraten", "50 g Rosinen", "500 g Rotkohl"),
                ("Golden piped biscuits in the shape of rings and sticks, with their ends dipped in dark chocolate, on a plate.",
                 "Spritzgebäck", "250 g Butter", "500 g Mehl", "100 g Zartbitterkuvertüre"),
                ("A creamy lentil dal with vegan sausage slices and onion rings on top, served in a small bowl with a rustic look.",
                 "Veganes Dal", "250 g Linsen", "2 vegane Würstchen"),
                ("Tender pieces of meat in a red sauce with carrots and beans, served in a deep bowl with fresh herbs.",
                 "Topf", "500 g Rindfleisch", "2 Möhren"),
                ("Fluffy golden pieces of a torn pancake with powdered sugar and a small bowl of plum compote, served on a plate.",
                 "Kaiserschmarrn", "4 Eier", "200 g Mehl"),
                ("Something quite unknown but tasty, with a crisp golden crust and a soft centre, served on a plate.", "Zauberding",
                     "1 Zauberbeere")):
            with self.subTest(title):
                self.assertEqual(picture_order.check(text, {"title": title, "ingredients": lines, "steps": []}), text)

    def test_form_and_language(self):
        for text in (None, 7, ["x"], "Soup.", GOOD * 9, GOOD + " See https://a.example", GOOD + " {x}", GOOD + " 汤"):
            with self.subTest(text):
                self.assertIn("form", self.refused(text))
        self.assertIn("English", self.refused("Eine klare goldene Hühnersuppe mit Möhren und Nudeln, serviert im tiefen Teller."))
        self.assertIn("English", self.refused("A bowl of Hühnersuppe with Möhren and Knödel in Brühe, topped with Kräuter and Grün."))

    def test_nothing_of_the_frame_nothing_one_does_not_see(self):
        for more in ("a chef", "hands", "a text label", "soft lighting", "bay leaves", "salt", "water", "bones"):
            with self.subTest(more):
                self.assertIn("names", self.refused(GOOD[:-1] + " and " + more + "."))

    def test_only_meat_that_is_in_it(self):
        self.assertIn("bacon", self.refused(GOOD[:-1] + " and crispy bacon."))
        text = "A thick red lentil dal with onions and pieces of %s, served in a deep bowl with fresh herbs."
        for meat in ("chicken", "beef", "salmon", "shrimp", "meat"):
            with self.subTest(meat):
                self.assertIn(meat, self.refused(text % meat, DAL))
        # the broth is no meat on the plate, and one seen only in the title or the steps of a vegetarian dish is none either
        self.assertIn("chicken", self.refused(text % "chicken", dict(DAL, title="Dal", ingredients=["250 g rote Linsen", "1 l Hühnerbrühe"])))

        for line in ("1 l chicken broth", "500 ml beef stock", "1 l beef bone broth", "chicken or vegetable stock", "2 chicken stock cubes",
                     "1 tbsp chicken seasoning", "steak rub", "fish spice", "beef or vegetable stock",
                     "1 l chicken/vegetable stock", "chicken and beef stock"):
            with self.subTest(line):
                self.assertFalse(any(picture_order._animals({"title": "Dal", "ingredients": [line], "steps": []})))
        for title, line in (("Chicken noodle soup", "1 l chicken stock"), ("Pan", "300 g chicken, 1 l stock"),
                            ("Pan", "1 chicken spice-rubbed"), ("Pan", "chicken thighs in broth")):
            with self.subTest(line):
                self.assertTrue(picture_order._animals({"title": title, "ingredients": [line], "steps": []})[0])
        self.assertTrue(any(picture_order._animals({"title": "Pan", "ingredients": ["500 g ham, chicken stock"], "steps": []})))

    def test_words_that_only_look_like_meat(self):
        text = "A colourful pan of vegetables with chopped tomatoes and crisp onions, with pieces of %s on top, served on a plate."
        for line in ("400 g gehackte Tomaten", "50 g gehackte Mandeln", "2 EL Butter zum Anbraten", "Öl zum Braten", "200 g Rundkornreis",
                     "1 Zimtrinde",
                     "4 poires", "200 g spaghetti al dente", "Spekulatius", "1 ui, fijn gehakt", "2 cloves garlic, minced", "1 Flammkuchenteig",
                     "Wildreis"):
            for meat in ("beef", "pork", "duck", "lamb", "venison", "meat"):
                with self.subTest(line=line, meat=meat):
                    self.assertIn("names", self.refused(text % meat, {"title": "Gemüsepfanne", "ingredients": ["2 Tomaten", line], "steps": []}))
        for line, meat in (("500 g Rinderhack", "beef"), ("500 g Hackfleisch", "minced meat"), ("1 Schweinebraten", "pork"), ("500 g beef mince",
                     "beef"),
                           ("2 Seehechtfilets", "hake"), ("2 truites", "trout"), ("400 g merluza", "hake"), ("150 g guanciale",
                     "bacon"), ("1 Ente", "duck")):
            with self.subTest(line=line, meat=meat):
                picture_order.check(text % meat, {"title": "Pfanne", "ingredients": ["2 Tomaten", line], "steps": []})

    def test_the_name_of_an_ingredient_is_never_refused(self):
        """“Lamb's lettuce”, a tomato called beefsteak …: what an ingredient is called in English may be written."""
        names = [(de.split("|")[0], x) for de, en, plural, _more in ingredients_en.ENTRIES for x in (en.split("|")[0], (plural or "").split("|")[0])]
        for line, english in [*names, *dish_picture._ENGLISH.items(), ("Feldsalat", "lamb's lettuce"), ("Austernpilze", "oyster mushrooms"),
                              ("Wachteleier", "quail eggs"), ("Fischsoße", "fish sauce"), ("Hot-Dog-Brötchen", "hot dog buns")]:
            there = picture_order._animals({"title": "Topf", "ingredients": ["1 " + line], "steps": []})
            for (named, _words, _group), known in zip(picture_order._ANIMALS, there, strict=True):
                m = named.search(english)
                with self.subTest(line=line, english=english):
                    self.assertTrue(not m or known or any(there) or picture_order._WITHOUT_MEAT.search(english[:m.start()]))

    def test_meat_only_in_the_name(self):
        for line in ("1 TL Steakpfeffer", "Steaksoße", "Wurstgewürz", "Hackbraten-Gewürz", "Brathähnchengewürz", "2 Rindertomaten",
                     "Ochsenherztomate",
                     "1 cœur de bœuf", "2 beefsteak tomatoes", "4 Fleischtomaten", "1 Bund Lammkraut", "1 Rehrückenform", "500 g kipfler potatoes",
                     "2 Rinderbouillonwürfel", "2 Enteneier", "4 Hühnereier", "Fischsoße", "Auflauf ohne Speck", "kein Fleisch",
                     "Tofu statt Hähnchen",
                     "beans instead of beef", "4 Wachteleier", "200 g Wachtelbohnen", "2 serrano chiles",
                     "2 chiles serrano", "pepe nero macinato", "cannella macinata", "Jamie Olivers Linsen", "Wiener Apfelstrudel",
                     "Frankfurter Grüne Soße", "Frankfurter Kranz"):
            with self.subTest(line):
                self.assertFalse(any(picture_order._animals({"title": "Topf", "ingredients": [line], "steps": []})))

    def test_meat_by_its_other_names(self):
        for line in ("4 Wiener", "4 Frankfurter", "Cabanossi", "Merguez", "4 Schnitzel", "2 Koteletts", "1 kg Rippchen", "1 Eisbein", "1 Haxe",
                     "Nackensteaks",
                     "Suppenfleisch", "500 g macinato di manzo", "1 Perlhuhn", "2 Seezungen", "100 g Mortadella", "Wiener Schnitzel", "Bresaola",
                     "filet mignon", "Entrecôte", "Serrano", "1 magret", "costillas", "lomo", "Geschnetzeltes",
                     "Leberkäse", "Kebab", "300 g Leber", "2 Wachteln", "1 Fasan", "1 Rebhuhn", "1 Aal", "1 Karpfen", "2 Seeteufel"):
            with self.subTest(line):
                there = picture_order._animals({"title": "Topf", "ingredients": [line], "steps": []})
                self.assertTrue(any(there))
                self.assertFalse(line == "1 Rebhuhn" and there[0])                 # a partridge is no chicken
        text = "A creamy lentil dal with onions, topped with pieces of %s, served in a small bowl with a rustic look."
        for word in ("poultry", "octopus", "calamari", "oysters", "pepperoni", "lardons", "ribs", "kebab", "liver", "hot dogs", "cutlets",
                     "schnitzel", "mince",
                     "brisket", "sirloin", "frankfurters", "bratwurst", "quail", "pheasant", "eel", "caviar", "sea bream", "monkfish", "pollock",
                     "saithe",
                     "snapper", "tilapia", "catfish", "swordfish", "langoustines", "crayfish", "shellfish"):
            with self.subTest(word):
                self.assertIn("names", self.refused(text % word, DAL))
        for line in ("4 Putenschnitzel", "4 Hähnchenschnitzel", "1 Kalbshaxe", "4 Lammkoteletts"):
            with self.subTest(line):
                self.assertIn("pork", self.refused(text % "pork", {"title": "Topf", "ingredients": [line, "200 g Linsen"], "steps": []}))
        self.assertIn("pork", self.refused(text % "pork", {"title": "Wiener Schnitzel", "ingredients": ["4 Kalbsschnitzel"], "steps": []}))
        for word in ("celery and bacon", "celery with ham", "vegetable beef", "tofu and chicken", "tofu plus bacon",
                     "tofu in chicken", "vegan sausage and bacon", "foie gras", "cold cuts"):
            with self.subTest(word):
                self.assertIn("names", self.refused(text % word, DAL))
        for word in ("celery ribs", "vegetable kebabs", "veggie cutlets", "lady fingers", "stir-fries"):
            with self.subTest(word):
                self.assertTrue(picture_order.check(text % word, DAL))
        # “meat” goes with any animal, another animal does not
        r = {"title": "Topf", "ingredients": ["500 g Rindfleisch", "200 g Linsen", "1 Zwiebel"], "steps": []}
        self.assertTrue(picture_order.check(text % "tender meat", r))
        self.assertIn("pork", self.refused(text % "pork", r))

    def test_no_meat_by_the_title(self):
        text = "A thick red stew of beans and onions with pieces of %s, served in a deep bowl with a few fresh herbs."
        for title, *lines in (("Chili sin carne", "500 g Kidneybohnen"), ("Bolognese ohne Fleisch", "200 g Linsen"),
                              ("Hackauflauf", "400 g veganes Hack", "2 Zwiebeln"),
                              ("Hackauflauf", "400 g veganes Hack", "1 Pck. Hackbraten-Gewürz"), ("Cottage Pie with mince", "400 g vegan mince")):
            for meat in ("beef", "meat"):
                with self.subTest(title=title, meat=meat):
                    self.assertIn("names", self.refused(text % meat, {"title": title, "ingredients": lines, "steps": []}))
        self.assertTrue(picture_order.check(text % "beef", {"title": "Hackauflauf", "ingredients": ["400 g Hackfleisch", "2 Zwiebeln"], "steps": []}))

    def test_dishes_the_recipe_speaks_of(self):
        text = "A fresh %s with sliced tomatoes and creamy white cheese, with a glossy look and green basil, on a plate."
        for title, word in (("Insalata caprese", "salad"), ("Tomaten-Quiche", "tart"), ("Tomaten auf Toast", "bread"), ("Zuppa di pomodoro", "soup"),
                            ("Tomaten-Pastete", "pot pie"), ("Tomaten-Schmarrn", "pancake"), ("Tomaten-Pita", "sandwich"), ("Tomaten-Schmortopf", "pot roast")):
            with self.subTest(title):
                picture_order.check(text % word, {"title": title, "ingredients": ["4 Tomaten", "1 Mozzarella"], "steps": []})
        self.assertIn("salad", self.refused(text % "salad", {"title": "Tomaten", "ingredients": ["4 Tomaten"], "steps": []}))
        for bad in ("girl with a smiling face", "wall with the words BUY NOW", "sign"):
            with self.subTest(bad):
                self.assertIn("names", self.refused(GOOD[:-1] + " beside a " + bad + "."))
        self.refused(("Zuppa di carote in a deep bowl con panna and a lot of crostini in a creamy crema, servita calda con olio, "
                                              "pepe nero, timo fresco, mandorle tostate e prezzemolo tritato finemente sopra."))

    def test_the_dish_by_its_own_name(self):
        for title, line, text in (("Ramen", "200 g Ramen-Nudeln", "A steaming bowl of noodle soup with %s in the broth, topped "
                                                                  "with sliced spring onions and a soft glow of golden fat."),
                                  ("Hühnerbrühe mit Nudeln", "200 g Nudeln", "A clear golden chicken soup with fine %s in the "
                                                                             "deep bowl, topped with chopped green herbs and tiny golden drops of fat."),
                                  ("Brownies", "200 g Nudeln", "A dark and moist chocolate cake with %s on the plate, cut in neat "
                                                               "squares with a thin and crackled crust on the top."),
                                  ("Erbsensuppe", "500 g Erbsen", "A bright green pea soup, creamy and smooth, in a deep bowl "
                                                                  "with a swirl of cream and a few whole peas on the top.")):
            r = {"title": title, "ingredients": [line], "steps": []}
            self.assertTrue(picture_order.check(text.replace("%s", "noodles"), r), title)

    def test_more_words_for_meat(self):
        for word, line in (("beef", "500 g Gehacktes"), ("beef", "8 gehaktballetjes"), ("venison", "500 g Wild"), ("goose", "1 Martinsgans")):
            r = {"title": "Eintopf", "ingredients": [line, "200 g Nudeln"], "steps": []}
            self.assertTrue(picture_order.check("A deep bowl with noodles and browned pieces of %s in a dark and shiny gravy, "
                                                "topped with fresh herbs and served hot on the table." % word, r), line)
            self.assertIn(word, self.refused("A deep bowl with noodles and pieces of %s in a dark and shiny gravy, topped with "
                                             "fresh herbs and served hot on the table." % word,
                                             {"title": "Eintopf", "ingredients": ["2 uien, gehakt", "gehacktes Basilikum",
                     "200 g Nudeln"], "steps": []}))

    def test_a_wish_may_add_things_but_no_people(self):
        with_salad = "A golden breaded cutlet with a green salad and a glass of water on a dark background, served on a plate."
        dish = {"title": "Schnitzel", "ingredients": ["4 Schnitzel", "2 Eier"], "steps": []}
        self.assertEqual(picture_order.check(with_salad, dish, True), with_salad)
        self.refused(with_salad, dish)
        with self.assertRaises(ai.Unusable):
            picture_order.check(with_salad[:-1] + " held by a chef.", dish, True)

    def test_people_and_writing(self):
        for word in ("family", "kids", "a lady", "guests", "a couple", "a baby", "a waiter", "a cook", "fingers", "captions", "typography",
                     "a slogan",
                     "a brand name", "a menu", "a newspaper"):
            with self.subTest(word):
                self.assertIn("names", self.refused(GOOD[:-1] + " beside " + word + "."))
        for fine in ("baby carrots", "baby spinach", "hand-cut herbs", "a couple of herbs", "a man-sized portion"):
            with self.subTest(fine):
                self.assertTrue(picture_order.check(GOOD[:-1] + " and " + fine + ".", SOUP))
        self.assertFalse(picture_order._FRAME.search("fish fingers and a chef's salad"))

    def test_no_other_dish_beside_it_and_not_another_dish(self):
        self.assertIn("cake", self.refused(GOOD[:-1] + " next to a cake plate."))
        self.assertIn("biscuits", self.refused(GOOD[:-1] + " with a few biscuits."))
        for more in ("pizza", "pancakes", "burger", "fries", "sandwiches"):
            with self.subTest(more):
                self.assertIn("names", self.refused(GOOD[:-1] + " next to " + more + "."))
        self.assertIn("fit", self.refused("A golden waffle stack with a glossy syrup and fresh mint on top, served on a plate."))


class Order(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        p = mock.patch.object(ingredients, "_language", return_value="de")
        p.start()
        self.addCleanup(p.stop)
        self.rid = db.save_recipe(SOUP)
        self.r = db.recipe(self.rid)

    def ask(self, *answers):
        def question(prompt, urgent=False, check=None):
            self.prompt = prompt
            a = answers[min(self.asked.call_count, len(answers)) - 1]
            if isinstance(a, Exception):
                raise a
            check(a)
            return a, "gemini"
        self.asked = mock.Mock(side_effect=question)
        return mock.patch.object(ai, "question_json", self.asked)

    def test_kept_until_the_recipe_changes(self):
        with self.ask({"description": GOOD}):
            first = picture_order.order(self.r)
            self.assertEqual(picture_order.order(db.recipe(self.rid)), first)
            self.assertEqual(self.asked.call_count, 1)
            self.assertNotIn("wishes", self.prompt)
            self.assertEqual(first, dish_picture.photo(GOOD))
            for part in ("food photograph", "45 degree", "No text", "no people"):
                self.assertIn(part, first)
            db.save_recipe(dict(self.r, ingredients=[*SOUP["ingredients"], "1 Stange Lauch"]), self.rid)
            picture_order.order(db.recipe(self.rid))
            self.assertEqual(self.asked.call_count, 2)
            self.assertNotIn("picture_order", db.recipe(self.rid))
            for n, junk in enumerate(("junk", "[1]", "null", '{"key": 1}'), 3):
                db.run("UPDATE recipes SET picture_order=?", junk)
                self.assertEqual(picture_order.order(db.recipe(self.rid)), first)
                self.assertEqual(self.asked.call_count, n)
            picture_order.order(dict(SOUP))                                        # a recipe not stored yet
        self.assertEqual(self.asked.call_count, 7)

    def test_no_phone_number_or_address_leaves(self):
        private = dict(SOUP, title="Omas Suppe 0171 1234567", ingredients=[*SOUP["ingredients"], "Fragen an erna@example.com"],
                       steps=["Kochen.", "Anruf unter 030.123.45.67.", "030", "123\n45 68",
                              "Um 18 Uhr servieren."])
        with self.ask({"description": GOOD}):
            picture_order.order(private)
            for text in ("1234567", "123.45", "45 68", "erna", "@"):
                self.assertNotIn(text, self.prompt)
            for text in ("Omas Suppe", "Fragen an", "Kochen. Anruf unter", "Um 18 Uhr servieren."):
                self.assertIn(text, self.prompt)
        self.assertEqual(picture_order.check('" %s "' % GOOD, SOUP), GOOD)          # (spaces at the ends are no reason)
        with self.assertRaises(ai.Unusable):                                       # nor by way of the text AI's answer
            picture_order.check(GOOD[:-1] + ", 030 123 45 67.", SOUP)

    def test_what_it_is_kept_for(self):
        with self.ask({"description": GOOD}):
            picture_order.order(self.r)
            db.save_recipe(dict(self.r, steps=["Alles kochen.", "Mit Petersilie bestreuen."]), self.rid)
            picture_order.order(db.recipe(self.rid))
            self.assertEqual(self.asked.call_count, 2)
            with mock.patch.object(picture_order, "VERSION", "another"):           # other rules since an update
                picture_order.order(db.recipe(self.rid))
            self.assertEqual(self.asked.call_count, 3)

    def test_nobody_waits_for_a_slow_ai(self):
        go, done = threading.Event(), threading.Event()

        def slow(prompt, urgent=False, check=None):
            go.wait(10)
            return {"description": GOOD}, "gemini"
        real = db.run

        def run(*a):
            real(*a)
            done.set()
        with mock.patch.object(ai, "question_json", slow), mock.patch.multiple(picture_order, PATIENCE=0.05, IN_LINE=0.05), \
                mock.patch("builtins.print") as said, \
                mock.patch.object(db, "run", run):
            self.assertEqual(picture_order.order(self.r), dish_picture.description(self.r))
            self.assertIn("no answer within", said.call_args.args[1])
            self.assertEqual(picture_order.order(self.r), dish_picture.description(self.r))      # it is still at it: no second question
            self.assertIn("still busy", said.call_args.args[1])
            go.set()
            self.assertTrue(done.wait(10))
        self.assertEqual(picture_order.order(db.recipe(self.rid)), dish_picture.photo(GOOD))      # its answer is kept all the same

    def test_asked_once_for_the_same_recipe(self):
        real, waiting = picture_order._ask, []

        def ask(r, wish):                                          # a second one comes while the first is being written
            waiting.append(threading.Thread(target=lambda: waiting.append(picture_order.order(self.r))))
            waiting[0].start()
            return real(r, wish)
        with self.ask({"description": GOOD}), mock.patch.object(picture_order, "_ask", ask):
            first = picture_order.order(self.r)
            waiting[0].join(10)
        self.assertEqual((waiting[1], self.asked.call_count), (first, 1))

    def test_no_worker_for_it(self):
        with self.ask({"description": GOOD}), mock.patch("builtins.print"):
            for spawn in (mock.Mock(side_effect=RuntimeError("can't start new thread")), mock.Mock(return_value=None)):
                with mock.patch.object(runtime, "spawn", spawn):
                    self.assertEqual(picture_order.order(self.r), dish_picture.description(self.r))
            jobs = []                                                              # all workers busy: it comes when nobody waits any more
            with mock.patch.object(runtime, "spawn", lambda job, *a: jobs.append(job) or jobs), mock.patch.object(picture_order, "PATIENCE", 0):
                self.assertEqual(picture_order.order(self.r), dish_picture.description(self.r))
            jobs[0]()
            self.asked.assert_not_called()
            self.assertEqual(picture_order.order(self.r), dish_picture.photo(GOOD))            # the next one is served again

    def test_a_busy_database_costs_no_picture(self):
        with self.ask({"description": GOOD}), mock.patch.object(db, "run", side_effect=sqlite3.OperationalError("locked")), \
                mock.patch.object(db, "one", side_effect=sqlite3.OperationalError("locked")):
            self.assertEqual(picture_order.order(self.r), dish_picture.photo(GOOD))

    def test_a_wish_against_something(self):
        with self.ask({"description": GOOD[:-1] + " and crispy bacon."}):
            for wish in ("ohne Petersilie, mit Speck", "no parsley but with bacon"):
                self.assertIn("crispy bacon.", picture_order.order(self.r, wish))
        for wish in ("ohne Speck", "no bacon please", "mehr Nudeln, kein Speck"):
            with self.subTest(wish), self.ask({"description": GOOD[:-1] + " and crispy bacon."}), mock.patch("builtins.print"):
                self.assertNotIn("bacon.", picture_order.order(self.r, wish).replace(wish, ""))
        self.assertEqual(picture_order.wish_of("mehr Nudeln, Rückfragen 0171 1234567"), "mehr Nudeln, Rückfragen")

    def test_a_wish_is_for_one_picture_only(self):
        wish = "  mit \"mehr\" Nudeln\nund Speck " + "x" * 300
        with self.ask({"description": GOOD[:-1] + " and crispy bacon."}):
            self.assertIn("bacon", picture_order.order(self.r, wish))              # wished for: may be named
            self.assertIn('wishes for this picture, describe it like that: "mit mehr Nudeln und Speck x', self.prompt)
            self.assertEqual(len(picture_order.wish_of(wish)), picture_order.WISH)
        self.assertIsNone(db.one("SELECT picture_order o FROM recipes")["o"])
        with self.ask(RuntimeError("no AI")), mock.patch("builtins.print"):
            self.assertIn('Wish of the cook: "mehr Nudeln".', picture_order.order(self.r, "mehr Nudeln"))

    def test_without_a_usable_answer_the_fixed_rules(self):
        for a in (RuntimeError("no AI"), {"description": "Nein."}, ["x"], OSError("away")):
            with self.subTest(a), self.ask(a), mock.patch("builtins.print"):
                self.assertEqual(picture_order.order(self.r), dish_picture.description(self.r))
        self.assertIsNone(db.one("SELECT picture_order o FROM recipes")["o"])

    def test_the_prompt(self):
        with self.ask({"description": GOOD}):
            picture_order.order(self.r)
        for part in ("Dish: Hühnersuppe", "- 3 Möhren", "\nBrühe\n", "Alles kochen.", "served in a deep bowl", "soup noodles"):
            self.assertIn(part, self.prompt)

    def test_stored_as_json(self):
        with self.ask({"description": GOOD}):
            picture_order.order(self.r)
        self.assertEqual(json.loads(db.one("SELECT picture_order o FROM recipes")["o"])["text"], GOOD)


if __name__ == "__main__":
    unittest.main()
