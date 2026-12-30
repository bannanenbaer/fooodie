# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Lead time (marinating days ahead) and parts made in the recipe itself (“Sud der Marinade”)."""
import time
import datetime as dt
import unittest
from unittest import mock

import ai
import api
import assist
import db as db
import ingredients
import plan
import prep
import reminders
import settings
import shopping

B = "Alex Example"
# the recipe from the report, with the headings of its page (emmikochteinfach.de/sauerbraten)
SAUERBRATEN = ["## FÜR DIE MARINADE", "250 ml Rotwein", "250 ml Wasser", "125 ml Rotweinessig", "120 g Zwiebel",
               "5 Pfefferkörner", "5 Wacholderbeeren", "3 Nelken", "1 Lorbeerblatt", "## FÜR DEN SAUERBRATEN",
               "1-1,2 kg magerer Rinderbraten (z. B. Rolle, Nuss)", "400 ml Sud der Marinade",
               "400 ml Rinderfond aus dem Glas (Alternativ Rinderbrühe)", "200 g Möhren", "130 g Zwiebeln",
               "10 Pfefferkörner", "5 Wacholderbeeren", "1 Lorbeerblatt"]
STEPS = ["Die 120 g Zwiebeln schälst du und schneidest sie in Ringe.",
         "Das Fleisch legst du in eine Schüssel und gießt die Marinade darüber. Die Schüssel stellst du für 3 bis 5 Tage "
         "in den Kühlschrank. Außerdem solltest du 1 mal täglich den Braten wenden.",
         "Am Tag der Zubereitung nimmst du den Sauerbraten mindestens 1 Stunde vorher aus dem Kühlschrank."]
CHRISTMAS = dt.date(2026, 12, 25)


def recipe(title, ingr, steps=("Kochen.",)):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": list(steps)})


class Lead(unittest.TestCase):
    def test_sauerbraten(self):
        self.assertEqual(prep.lead(STEPS, SAUERBRATEN), {"min": 3, "max": 5, "what": "marinate", "step": 1})

    def test_heading_of_the_ingredients(self):
        self.assertEqual(prep.lead([], ["## Der Sauerbraten muss mindestens drei Tage marinieren, gerne auch 5 Tage",
                                        "250 ml Rotwein"]), {"min": 3, "max": 5, "what": "marinate", "step": None})

    def test_kinds_and_units(self):
        self.assertEqual(prep.lead(["Kichererbsen über Nacht einweichen."]), {"min": 1, "max": 1, "what": "soak", "step": 0})
        self.assertEqual(prep.lead(["Den Teig 24 Stunden im Kühlschrank ruhen lassen."])["max"], 1)
        self.assertEqual(prep.lead(["Marinate the chicken for 2-3 days."]), {"min": 2, "max": 3, "what": "marinate", "step": 0})
        self.assertEqual(prep.lead(["Rest for 48 hours."])["max"], 2)
        self.assertEqual(prep.lead(["24 bis 48 Stunden marinieren."]), {"min": 1, "max": 2, "what": "marinate", "step": 0})
        # the time in the sentence after the one that says what it is for
        self.assertEqual(prep.lead(["Das Fleisch in der Marinade einlegen. 3 bis 5 Tage warten."])["max"], 5)
        self.assertEqual(prep.lead(["1 Tag im Kühlschrank ruhen lassen."])["max"], 1)          # “Tag”, one day
        self.assertEqual(prep.lead(["Einen Tag marinieren."])["max"], 1)
        # a time that belongs to something else in the next sentence
        self.assertIsNone(prep.lead(["Die Marinade darüber gießen. Den Braten 3 Tage vorher kaufen."]))
        self.assertEqual(prep.lead(["Im Kühlschrank 5 bis 3 Tage ziehen lassen."])["min"], 3)      # order of the numbers

    def test_no_lead(self):
        for steps in (["Den Teig 2 Stunden ruhen lassen."],            # the same day
                      ["Hält sich 3 Tage im Kühlschrank."],               # keeping, not preparing
                      ["Den Braten 3 Tage vorher kaufen."],               # a time without anything to prepare
                      ["0 Tage marinieren."], ["30 Tage im Kühlschrank reifen lassen."],    # no real lead
                      ["Die Marinade darüber gießen."], [], None):
            self.assertIsNone(prep.lead(steps), steps)

    def test_the_longest_counts(self):
        steps = ["Über Nacht marinieren.", "Bohnen 2 bis 3 Tage einweichen.", "Dann 1 bis 3 Tage ruhen lassen.",
                 "Danach 1 Tag ruhen lassen."]
        self.assertEqual(prep.lead(steps), {"min": 2, "max": 3, "what": "soak", "step": 1})

    def test_two_preparations_give_the_stricter_latest_day(self):
        self.assertEqual(prep.lead(["3 bis 5 Tage marinieren.", "Die Bohnen 4 Tage einweichen."]),
                         {"min": 4, "max": 5, "what": "marinate", "step": 0})
        self.assertEqual(prep.lead(["2 Tage marinieren.", "Die Bohnen 4 bis 6 Tage einweichen."])["min"], 4)

    def test_start_days(self):
        lead = {"min": 3, "max": 5}
        self.assertEqual(prep.start_days(CHRISTMAS, lead), (dt.date(2026, 12, 20), dt.date(2026, 12, 22)))
        self.assertEqual(prep.start_days("2026-12-25", lead), (dt.date(2026, 12, 20), dt.date(2026, 12, 22)))


