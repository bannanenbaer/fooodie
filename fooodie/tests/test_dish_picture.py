# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""What an AI picture should show: main ingredients in English, the right dish, a clear broth only where there is one."""
import unittest
from unittest import mock

import dish_picture
import ingredients

SOUP = {"title": "Klassische deutsche Hühnersuppe", "ingredients": [
    "## Brühe & Fleisch", "1 Suppenhuhn (alternativ ca. 1 kg Hähnchenschenkel)", "ca. 2,5–3 l kaltes Wasser", "1–2 TL Salz (später abschmecken)",
    "## Aromaten", "1 Zwiebel (halbiert, gern mit Schale)", "1–2 Lorbeerblätter", "5–8 schwarze Pfefferkörner", "3–5 Pimentkörner",
    "optional 2 Nelken oder ein kleines Stück Ingwer", "## Gemüse (für Brühe & Einlage)",
    "1 Bund Suppengemüse (Möhren, Lauch, Knollensellerie, Petersilie; optional Pastinake oder Petersilienwurzel)",
    "nach Wunsch extra Möhrenwürfel oder Erbsen", "## Einlage", "ca. 200 g Suppennudeln", "frisch gehackte Petersilie"],
    "steps": ["Das Fleisch mit kaltem Wasser bedecken.", "Die Brühe durch ein feines Sieb gießen."]}
VEGETABLES = "soup vegetables (carrots, leek, celeriac)"


def dish(title, *lines, steps=()):
    return {"title": title, "ingredients": list(lines), "steps": list(steps)}


