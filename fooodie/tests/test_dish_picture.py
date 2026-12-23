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
                         ["ground meat", "carrot", "zucchini", "basmati rice", "sweetcorn", "feta"])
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

    def test_no_group_name_for_something_else(self):
        for line, english in (("400 g Seelachsfilet", "saithe fillet"), ("1 Granatapfel", "pomegranate"), ("300 g Thunfischsteak", "tuna steak"),
                              ("500 g Tintenfisch", "squid"), ("500 g Wildschwein", "wild boar"), ("500 g Hirschgulasch", "diced venison"),
                              ("500 g Rinderhack", "ground beef"), ("500 g Lammhackfleisch", "ground lamb"), ("4 Hähnchenbrustfilets", "chicken breast"),
                              ("1 Wunderapfel", "wunderapfel"), ("200 g geräucherter Tofu", "tofu"),
                              ("300 g vegetarisches Hackfleisch", "vegetarian ground meat"), ("300 g veganes Hack", "vegetarian ground meat")):
            with self.subTest(line):
                self.assertEqual(self.main("Pfanne", line), [english])
        self.assertIn('"Vegane Frikadellen" (vegetarian meatballs)', dish_picture.description({"title": "Vegane Frikadellen"}))
        self.assertIn('"Veganes Allerlei" (vegetarian).', dish_picture.description({"title": "Veganes Allerlei"}))

    def test_only_the_product_itself_is_vegetarian(self):
        for line, english in (("500 g Hackfleisch (alternativ veganes Hack)", "ground meat"), ("400 g Hackfleisch oder Sojagranulat", "ground meat"),
                              ("600 g Hähnchen in Soja-Soße", "chicken"), ("250 g Lachs, nicht vegan", "salmon"),
                              ("250 g Hackfleisch ohne Soja", "ground meat"), ("4 vegane Würstchen", "vegetarian sausages"),
                              ("0,5 kg veganes Hack", "vegetarian ground meat"), ("200 g Hackfleisch (vegan)", "vegetarian ground meat"),
                              ("1 Pck. (250 g) veganes Hackfleisch", "vegetarian ground meat")):
            with self.subTest(line):
                self.assertEqual(self.main("Pfanne", line)[0], english)

    def test_the_whole_dish_is_vegetarian(self):
        for title, free in (("Vegetarische Paella", True), ("Vegetarische Paella mit Huhn", False), ("Vegane Bowl mit veganem Hähnchen", True),
                            ("Vegetarischer Auflauf mit Reis und Speck", False), ("Vegane Pfanne ohne Hähnchen", True), ("Paella", False),
                            ("Veggie-Tag: Schnitzel vom Schwein", False), ("Vegane Nudeln mit Tamarinde", True)):
            with self.subTest(title):
                self.assertEqual(dish_picture.meat_free(title), free)
                self.assertEqual("(vegetarian" in dish_picture.dish({"title": title}), free)

    def test_minced_meat_of_no_known_animal(self):
        self.assertIn("(ground meat baked casserole)", dish_picture.dish(dish("Hackauflauf", "500 g Hackfleisch")))
        self.assertIn("(vegetarian ground meat baked casserole)", dish_picture.dish(dish("Hackauflauf", "400 g veganes Hack", "2 Möhren")))
        self.assertIn("(ground meat baked casserole)", dish_picture.dish(dish("Hackauflauf", "200 g veganes Hack", "300 g Hackfleisch")))
        self.assertIn("(ground meat baked", dish_picture.dish(dish("Hackauflauf", "200 g veganes Hack", "300 g gewürztes Hackfleisch")))

    def test_of_after_a_measure_is_no_or(self):
        for line in ("1 cup of vegan mince", "2 lbs. of vegetarian mince", "400 g of plant-based mince", "1 pack of veggie mince",
                     "400g of vegan mince", "4 rashers of vegan bacon", "1 cup (200 g) of vegan mince"):
            with self.subTest(line):
                self.assertTrue(dish_picture.without_meat(line))
                self.assertIn("vegetarian", self.main("Pan", line)[0])
        for line in ("300 g gehakt of vegetarisch gehakt", "rundergehakt 300 g of vegetarisch gehakt",
                     "1 cup of mince or vegan mince", "1 lb of beef with vegan cheese"):
            with self.subTest(line):
                self.assertFalse(dish_picture.without_meat(line))

    def test_nothing_private_in_the_name(self):
        for title, left in (("Omas Suppe 0171 1234567", "Omas Suppe"), ("Suppe von erna@example.com", "Suppe von"), ("Suppe (030) 123456", "Suppe"),
                            ("Suppe 030 / 123456", "Suppe"), ("Suppe 0171.123.45.67", "Suppe"), ("Suppe 07031 – 12 34 56", "Suppe"),
                            ("Kuchen 01.02.2026", "Kuchen 01.02.2026"), ("Soupe 01.23.45.67.89", "Soupe"), ("Soupe 06.12.34.56.78", "Soupe"),
                            ("Kuchen 01.02.2026 18 Uhr", "Kuchen 01.02.2026 18 Uhr"), ("Menü 01.02.2026 – 03.04.2026", "Menü 01.02.2026 – 03.04.2026"),
                            ("Suppe +49 171 123 45 67", "Suppe"), ("Suppe 030\n123\t45\xa067", "Suppe"),
                            ("Suppe 030\u2011123\u201145\u201167", "Suppe"),
                            ("Suppe von erna @ example.com", "Suppe von"), ("Suppe 030 — 123 45 67", "Suppe"), ("Suppe 030 \u2212 123 45 67", "Suppe"),
                            ("Suppe + 49 171 123 45 67", "Suppe"), ("Mehl + 100 200 300 g", "Mehl + 100 200 300 g"),
                            ("Suppe 180—200 °C", "Suppe 180—200 °C"),
                            ("Auflauf 1200-1500 g", "Auflauf 1200-1500 g"), ("Kuchen 24.12.2026", "Kuchen 24.12.2026")):
            with self.subTest(title):
                self.assertEqual(dish_picture.public(title), left)
                self.assertIn('The dish "%s"' % left, dish_picture.dish({"title": title}))

    def test_a_text_without_end_takes_no_time(self):
        self.assertEqual(len(dish_picture.public("x" * 10 ** 6)), 1000)

    def test_small_words_and_prefixes(self):
        for line, english in (("Zwei Eier", "egg"), ("300 g TK-Erbsen", "peas"), ("200 g TK-Garnelen", "shrimp"), ("1 Bio-Zitrone", "lemon")):
            with self.subTest(line):
                self.assertEqual(self.main("Pfanne", line), [english])
        # a name that does not stand in the line as such is kept
        self.assertEqual(dish_picture._in_line("zwiebel", "2 rote"), "zwiebel")

    def test_a_phone_number_or_address_stays_here(self):
        for amount in ("200-250 g", "250-300g", "1000-1200 g", "10000 g", "1 1/2-2 1/2 kg", "150/200 g", "2 Dosen (400/240 g)"):
            with self.subTest(amount):
                self.assertEqual(self.main("Pfanne", amount + " Kartoffeln"), ["potato"])
        self.assertEqual(self.main("Pfanne", "Erna 0171/1234567", "Erna 0171 12 34 567"), [])
        self.assertEqual(self.main("Pfanne", "Zutat von Bäckerei Schulz 030.123.45.67", "Schulz (030) 123 45 67",
                                   "Schulz 030\n123\n45\n67"), [])
        self.assertEqual(self.main("Pfanne", "2 Möhren", "Gäste: Erna +49 171 1234567", "Fragen an erna@example.com"), ["carrot"])

    def test_what_it_is_served_on(self):
        for title, table in (("Kürbissuppe", "in a deep bowl"), ("Rinderbrühe mit Einlage", "in a deep bowl"), ("Linseneintopf", "in a deep bowl"),
                             ("Tomato Soup", "in a deep bowl"), ("Soupe à l'oignon", "in a deep bowl"), ("Beef Stew", "in a deep bowl"),
                             ("Käsekuchen", "on a cake plate"), ("Schoko-Kirsch-Torte", "on a cake plate"), ("Carrot Cake", "on a cake plate"),
                             ("Pfannkuchen", "on a plate"), ("Flammkuchen", "on a plate"), ("Pancakes", "on a plate"), ("Fish Cakes", "on a plate"),
                             ("Kippensoep", "in a deep bowl"), ("Tortellini in brodo", "in a deep bowl"), ("Appeltaart", "on a cake plate"),
                             ("Spinazietaart", "on a plate"), ("Zuppa inglese", "on a plate"), ("Torta di patate", "on a plate"),
                             ("Cake salé", "on a plate"), ("Suppenhuhn mit Reis", "on a plate"), ("Lasagne", "on a plate")):
            with self.subTest(title):
                self.assertIn("Served %s. On a home" % table, dish_picture.description({"title": title}))

    def test_eggs_are_not_seen_in_a_cake(self):
        self.assertEqual(self.main("Käsekuchen", "4 Eier", "1 kg Quark", "300 g Mehl", "200 g Zucker"), ["quark"])
        self.assertEqual(self.main("Kartoffelsalat", "4 Eier", "1 kg Kartoffeln"), ["potato", "egg"])

    def test_clear_broth_only_without_doubt(self):
        for clear, r in ((True, dish("Nudelsuppe", "1 l Gemüsebrühe", "200 g Nudeln")),
                         (True, dish("Klare Gemüsesuppe", "1 l Gemüsebrühe", "3 Kartoffeln")),
                         (True, dish("Kippensoep", "1 l bouillon")),
                         (False, dish("Nudelsuppe", "200 g Nudeln")),                                       # no word of a broth
                         (False, dish("Gemüsesuppe", "1 l Gemüsebrühe")),                                   # the name does not say so
                         (False, dish("Clear skin soup", "1 l broth")),
                         (False, dish("Hühnersuppe", "1 l Brühe", "200 ml Sahne")),
                         (False, dish("Hühnersuppe", "1 l Brühe", "2 EL Misopaste")),
                         (False, dish("Nudelsuppe", "1 l Gemüsebrühe", steps=["Mit dem Zauberstab fein mixen."])),
                         (False, dish("Rindfleischsuppe", "1 l Brühe", "1 Dose Tomaten")),
                         (False, dish("Rindergulasch", "500 ml Brühe"))):
            with self.subTest(r["title"], ingredients=r["ingredients"]):
                self.assertEqual("clear, golden broth" in dish_picture.description(r), clear)

    def test_the_dish_in_english(self):
        for title, english in (("Hühnersuppe", "chicken soup"), ("Kartoffelsalat mit Speck", "potato salad"), ("Käsekuchen", "cheesecake"),
                               ("Omas Apfelkuchen", "apple cake"), ("Rindergulasch", "beef goulash"), ("Pfannkuchen", "pancakes"),
                               ("Gemüse-Auflauf", "vegetable baked casserole"), ("Eierkuchen", "pancakes"), ("Zwiebelkuchen", "savoury onion tart"),
                               ("Kirschtomatensalat", "tomato salad"), ("Hackbraten", "meatloaf")):
            with self.subTest(title):
                self.assertIn('"%s" (%s)' % (title, english), dish_picture.description({"title": title}))
        for title in ("Chicken Soup", "Spaghetti Bolognese", "Reiskuchen"):         # English already, or nothing known
            with self.subTest(title):
                self.assertIn('The dish "%s". Served' % title, dish_picture.description({"title": title}))

    def test_nothing_known_or_far_too_much(self):
        self.assertIn('The dish "home cooking". Served on a plate', dish_picture.description({}))
        t = dish_picture.description({"title": 'A "quoted"\n name ' + "x" * 500, "ingredients": ["1 " + "y" * 5000] * 500, "steps": None})
        self.assertIn('The dish "A quoted name xxx', t)
        self.assertLess(len(t), 500)


if __name__ == "__main__":
    unittest.main()