class LoneHeading(unittest.TestCase):
    """An ingredient written as a heading is bought and read out, the name of a part is not – the rule of the marks."""
    CASES = ((["## Erdnüsse", "", "## Für den Teig", "200 g Mehl"], ["Erdnüsse", "", "200 g Mehl"]),
             (["## Für den Kuchen", "## Teig", "200 g Mehl", "## 50 g Erdnüsse"], ["200 g Mehl", "50 g Erdnüsse"]),
             (["## Kuchen", "200 g Mehl"], ["200 g Mehl"]), (["## Kapern:"], ["Kapern"]), ([], []), (None, []),
             (["## Zutaten für 4 Personen", "## Teig", "1 Ei", "## Zubereitung"], ["1 Ei"]),
             (["## 200 g Salz", "## 2 Eier", "## Capers", "## Salz und Pfeffer"],
              ["200 g Salz", "2 Eier", "Capers", "Salz und Pfeffer"]),
             (["## Salz&Pfeffer", "## Salz & Pfeffer"], ["Salz", "Pfeffer", "Salz", "Pfeffer"]),
             (["## Salz, Pfeffer", "## Äpfel", "## 2 Äpfel", "## Butter / Öl", "## 50 g Salz, fein"],
              ["Salz", "Pfeffer", "Äpfel", "2 Äpfel", "Butter / Öl", "50 g Salz, fein"]))
    # titles, parts of the dish and notes: no food, or only its name
    NO_FOOD = ("Kuchen", "Lasagne für 4 Personen", "Lasagne", "Mürbeteig", "Für 4 Personen", "4 Portionen", "Marinade",
               "2 Tage vorher", "5-Minuten-Soße", "1. Schritt", "Für die helle Soße", "Für die Nudeln", "Toppings",
               "Außerdem", "Optional", "Tipp", "Nährwerte", "Steps", "To serve", "Préparation", "Preparación",
               "Elaboración", "Preparazione", "Bereiding", "12 Muffins", "16 Stück", "4 bis 6 Personen",
               "24 cm Springform", "180 °C Ofen", "½ Stunde vorher", "1. Eier trennen", "Kartoffelsalat",
               "Nudeln mit Soße", "Ohne Ei", "Tomato sauce",
               "Apple pie", "Tarte aux pommes", "Salsa de tomate", "Torta di mele")

    def test_no_food_stays_a_heading(self):
        for name in self.NO_FOOD:
            for lines in (["## " + name, "## Boden", "200 g Mehl"], ["200 g Mehl", "## " + name]):
                self.assertEqual(prep.to_buy(lines), ["200 g Mehl"], name)

    def test_on_the_list(self):
        for lines, bought in self.CASES:
            self.assertEqual(prep.to_buy(lines), bought, lines)

    def test_read_out(self):
        for lines, bought in self.CASES:
            recipe = {"title": "T", "ingredients": lines}
            with mock.patch.object(assist, "_recipe_off", return_value=recipe), \
                    mock.patch.object(assist, "_enumerate", side_effect=" | ".join) as said:
                assist.ingredients("T", None, "de")
            spoken = [z.replace(" g ", " Gramm ") for z in bought if z]
            self.assertEqual([x.args[0] for x in said.call_args_list], [spoken] if spoken else [], lines)