class Picture(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(ingredients, "_language", return_value="de")
        p.start()
        self.addCleanup(p.stop)

    def main(self, *a):
        return dish_picture.main_ingredients(dish(*a))

    def test_chicken_soup(self):
        self.assertEqual(dish_picture.main_ingredients(SOUP), ["cooked chicken meat", VEGETABLES, "soup noodles", "onion", "parsley"])
        t = dish_picture.description(SOUP)
        for part in ('"Klassische deutsche Hühnersuppe" (chicken soup)', "clear, golden broth", "Served in a deep bowl"):
            self.assertIn(part, t)
        for part in ("–", "TL", "plate", "water", "salt", "Wasser", "Salz", "##", "Nelken", "Erbsen", "clove"):
            self.assertNotIn(part, t)

    def test_amounts_are_never_left_over(self):
        for line in ("1–2 Zucchini", "2,5–3 kg Zucchini", "1-2 Zucchini", "½ Zucchini", "ca. 2 Zucchini", "1 bis 2 Zucchini", "2 x 200 g Zucchini"):
            with self.subTest(line):
                self.assertEqual(self.main("Pfanne", line), ["zucchini"])

    def test_main_things_first_and_six_at_most(self):
        self.assertEqual(self.main("Bunte Pfanne", "1 Bund Petersilie", "1 Knoblauchzehe", "200 g Feta", "250 g Basmatireis", "2 Möhren",
                                   "500 g Hackfleisch", "1 Zucchini", "1 Dose Mais"),
                         ["ground beef", "carrot", "zucchini", "basmati rice", "sweetcorn", "feta"])
        # what gives the dish its name comes first
        self.assertEqual(self.main("Zwiebelsuppe", "4 Scheiben Baguette", "6 Zwiebeln", "1 l Rinderbrühe", "50 g Butter")[0], "onion")

    def test_optional_ones_are_left_out(self):
        self.assertEqual(self.main("Pfanne", "2 Möhren", "Parmesan (optional)", "nach Belieben Feta", "## Topping (optional)", "1 Avocado",
                                   "## Dazu", "1 Gurke"), ["carrot", "cucumber"])

    def test_names(self):
        for line, english in (("500 g grüner Spargel", "asparagus"), ("1 Bund Schnittlauch", "chives"), ("2 Süßkartoffeln", "sweet potato"),
                              ("2 onions", "onion"), ("500 g pollo", "chicken"), ("1 Kohlrabi", "kohlrabi"), ("300 g rosa Zauberbeere", "rosa zauberbeere")):
            with self.subTest(line):
                self.assertEqual(self.main("Pfanne", line), [english])
        with mock.patch.object(ingredients, "_language", return_value="en"):         # peppers, not the spice
            self.assertEqual(self.main("Pfanne", "2 Paprika", "1 TL Paprika"), ["bell pepper"])

    def test_what_it_is_served_on(self):
        for title, table in (("Kürbissuppe", "in a deep bowl"), ("Rinderbrühe mit Einlage", "in a deep bowl"), ("Linseneintopf", "in a deep bowl"),
                             ("Tomato Soup", "in a deep bowl"), ("Soupe à l'oignon", "in a deep bowl"), ("Beef Stew", "in a deep bowl"),
                             ("Käsekuchen", "on a cake plate"), ("Schoko-Kirsch-Torte", "on a cake plate"), ("Carrot Cake", "on a cake plate"),
                             ("Pfannkuchen", "on a plate"), ("Flammkuchen", "on a plate"), ("Pancakes", "on a plate"), ("Fish Cakes", "on a plate"),
                             ("Suppenhuhn mit Reis", "on a plate"), ("Lasagne", "on a plate")):
            with self.subTest(title):
                self.assertIn("Served %s on a home" % table, dish_picture.description({"title": title}))

    def test_eggs_are_not_seen_in_a_cake(self):
        self.assertEqual(self.main("Käsekuchen", "4 Eier", "1 kg Quark", "300 g Mehl", "200 g Zucker"), ["quark"])
        self.assertEqual(self.main("Kartoffelsalat", "4 Eier", "1 kg Kartoffeln"), ["potato", "egg"])

    def test_clear_broth_only_without_doubt(self):
        for clear, r in ((True, dish("Nudelsuppe", "1 l Gemüsebrühe", "200 g Nudeln")),
                         (True, dish("Klare Gemüsesuppe", "3 Kartoffeln")),
                         (False, dish("Nudelsuppe", "200 g Nudeln")),                                       # no word of a broth
                         (False, dish("Kürbissuppe", "1 l Gemüsebrühe")),
                         (False, dish("Gemüsesuppe", "1 l Gemüsebrühe", "200 ml Sahne")),
                         (False, dish("Gemüsesuppe", "1 l Gemüsebrühe", steps=["Alles fein pürieren."])),
                         (False, dish("Rindergulasch", "500 ml Brühe"))):
            with self.subTest(r["title"], ingredients=r["ingredients"]):
                self.assertEqual("clear, golden broth" in dish_picture.description(r), clear)

    def test_the_dish_in_english(self):
        for title, english in (("Hühnersuppe", "chicken soup"), ("Kartoffelsalat mit Speck", "potato salad"), ("Käsekuchen", "cheesecake"),
                               ("Omas Apfelkuchen", "apple cake"), ("Rindergulasch", "beef goulash"), ("Pfannkuchen", "pancakes"),
                               ("Gemüse-Auflauf", "vegetable baked casserole"), ("Eierkuchen", "pancakes")):
            with self.subTest(title):
                self.assertIn('"%s" (%s)' % (title, english), dish_picture.description({"title": title}))
        for title in ("Chicken Soup", "Spaghetti Bolognese", "Reiskuchen"):         # English already, or nothing known
            with self.subTest(title):
                self.assertIn('the dish "%s". Served' % title, dish_picture.description({"title": title}))

    def test_nothing_known_or_far_too_much(self):
        self.assertIn('the dish "home cooking". Served on a plate', dish_picture.description({}))
        t = dish_picture.description({"title": 'A "quoted"\n name ' + "x" * 500, "ingredients": ["1 " + "y" * 5000] * 500, "steps": None})
        self.assertIn('the dish "A quoted name xxx', t)
        self.assertLess(len(t), 500)


if __name__ == "__main__":
    unittest.main()