class Made(unittest.TestCase):
    def test_sud_of_the_marinade(self):
        bought = prep.to_buy(SAUERBRATEN)
        self.assertNotIn("400 ml Sud der Marinade", bought)
        self.assertIn("400 ml Rinderfond aus dem Glas (Alternativ Rinderbrühe)", bought)
        self.assertFalse(any(ingredients.is_heading(z) for z in bought))
        self.assertEqual(len(bought), len(SAUERBRATEN) - 3)

    def test_jar_liquid_other_forms_of_the_product(self):
        # Copilot on #192: gherkins, products made of it, its own package, dry goods behind a comma, a source in the note
        comes_with_it = [["4 gherkins", "2 tbsp pickle juice"], ["4 gherkins", "2 tbsp gherkin juice"],
                         ["1 Dose Kichererbsen (abgetropft, trocken getupft)", "100 ml Aquafaba"],
                         ["1 Dose Kichererbsen, geröstet", "100 ml Aquafaba"],
                         ["1 can chickpeas, rinsed and dried", "aquafaba"],
                         ["1 Glas Kapern", "3 EL Einlegeflüssigkeit aus dem Glas (von Kapern)"],
                         ["1 Glas mit Gewürzgurken", "2 EL Gurkenwasser"], ["Gurken (aus dem Glas)", "2 EL Gurkenwasser"],
                         ["Kichererbsen aus der Dose", "Aquafaba"], ["1 can of chickpeas", "aquafaba"],
                         ["1 Dose Kichererbsen mit Kräutern", "Aquafaba"], ["1/4 cup dill pickle chips", "2 tbsp pickle juice"],
                         ["1 Dose Kichererbsen", "Aquafaba aus 1 Dose Kichererbsen"], ["1 Dose Kichererbsen", "Aquafaba, aus der Dose"]]
        for lines in comes_with_it:
            self.assertEqual(prep.to_buy(lines), lines[:1], lines)
        bought = [["250 g Hummus aus Kichererbsen", "100 ml Aquafaba"], ["1 jar pickle relish", "2 tbsp pickle juice"],
                  ["1 Dose Kichererbsen", "1 Packung Aquafaba"], ["1 Dose Kichererbsen", "100 ml Aquafaba (1 Packung)"],
                  ["200 g Kichererbsen, getrocknet", "100 ml Aquafaba"], ["250 g Kichererbsen (über Nacht eingeweicht)", "100 ml Aquafaba"],
                  ["200 g chickpeas, soaked overnight", "aquafaba"], ["200 g Kichererbsen (Trockengewicht)", "100 ml Aquafaba"],
                  ["1 Dose Kichererbsen", "1 Pck. Aquafaba"], ["1 Dose Kichererbsen", "Aquafaba, 1 Packung"],
                  ["1 Dose Kichererbsen", "200 ml Aquafaba (1 kleine Packung)"], ["1 Dose Kichererbsen", "Aquafaba (Tetrapack)"],
                  ["1 Dose Kichererbsen", "1 Dose Aquafaba"], ["1 can chickpeas", "1 can aquafaba"],
                  ["4 Gewürzgurken", "1 kleine Flasche Gurkenwasser"], ["4 pickles", "1 small bottle pickle juice"],
                  ["200 g Kichererbsen Nudeln", "100 ml Aquafaba"], ["1 bag chickpea chips", "aquafaba"], ["1 tsp pickle powder", "2 tbsp pickle juice"],
                  ["1 Dose Mais", "3 EL Einlegeflüssigkeit aus dem Glas (von Kapern)"]]
        for lines in bought:
            self.assertEqual(prep.to_buy(lines), lines, lines)

    def test_only_the_liquid_itself_and_only_from_what_lies_in_one(self):
        # Copilot on #192: too much on the list beats an ingredient that is missing
        can, gherkins = "1 Dose Kichererbsen", "4 Gewürzgurken"
        for source, line in ((can, "200 g vegane Mayonnaise mit Aquafaba"), (can, "200 g Aquafaba-Mayonnaise"),
                             (can, "200 g aquafaba mayonnaise"), (can, "2 Aquafaba Kuchen"), (can, "Mayonnaise (Aquafaba)"),
                             (can, "1 l Wasser mit Aquafaba"), (can, "Saft-Schorle mit Aquafaba"),
                             (gherkins, "500 g Hähnchenbrust (in Gurkenwasser mariniert)"),
                             ("1 Glas Senf", "3 EL Einlegeflüssigkeit"), ("1 Glas Honig", "2 EL Abtropfwasser"),
                             # a second ingredient in the line, another product or source after it (independent review)
                             (can, "Aquafaba und 200 g Zucker"), (can, "6 EL Aquafaba, 150 g Zucker"), (can, "Aquafaba (mit 200 g Zucker)"),
                             (gherkins, "Gurkenwasser, Senf, Mayonnaise"), (gherkins, "Gurkenwasser/Weißweinessig"),
                             (can, "aquafaba, 1 cup sugar"), (can, "Aquafaba für Baiser, 200 g Zucker"), (can, "aquafaba, sucre"),
                             (can, "aquafaba for meringue, plus 1 cup sugar"), (can, "Aquafaba zum Backen und Zucker"),
                             (can, "Aquafaba für Baiser mit 200 g Zucker"), (gherkins, "Gurkenwasser zum Abschmecken mit Salz"),
                             ("4 pickles", "pickle juice from the jar with 1 tsp sugar"), (can, "Aquafaba zum Binden 200 g Zucker"),
                             (gherkins, "Gurkenwasser aus dem Glas 1 TL Senf"), ("4 pickles", "pickle juice for brining 2 chicken breasts"),
                             (can, "Aquafaba zum Binden\n200 g Zucker"), (can, "Aquafaba aus der Dose. 200 g Zucker"),
                             (can, "Aquafaba aus der Dose • Zucker"), (can, "Aquafaba für Baiser–200 g Zucker"), (can, "Aquafaba für Baiser ½ TL Weinstein"),
                             (gherkins, "Gurkenwasser nach Geschmack Salz"), (can, "aquafaba to taste salt"),
                             (gherkins, "Gurkenwasser u. Senf"), (gherkins, "Etwas Dill, Gurkenwasser"),
                             ("4 pickles", "2 tbsp dill, 2 tbsp pickle juice"), (gherkins, "Etwas; Gurkenwasser"),
                             # the container or its size taken for the product (Copilot)
                             ("1 can chickpeas", "100 ml aquafaba from a 15-ounce can of white beans"),
                             ("1 can chickpeas", "aquafaba from a 15 oz. can white beans"),
                             ("1 large can chickpeas", "aquafaba from a large can of white beans"),
                             ("2 cans chickpeas", "aquafaba from the white bean can"),
                             ("1 can no salt added chickpeas", "aquafaba from a can of no salt added white beans"),
                             ("1 can low sodium chickpeas", "aquafaba from a large can of low sodium white beans"),
                             (can, "Aquafaba aus einer 400-g-Dose weißer Bohnen"), (can, "Aquafaba aus einer kleinen Dose weiße Bohnen"),
                             (can, "100 ml Saft, 3 EL Aquafaba"), (can, "Aquafaba (Pulver)"), (can, "Aquafaba als Pulver"),
                             (can, "aquafaba whipped cream"), (can, "Aquafaba (weiße Bohnen)"),
                             ("1 Glas Senf", "Einlegeflüssigkeit vom Senf"), ("1 Glas Honig, 2 Zwiebeln", "Einlegeflüssigkeit"),
                             ("1 Dose Kaffeebohnen", "Einlegeflüssigkeit"), ("1 Dose passierte Tomaten", "Abtropfwasser"),
                             ("1 Dose Bohnen/Kichererbsen", "Aquafaba"), ("1 jar lime pickle", "2 tbsp pickle juice"),
                             ("1 Glas Olivencreme", "Einlegeflüssigkeit"), ("1 jar pepper sauce", "2 tbsp brine from the jar")):
            with self.subTest(line, kept=True):
                self.assertEqual(prep.to_buy([source, line]), [source, line])
        for source, line in ((can, "Flüssigkeit (Aquafaba)"), (can, "Etwas Aquafaba zum Binden"), (can, "3 tbsp reserved aquafaba"),
                             (can, "6 EL Aquafaba, steif geschlagen"), (gherkins, "2 Esslöffel kaltes Gurkenwasser"),
                             (can, "100ml Aquafaba"), (can, "Aquafaba 100 ml"), (gherkins, "3 bis 4 EL Gurkenwasser"),
                             (can, "½ cup (120ml) aquafaba"), (can, "Aquafaba (ca. 100 ml), optional"), (can, "aquafaba at room temperature"),
                             ("4 pickles", "2 tbsp dill pickle juice"), (can, "1,5 EL Aquafaba aus 1 Dose Kichererbsen (400 g)"),
                             ("1 can chickpeas", "aquafaba from a 15-ounce can of chickpeas"),
                             ("1 can chickpeas", "aquafaba from the chickpea can"), ("1 can chickpeas", "aquafaba from a large can"),
                             (can, "Aquafaba aus einer kleinen Dose Kichererbsen"), (gherkins, "Gurkenwasser nach Geschmack"),
                             ("1 Glas Kapern", "Einlegeflüssigkeit aus dem Glas mit Kapern"), (can, "Kichererbsenwasser/Aquafaba"),
                             (can, "Flüssigkeit aus der Dose (Aquafaba)"), ("1 Glas Schattenmorellen", "Einlegeflüssigkeit"),
                             ("1 Glas Kapern", "3 EL Einlegeflüssigkeit"), ("1 Dose Mais", "50 ml Abtropfwasser"),
                             ("1 jar olives", "2 tbsp brine from the jar")):
            with self.subTest(line, kept=False):
                self.assertEqual(prep.to_buy([source, line]), [source])

    def test_a_line_from_the_net_is_not_searched_for_minutes(self):
        long = "3 EL Aquafaba " + "(" * 40_000
        start = time.monotonic()
        self.assertEqual(prep.to_buy(["1 Dose Kichererbsen", long]), ["1 Dose Kichererbsen", long])
        self.assertLess(time.monotonic() - start, 5)                   # (it took half a minute)

    def test_the_liquid_of_a_jar_comes_with_the_jar(self):
        # Benno's potato salad, 20.12.2026: “40 ml Gewürzgurkenfond” next to “4 Gewürzgurke” was on the shopping list
        salad = ["600 g Kartoffel (festkochend)", "4 Gewürzgurke", "40 ml Weißweinessig", "40 ml Gewürzgurkenfond"]
        self.assertEqual(prep.to_buy(salad), salad[:3])
        self.assertEqual(prep.to_buy(["1 Dose Kichererbsen", "Abtropfflüssigkeit der Kichererbsen", "3 EL Einlegeflüssigkeit",
                                      "Gurkenfond aus dem Glas", "1 Glas Cornichons"]), ["1 Dose Kichererbsen", "1 Glas Cornichons"])
        # nothing in the recipe brings the jar or can: the liquid itself is bought
        alone = ["3 Eiweiß", "Aquafaba (von 1 Dose Kichererbsen)", "4 Hähnchenschenkel", "500 ml Gurkenwasser", "2 cups pickle juice",
                 "1 Salatgurke"]                                            # a fresh cucumber has no jar
        self.assertEqual(prep.to_buy(alone), alone)
        # bought on its own after all
        bought = ["1 Dose Kichererbsen", "Aquafaba, gekauft", "4 Gewürzgurken", "Gurkenlake aus der Flasche", "250 ml Aquafaba (Packung)"]
        self.assertEqual(prep.to_buy(bought), bought)
        self.assertEqual(prep.to_buy(["1 Glas Kapern", "2 EL Einlegeflüssigkeit"]), ["1 Glas Kapern"])
        self.assertEqual(prep.to_buy(["2 Dosentomaten", "50 ml Abtropfflüssigkeit"]), ["2 Dosentomaten"])
        self.assertEqual(prep.to_buy(["1 can of beans", "brine from the jar"]), ["1 can of beans"])
        # CodeRabbit on #192: an unnamed liquid with nothing bought in a jar, can or pack is bought itself
        for lines in (["3 EL Einlegeflüssigkeit"], ["50 ml Abtropfwasser", "2 Zwiebeln"], ["## Glas", "3 EL Einlegeflüssigkeit"],
                      ["2 Pck. Vanillezucker", "3 EL Einlegeflüssigkeit"], ["1 Packung Spaghetti", "50 ml Abtropfwasser"],
                      ["200 g Glasnudeln", "3 EL Einlegeflüssigkeit"], ["1 cup olives (you can use capers)", "brine from the jar"]):
            self.assertEqual(prep.to_buy(lines), [z for z in lines if not z.startswith("##")], lines)
        # CodeRabbit on #192: chickpea flour or a heading brings no can; a liquid from the shop is bought
        for lines in (["100 g Kichererbsenmehl", "100 ml Aquafaba"], ["## Kichererbsen", "100 ml Aquafaba"],
                      ["1 Dose Kichererbsen", "100 ml Aquafaba aus dem Supermarkt"], ["4 Gewürzgurken", "Gurkenwasser aus dem Beutel"]):
            self.assertEqual(prep.to_buy(lines)[-1], lines[-1], lines)
        self.assertEqual(prep.to_buy(["2 Dosen Kichererbsen", "100 ml Aquafaba"]), ["2 Dosen Kichererbsen"])
        # CodeRabbit on #192: a glass of a drink brings no liquid; a can whose note names its liquid still brings it
        for lines in (["1 Glas Weißwein", "3 EL Einlegeflüssigkeit"], ["2 Gläser Milch", "50 ml Abtropfwasser"]):
            self.assertEqual(prep.to_buy(lines), lines, lines)
        self.assertEqual(prep.to_buy(["1 Glas Weißwein", "1 Dose Mais", "3 EL Einlegeflüssigkeit"]),
                         ["1 Glas Weißwein", "1 Dose Mais"])
        self.assertEqual(prep.to_buy(["1 Glas Rotwein-Dosenbirnen", "3 EL Einlegeflüssigkeit"]), ["1 Glas Rotwein-Dosenbirnen"])
        self.assertEqual(prep.to_buy(["1 Dose Kichererbsen (Aquafaba aufheben)", "100 ml Aquafaba"]),
                         ["1 Dose Kichererbsen (Aquafaba aufheben)"])
        # the liquid named only in a note is still the liquid; a jar packed in a drink is a jar
        self.assertEqual(prep.to_buy(["1 Dose Kichererbsen", "100 ml Flüssigkeit (Aquafaba)"]), ["1 Dose Kichererbsen"])
        self.assertEqual(prep.to_buy(["4 Gewürzgurken", "3 EL Flüssigkeit (Gurkenwasser)"]), ["4 Gewürzgurken"])
        self.assertEqual(prep.to_buy(["1 Dose Kichererbsen", "100 ml Kichererbsenwasser"]), ["1 Dose Kichererbsen"])
        self.assertEqual(prep.to_buy(["Flüssigkeit (Aquafaba) aus 1 Dose Kichererbsen", "1 Dose Kichererbsen"]),
                         ["1 Dose Kichererbsen"])
        self.assertEqual(prep.to_buy(["1 Glas Kapern", "3 EL Flüssigkeit (Einlegeflüssigkeit) aus dem Glas"]), ["1 Glas Kapern"])
        # CodeRabbit on #192: an alternative in a note is not bought; a named source must be bought; a quantity range
        alt = ["1 Dose Mais (Alternative: Kichererbsen)", "Aquafaba (von 1 Dose Kichererbsen)"]
        self.assertEqual(prep.to_buy(alt), alt)
        self.assertEqual(prep.to_buy(["1 Dose Mais", "3 EL Einlegeflüssigkeit von Kapern"]),
                         ["1 Dose Mais", "3 EL Einlegeflüssigkeit von Kapern"])
        self.assertEqual(prep.to_buy(["1 Glas Kapern", "3 EL Einlegeflüssigkeit von den Kapern"]), ["1 Glas Kapern"])
        self.assertEqual(prep.to_buy(["1 Glas Kapern", "brine from the jar"]), ["1 Glas Kapern"])
        self.assertEqual(prep.to_buy(["1–2 EL Flüssigkeit (Aquafaba) aus 1 Dose Kichererbsen", "1 Dose Kichererbsen"]),
                         ["1 Dose Kichererbsen"])
        for lines in (["1 Dose Mais", "Einlegeflüssigkeit aus 1 Glas Kapern"], ["1 Dose Mais, alternativ Kichererbsen", "Aquafaba"],
                      ["1 Dose Mais oder Kichererbsen", "Aquafaba"], ["1 Glas Olivenöl", "Einlegeflüssigkeit von Oliven"]):
            self.assertEqual(prep.to_buy(lines), lines, lines)
        self.assertEqual(prep.to_buy(["1 Glas Oliven", "Einlegeflüssigkeit aus 1 Glas Oliven"]), ["1 Glas Oliven"])
        self.assertEqual(prep.to_buy(["1 bis 2 EL Flüssigkeit (Aquafaba) aus 1 Dose Kichererbsen", "1 Dose Kichererbsen"]),
                         ["1 Dose Kichererbsen"])
        # CodeRabbit on #192 (third round): a genitive names the source; "from the store" is bought; a part made here
        # or a describing note is no can
        for lines in (["1 Dose Mais", "3 EL Einlegeflüssigkeit der Kapern"], ["1 Dose Kichererbsen", "100 ml Aquafaba from the store"],
                      ["200 g Kichererbsen aus der Marinade", "100 ml Aquafaba"], ["250 g Hummus (aus Kichererbsen)", "100 ml Aquafaba"]):
            self.assertEqual(prep.to_buy(lines)[-1], lines[-1], lines)
        self.assertEqual(prep.to_buy(["1 Glas Kapern", "3 EL Einlegeflüssigkeit der Kapern"]), ["1 Glas Kapern"])
        self.assertEqual(prep.to_buy(["Gurken (aus dem Glas)", "2 EL Einlegeflüssigkeit"]), ["Gurken (aus dem Glas)"])
        # CodeRabbit on #192 (fourth round): a dry form or another product brings no liquid; a qualified liquid
        for lines in (["1 Packung geröstete Kichererbsen", "100 ml Aquafaba"], ["250 g Gewürzgurken-Kartoffelsalat", "2 EL Gurkenwasser"]):
            self.assertEqual(prep.to_buy(lines), lines, lines)
        for lines in (["1 Dose Kichererbsen", "100 ml aufgefangene Flüssigkeit (Aquafaba) aus 1 Dose Kichererbsen"],
                      ["1 can chickpeas", "100 ml reserved liquid (aquafaba) from 1 can chickpeas"]):
            self.assertEqual(prep.to_buy(lines), lines[:1], lines)
        self.assertEqual(prep.to_buy(["1 Glas Gurken in Wasser", "2 EL Gurkenwasser"]), ["1 Glas Gurken in Wasser"])
        # CodeRabbit on #192 (fifth round): the product of a source phrase, not its adjective; an alternative liquid; a
        # dry product in both fallbacks
        for lines in (["1 Glas rote Paprika", "3 EL Einlegeflüssigkeit von roten Zwiebeln"], ["4 Gewürzgurken", "100 ml Aquafaba (statt Gurkenwasser)"],
                      ["1 Dose geröstete Erdnüsse", "3 EL Einlegeflüssigkeit"], ["1 Dose geröstete Erdnüsse", "3 EL Einlegeflüssigkeit von Erdnüssen"],
                      ["1 jar roasted peppers", "liquid of pickled onions"]):
            self.assertEqual(prep.to_buy(lines), lines, lines)
        # CodeRabbit on #192 (seventh round): every check without alternatives; a named source before the family
        for lines in (["1 Dose Kichererbsen", "100 ml Aquafaba (statt gekauftem Eiweiß)"], ["1 Dose Kichererbsen oder Aquafaba", "100 ml Aquafaba"],
                      ["1 Dose Kichererbsen (alternativ getrocknete Kichererbsen)", "100 ml Aquafaba"],
                      ["4 Gewürzgurken", "Abtropfwasser der Gewürzgurken"]):
            self.assertEqual(prep.to_buy(lines), lines[:1], lines)
        # CodeRabbit on #192 (eighth round): a purpose after the container; a source alias of the family
        for lines in (["4 Gewürzgurken", "2 EL Gurkenwasser aus dem Glas zum Abschmecken"], ["4 Cornichons", "2 EL Abtropfwasser der Cornichons"]):
            self.assertEqual(prep.to_buy(lines), lines[:1], lines)
        self.assertEqual(prep.to_buy(["1 Dose Mais", "2 EL Abtropfwasser der Cornichons"])[-1], "2 EL Abtropfwasser der Cornichons")
        self.assertEqual(prep.to_buy(["1 Dose Mais", "Einlegeflüssigkeit aus dem Glas mit Kapern"])[-1], "Einlegeflüssigkeit aus dem Glas mit Kapern")
        self.assertEqual(prep.to_buy(["1 Glas Kapern", "Einlegeflüssigkeit aus dem Glas mit Kapern"]), ["1 Glas Kapern"])
        cut = ["1 Glas Kapern", "Einlegeflüssigkeit aus dem Glas mit"]          # cut off: with what?
        self.assertEqual(prep.to_buy(cut), cut)
        # CodeRabbit on #192 (tenth round): the whole source phrase; inflections only; an English first capital
        for lines in (["1 Glas rote Paprika", "3 EL Einlegeflüssigkeit aus dem Glas mit eingelegten roten Zwiebeln"],
                      ["1 Glas Maisöl", "3 EL Einlegeflüssigkeit von Mais"], ["1 jar green peppers", "brine from the jar of Green onions"]):
            self.assertEqual(prep.to_buy(lines), lines, lines)
        for lines in (["1 Glas Rotkohl", "Einlegeflüssigkeit von Kapern aus dem Glas"], ["1 Dose Mais", "Abtropfwasser von Kichererbsen aus der Dose"],
                      ["1 Dose Mais", "Einlegeflüssigkeit aus dem Glas von den Kapern"]):
            self.assertEqual(prep.to_buy(lines), lines, lines)
        for lines in (["1 Dose Mais", "3 EL Einlegeflüssigkeit von Mais"], ["1 Glas Kaper", "3 EL Einlegeflüssigkeit von Kapern"],
                      ["1 Glas Champignons", "Abtropfwasser der Champignon"],
                      ["1 Glas Zwiebeln", "3 EL Einlegeflüssigkeit aus dem Glas mit eingelegten roten Zwiebeln"]):
            self.assertEqual(prep.to_buy(lines), lines[:1], lines)
        beans = ["1 Dose Kichererbsen", "100 ml Aquafaba von weißen Bohnen"]
        self.assertEqual(prep.to_buy(beans), beans)
        self.assertEqual(prep.to_buy(["1 Dose weiße Bohnen", "100 ml Aquafaba von weißen Bohnen"]), ["1 Dose weiße Bohnen"])
        # CodeRabbit on #192 (sixth round): an alternative is no jar liquid; "ohne" ends the source; English head noun
        for lines in (["1 Glas Kapern", "100 ml Gemüsebrühe (statt Gurkenwasser)"], ["1 Glas Salz", "3 EL Einlegeflüssigkeit von Kapern ohne Salz"],
                      ["1 jar green peppers", "brine from the jar of green onions"]):
            self.assertEqual(prep.to_buy(lines), lines, lines)
        self.assertEqual(prep.to_buy(["1 Dose Mais", "Abtropfwasser vom Mais zum Binden"]), ["1 Dose Mais"])
        kapern = "3 EL Einlegeflüssigkeit von Kapern zum Mais"
        self.assertEqual(prep.to_buy(["1 Dose Mais", kapern])[-1], kapern)
        for lines in (["1 Glas rote Zwiebeln", "3 EL Einlegeflüssigkeit von roten Zwiebeln"],
                      ["1 Glas Kapern", "3 EL Einlegeflüssigkeit von eingelegten Kapern"]):
            self.assertEqual(prep.to_buy(lines), lines[:1], lines)
        for dry in ("Kichererbsen (getrocknet, eingeweicht)", "Kichererbsen (400 g, getrocknet)"):
            self.assertEqual(prep.to_buy([dry, "100 ml Aquafaba"])[-1], "100 ml Aquafaba", dry)
        for lines in (["2 cans chickpeas, drained and patted dry", "aquafaba"], ["1 Dose Kichererbsen, trocken getupft", "100 ml Aquafaba"]):
            self.assertEqual(prep.to_buy(lines), lines[:1], lines)
        for lines in (["1 Glas Champignons in Wasser", "50 ml Abtropfwasser"],
                      ["1 Glas Sauerkirschen (mit Saft)", "3 EL Einlegeflüssigkeit"]):
            self.assertEqual(prep.to_buy(lines), lines[:1], lines)
        self.assertEqual(prep.to_buy(["1 Glas Gurken", "2 EL Gurkenwasser"]), ["1 Glas Gurken"])
        self.assertEqual(prep.to_buy(["Gurken (aus dem Glas)", "2 EL Gurkenwasser"]), ["Gurken (aus dem Glas)"])
        self.assertFalse(prep.made_here("40 ml Gewürzgurkenfond"))      # no part the recipe makes – only one it need not buy

    def test_an_earlier_part_by_its_heading(self):
        self.assertEqual(prep.to_buy(["## Für die Beize", "1 l Wasser", "## Braten", "1 kg Rind", "Beize", "Salz"]),
                         ["1 l Wasser", "1 kg Rind", "Salz"])
        # a bought marinade in its own group is bought; a heading without a word to go by names nothing
        self.assertEqual(prep.to_buy(["## Marinade", "200 ml fertige Marinade", "## 1.", "Wasser"]),
                         ["200 ml fertige Marinade", "Wasser"])
        self.assertTrue(prep.made_here("reserved pasta water"))
        self.assertFalse(prep.made_here("200 ml Marinade aus dem Glas"))          # bought ready-made
        self.assertFalse(prep.made_here("200 ml Marinade aus dem Supermarkt"))
        self.assertFalse(prep.made_here("Rinderfond aus dem Glas", ["## Für die Marinade"]))
        self.assertFalse(prep.made_here("Wasser", ["## Für den Teig"]))


class Headings(unittest.TestCase):
    PAGE = ["## FÜR DIE MARINADE", "250 ml Rotwein", "120 g Zwiebel", "## FÜR DEN SAUERBRATEN",
            "1-1,2 kg magerer Rinderbraten - z. B. Rolle, Nuss", "400 ml Sud der Marinade"]

    def test_only_into_the_page_s_own_lines(self):
        ingr = ["250 ml Rotwein", "120 g Zwiebel", "1-1,2 kg magerer Rinderbraten (z. B. Rolle, Nuss)", "400 ml Sud der Marinade"]
        self.assertEqual(ingredients.groups_insert(ingr, self.PAGE, same=True),
                         ["## FÜR DIE MARINADE"] + ingr[:2] + ["## FÜR DEN SAUERBRATEN"] + ingr[2:])
        changed = ["300 ml Weißwein", "2 Schalotten", "1 kg Schweinebraten", "400 ml Sud der Marinade"]   # changed by hand
        self.assertEqual(ingredients.groups_insert(changed, self.PAGE, same=True), changed)
        self.assertEqual(ingredients.groups_insert(changed, self.PAGE)[0], "## FÜR DIE MARINADE")    # a new import: positions
        self.assertEqual(ingredients.groups_insert([], self.PAGE, same=True), [])
        resorted = [ingr[2], ingr[3], ingr[0], ingr[1]]          # the same lines sorted anew by hand: no headings by position
        self.assertEqual(ingredients.groups_insert(resorted, self.PAGE, same=True), resorted)
        page = ["## Teig", "100 g Zucker", "200 g Mehl", "## Guss", "50 g Zucker", "2 Eier"]
        swapped = ["50 g Zucker", "200 g Mehl", "100 g Zucker", "2 Eier"]            # amounts count
        self.assertEqual(ingredients.groups_insert(swapped, page, same=True), swapped)
        page = ["## Teig", "Mehl", "Eier", "## Belag", "Milch", "Salz", "Butter"]
        shifted = ["Eier", "Milch", "Salz", "Butter", "Zucker"]                       # same number, other lines
        self.assertEqual(ingredients.groups_insert(shifted, page, same=True), shifted)
        page = ["## Teig", "1,5 kg Mehl", "## Guss", "15 kg Mehl"]
        self.assertEqual(ingredients.groups_insert(["15 kg Mehl", "1,5 kg Mehl"], page, same=True), ["15 kg Mehl", "1,5 kg Mehl"])
        page = ["## Teig", "100 g Zucker", "200 g Mehl", "## Guss", "50 g Zucker", "2 Eier"]
        added = ["75 g Zucker", "100 g Zucker", "200 g Mehl", "50 g Zucker", "2 Eier"]   # a line added by hand
        self.assertEqual(ingredients.groups_insert(added, page, same=True), added)
        page = ["## 酱", "1 EL 豆瓣酱", "## 菜", "1 EL 豆豉酱"]
        self.assertEqual(ingredients.groups_insert(["1 EL 豆豉酱", "1 EL 豆瓣酱"], page, same=True), ["1 EL 豆豉酱", "1 EL 豆瓣酱"])
        self.assertEqual(ingredients.groups_insert(["1 EL 豆瓣酱", "1 EL 豆豉酱"], page, same=True), page)
        page = ["## Teig", "1-2 Eier", "## Guss", "12 Eier"]                     # a range is not a number
        self.assertEqual(ingredients.groups_insert(["12 Eier", "1-2 Eier"], page, same=True), ["12 Eier", "1-2 Eier"])
        self.assertEqual(ingredients.groups_insert(["1 – 2 Eier", "12 Eier"], page, same=True)[0], "## Teig")
        self.assertEqual(ingredients.groups_insert(["12 Eier", "1—2 Eier"], ["## Teig", "1—2 Eier", "## Guss", "12 Eier"],
                                                   same=True), ["12 Eier", "1—2 Eier"])
        self.assertNotEqual(ingredients._same_key("1~2 Eier"), ingredients._same_key("1—2 Eier"))   # a typed tilde is no range
        self.assertNotEqual(ingredients._same_key("1\u20102 Eier"), ingredients._same_key("12 Eier"))   # every dash (U+2010 …)
        self.assertEqual(ingredients._same_key("1\u20102 Eier"), ingredients._same_key("1 - 2 Eier"))
        self.assertEqual(ingredients._same_key("1/2 Tasse"), ingredients._same_key("1 / 2 Tasse"))  # no dash
        for one, other, same in (("0.5 Bund", "½ Bund", True), ("0,5 Bund", "1/2 Bund", True),
                                 ("1.5 kg", "1 ½ kg", True),
                                 ("1½ kg", "1 1/2 kg", True), ("0.33 l", "⅓ l", True),
                                 ("0,667 l", "2/3 l", True), ("0.337 l", "⅓ l", False), ("0.3 l", "⅓ l", False),
                                 ("1 1/16 kg", "26 kg", False), ("1 1 / 16 kg", "1 1/16 kg", True),
                                 ("1 15/16 oz can", "10.9375 oz can", False), ("1 16/16 oz can", "11 oz can", False),
                                 ("1  15/16 oz can", "1 15/16 oz can", True), ("1 500 g", "1500 g", False),
                                 ("1 400 g can beans", "1400 g can beans", False),
                                 ("1, 500 g", "1,500 g", False), ("1.-2 EL", "1.2 EL", False),
                                 ("1234567890.1 g", "1234567890 g", False),
                                 ("1/7 g", "0.142857142857143 g", False), ("1/7 g", "0.1428571429 g", False),
                                 ("१/२ कप", "½ कप", True),
                                 ("1.0625 cups", "1 1/16 cups", True), ("1.6667 cups", "1 2/3 cups", True),
                                 ("1 / 1½ g", "10.5 g", False), ("1 16 oz can", "116 oz can", False),
                                 ("1 (400 g) Dose", "1400 g Dose", False),
                                 ("1½ 15/16 oz can", "1.5 0.9375 oz can", True),
                                 ("½-1 Bund", "0.5 – 1 Bund", True),
                                 ("0.4 Bund", "½ Bund", False), ("1.250 g", "1,25 g", False),
                                 ("1/0 Bund", "1 Bund", False),
                                 ("5 Bund", "½ Bund", False), ("1234567890123,5 g", "1234567890123 g", False),
                                 ("1 1 / 2 Tassen", "1 1/2 Tassen", True), ("1 1 / 2 Tassen", "10,5 Tassen", False),
                                 ("1 1/0 Tassen", "1 Tassen", False), ("Farina tipo 00", "Farina tipo 0", False),
                                 ("0,001 g", "0,003 g", False), ("0,997 kg", "1 kg", False)):
            with self.subTest(one):
                self.assertEqual(ingredients._same_key(one) == ingredients._same_key(other), same)
        page = ["## Dal", "½ Bund Koriander", "## Raita", "200 g Joghurt"]
        self.assertEqual(ingredients.groups_insert(["0.5 Bund Koriander", "200 g Joghurt"], page, same=True),
                         ["## Dal", "0.5 Bund Koriander", "## Raita", "200 g Joghurt"])
        long_line = "1 Prise Salz " + "x" * 400                                     # stored cut to 300 characters
        self.assertEqual(ingredients.groups_insert([long_line[:300], "2 Eier"], ["## A", long_line, "## B", "2 Eier"], same=True),
                         ["## A", long_line[:300], "## B", "2 Eier"])
        self.assertEqual(ingredients._same_key("1\ue0002 Eier"), ingredients._same_key("12 Eier"))   # nor the mark itself
        page = ["## क", "1 कप चना", "## ख", "1 कप चीनी"]                      # vowel marks count
        self.assertEqual(ingredients.groups_insert(["1 कप चीनी", "1 कप चना"], page, same=True), ["1 कप चीनी", "1 कप चना"])
        self.assertEqual(ingredients.groups_insert(["▢ 1 कप चना", "1 कप चीनी"], page, same=True)[0], "## क")


class Shopping(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        settings.current.clear()

    def tearDown(self):
        settings.current.clear()

    def test_list_without_the_sud_and_once_per_ingredient(self):
        rid = recipe("Sauerbraten", SAUERBRATEN, STEPS)
        with mock.patch.object(plan, "today", return_value=dt.date(2026, 12, 19)), \
                mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI")):
            plan.suggest(CHRISTMAS.isoformat(), rid, B)
            items = shopping.compute([], start="2026-12-19", days=7, remember=False)["items"]
        self.assertFalse([x for x in items if "Sud" in x], items)
        self.assertEqual(len([x for x in items if "Pfefferkörner" in x]), 1, items)
        self.assertEqual(len([x for x in items if "wiebel" in x]), 1, items)


class Remind(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        settings.current.clear()
        self.rid = recipe("Sauerbraten", SAUERBRATEN, STEPS)
        plan.suggest(CHRISTMAS.isoformat(), self.rid, B)

    def tearDown(self):
        settings.current.clear()

    def sent(self, day, hour=19, **switches):
        settings.current.update(switches)
        out = []
        reminders.check(dt.datetime.combine(day, dt.time(hour, 5)), lambda n, t, x, z: out.append((t, x)), list)
        return out

    def test_marinade_reminder_on_the_first_and_the_last_day(self):
        self.assertEqual(self.sent(dt.date(2026, 12, 19), thaw_remind=True), [])
        self.assertEqual(self.sent(dt.date(2026, 12, 20), thaw_remind=True),
                         [("⏳ Rechtzeitig vorbereiten", "Sauerbraten am Freitag 25.12.: heute marinieren (3–5 Tage vorher).")])
        self.assertEqual(self.sent(dt.date(2026, 12, 20), thaw_remind=True), [])          # once a day
        self.assertEqual(self.sent(dt.date(2026, 12, 21), thaw_remind=True), [])          # once for the start
        self.assertEqual(self.sent(dt.date(2026, 12, 22), thaw_remind=True),
                         [("⏳ Rechtzeitig vorbereiten", "Sauerbraten am Freitag 25.12.: spätestens heute marinieren.")])
        self.assertEqual(self.sent(dt.date(2026, 12, 23), thaw_remind=True), [])

    def test_planned_late_and_switched_off(self):
        self.assertEqual(self.sent(dt.date(2026, 12, 20)), [])                         # reminder off: nothing
        self.assertEqual(self.sent(dt.date(2026, 12, 21), thaw_remind=True)[0][1],
                         "Sauerbraten am Freitag 25.12.: heute marinieren (3–5 Tage vorher).")
        self.assertEqual(reminders.prepare(dt.date(2026, 12, 22))[0]["kind"], "latest")
        db.run("INSERT INTO reminded VALUES (?,?)", "prep 2026-12-25 %d latest" % self.rid, "2026-12-22")
        self.assertEqual(reminders.prepare(dt.date(2026, 12, 22)), [])

    def test_a_dessert_of_the_menu_and_its_own_notification(self):
        dessert = recipe("Tiramisu", ["250 g Mascarpone"], ["Über Nacht im Kühlschrank ruhen lassen."])
        plan.course_add("2026-12-26", "dessert", B, recipe_id=dessert)
        plan.course_add("2026-12-26", "starter", B, text="Brot")          # a course without a recipe: nothing to prepare
        targets = []
        settings.current.update(thaw_remind=True)
        reminders.check(dt.datetime(2026, 12, 25, 19, 5), lambda n, t, x, z: targets.append((x, z)), list)
        self.assertEqual(targets, [("Tiramisu am Samstag 26.12.: heute vorbereiten.",
                                    "prep-2026-12-26-%d" % dessert)])
        with mock.patch.object(plan, "today", return_value=dt.date(2026, 12, 25)):
            self.assertEqual(api._lead_shown(db.recipe(dessert))["date"], "2026-12-26")

    def test_a_course_with_a_lead_time_is_bought_in_time(self):
        dessert = recipe("Tiramisu", ["250 g Mascarpone"], ["Über Nacht im Kühlschrank ruhen lassen."])
        course = plan.course_add("2026-12-26", "dessert", B, recipe_id=dessert)
        plan.course_add("2026-12-25", "side", B, recipe_id=recipe("Salat", ["1 Gurke"]))     # no lead: as before
        f = [x for x in reminders.missing_shopping(dt.date(2026, 12, 24), []) if x["title"] != "Sauerbraten"]
        self.assertEqual([(x["title"], x["prep"]) for x in f], [("Tiramisu", "2026-12-25")])
        cid = course["id"] if isinstance(course, dict) else db.one("SELECT id FROM courses WHERE recipe_id=?", dessert)["id"]
        db.run("INSERT INTO shopped VALUES (?,?,?)", "2026-12-26", -cid, 0)
        self.assertEqual([x for x in reminders.missing_shopping(dt.date(2026, 12, 24), []) if x["title"] == "Tiramisu"], [])

    def test_nobody_reached_is_told_again(self):
        settings.current.update(thaw_remind=True)
        reached = []
        reminders.check(dt.datetime(2026, 12, 20, 19, 5), lambda n, t, x, z: reached.append(x) or [], list)
        reminders.check(dt.datetime(2026, 12, 21, 19, 5), lambda n, t, x, z: reached.append(x) or [B], list)
        reminders.check(dt.datetime(2026, 12, 21, 19, 6), lambda n, t, x, z: reached.append(x) or [B], list)
        self.assertEqual(len(reached), 2)

    def test_one_day_lead_is_one_reminder(self):
        rid = recipe("Kichererbsen-Curry", ["250 g Kichererbsen"], ["Kichererbsen über Nacht einweichen."])
        plan.suggest("2026-12-27", rid, B)
        self.assertEqual([p["kind"] for p in reminders.prepare(dt.date(2026, 12, 26))], ["start"])
        recipe("Ohne Vorlauf", ["1 Zwiebel"])
        self.assertEqual(reminders.prepare(dt.date(2026, 12, 27)), [])

    def test_shopping_reminder_comes_before_the_marinade(self):
        # the evening before the first day of marinating: what it needs is still to buy
        f = reminders.missing_shopping(dt.date(2026, 12, 19), [])
        self.assertEqual((f[0]["title"], f[0]["kind"], f[0]["prep"]), ("Sauerbraten", "not_on_list", "2026-12-20"))
        self.assertNotIn("400 ml Sud der Marinade", f[0]["ingredients"])
        self.assertEqual(reminders.missing_shopping(dt.date(2026, 12, 18), []), [])     # too early
        out = self.sent(dt.date(2026, 12, 19), hour=17, shopping_check=True)
        self.assertEqual(out[0][1], "Sauerbraten (Freitag, Vorbereitung ab Sonntag 20.12.): steht noch nicht auf der Einkaufsliste")
        db.run("INSERT INTO shopped VALUES (?,?,?)", CHRISTMAS.isoformat(), self.rid, 0)
        f = reminders.missing_shopping(dt.date(2026, 12, 20), ["1,2 kg magerer Rinderbraten"])
        self.assertEqual((f[0]["kind"], f[0]["prep"]), ("pending", "2026-12-20"))
        self.assertEqual(reminders.missing_shopping(dt.date(2026, 12, 20), []), [])

    def test_meal_without_lead_on_the_usual_day(self):
        rid = recipe("Suppe", ["1 Zwiebel"])
        plan.suggest("2026-12-21", rid, B)
        f = reminders.missing_shopping(dt.date(2026, 12, 20), [])
        self.assertEqual([(x["title"], x["prep"]) for x in f], [("Suppe", None), ("Sauerbraten", "2026-12-20")])


class RecipeView(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        settings.current.clear()

    def test_lead_with_the_next_planned_day(self):
        rid = recipe("Sauerbraten", SAUERBRATEN, STEPS)
        r = db.recipe(rid)
        self.assertEqual(api._lead_shown(r), {"min": 3, "max": 5, "what": "marinate", "step": 1})     # not planned
        with mock.patch.object(plan, "today", return_value=dt.date(2026, 12, 21)):
            plan.suggest(CHRISTMAS.isoformat(), rid, B)
            self.assertEqual(api._lead_shown(r)["start"], "2026-12-21")          # planned late: from today
            self.assertEqual((api._lead_shown(r)["date"], api._lead_shown(r)["latest"]), ("2026-12-25", "2026-12-22"))
        with mock.patch.object(plan, "today", return_value=dt.date(2026, 12, 23)):
            self.assertEqual(api._lead_shown(r)["max"], 5)                        # too late to begin: no dates
            self.assertNotIn("date", api._lead_shown(r))
        self.assertIsNone(api._lead_shown(db.recipe(recipe("Suppe", ["1 Zwiebel"]))))
        self.assertEqual(api._lead_shown({"steps": ["Über Nacht einweichen."], "ingredients": []})["max"], 1)

    def test_plain_brine(self):
        self.assertEqual(prep.to_buy(["1 can olives, brine reserved", "brine"]), ["1 can olives, brine reserved"])
        self.assertEqual(prep.to_buy(["1 jar pickles, pickle brine reserved", "2 tbsp pickle juice"]), ["1 jar pickles, pickle brine reserved"])
        self.assertEqual(prep.to_buy(["1 jar olives", "brine to taste"]), ["1 jar olives"])
        # Copilot on #192: “brine” alone was left on the list although the pickles bring it
        for jar in ("1 jar pickles", "1 jar pickles in a light brine", "1 jar pickles, sliced in the jar",
                    "1 jar pickles in brine", "1 jar of pickles, brine reserved", "1 can olives (in brine)",
                    "2 jars gherkins with their brine"):
            for brine in ("brine", "1/2 cup brine", "3 tbsp reserved brine", "2 tbsp Brine from the jar", "50 ml pickle brine"):
                if "olives" in jar and "pickle" in brine:
                    continue
                with self.subTest(jar=jar, brine=brine):
                    self.assertEqual(prep.to_buy([jar, brine]), [jar])
        # nothing that brings it, another product, or its own source line: it stays
        for lines in (["brine"], ["4 chicken breasts", "2 cups brine"], ["1 jar honey", "brine"], ["1 jar pickles", "200 g brine shrimp"],
                      ["1 can olives", "50 ml pickle brine"], ["1 cup brine from 1 jar of pickles"], ["1 jar pickles", "1 bag brine mix"],
                      ["1 jar pickles", "brine, 200 g sugar"],
                      # Copilot: packed in something else, wherever the line says so
                      ["1 jar olives in oil", "1/2 cup brine"], ["1 jar olives (in olive oil)", "brine"], ["1 jar capers, oil-packed", "brine"],
                      ["1 Glas Oliven in Olivenöl", "2 tbsp brine"], ["1 jar capers in salt", "brine"], ["1 jar marinated feta", "brine"],
                      ["1 jar tapenade with olives", "brine"], ["1 jar olives in garlic marinade", "brine"],
                      # independent review: the salt water for meat – a can of corn brings no brine
                      ["1 can corn", "brine"], ["1 can diced tomatoes", "4 cups brine"], ["1 jar pickles", "brine for the chicken"],
                      ["1 jar olives", "brine to cover the chicken"], ["1 jar honey, 2 olives", "brine"]):
            with self.subTest(lines):
                self.assertEqual(prep.to_buy(lines), lines)

    def test_jars_that_may_hold_no_brine(self):
        # independent review: only a jar whose every word is known brings brine – an unknown one costs one line too many
        for jar in ("1 jar olives, not in brine", "1 jar olives without brine", "1 jar capers (no brine)", "1 jar olives, brine discarded",
                    "1 Glas Oliven ohne Lake", "1 jar honey and olives", "1 jar mayonnaise, pickles", "1 jar olives/capers",
                    "1 jar feta dressing", "1 jar pickle mayo", "1 jar candied jalapeños", "1 can fried pickles", "1 jar salted capers",
                    "1 jar vacuum-packed olives", "1 jar olives in something new"):
            with self.subTest(jar=jar):
                self.assertEqual(prep.to_buy([jar, "1/2 cup brine"]), [jar, "1/2 cup brine"])
        for jar in ("1 jar pitted green olives, drained", "1 can (15 oz) sliced black olives", "1 kleines Glas Kapern", "1 jar olives in their brine",
                    "1 can tuna in brine", "1 jar dill pickle spears", "1 Glas Oliven in Lake"):
            with self.subTest(jar=jar):
                self.assertEqual(prep.to_buy([jar, "1/2 cup brine"]), [jar])
        for brine in ("5% brine", "1 l brine (5%)", "brine für das Hähnchen", "brine zum Einlegen"):         # made at home
            with self.subTest(brine=brine):
                self.assertEqual(prep.to_buy(["1 jar olives", brine]), ["1 jar olives", brine])


if __name__ == "__main__":
    unittest.main()
