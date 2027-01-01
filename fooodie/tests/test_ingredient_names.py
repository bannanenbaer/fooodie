# SPDX-FileCopyrightText: 2027 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Which product a recipe line names: what the shopping list writes for it, and in which section."""
import unittest

import i18n
import ingredients


class Names(unittest.TestCase):
    def setUp(self):
        self.addCleanup(i18n.apply, None)

    def on_the_list(self, language, line):
        i18n.apply(language)
        return [e["text"] for e in ingredients.summarize(ingredients.split(line))]

    def check(self, rows):
        for language, line, text in rows:
            with self.subTest(line):
                self.assertEqual(self.on_the_list(language, line), [text])

    def test_green_beans_and_single_berries_are_products_of_their_own(self):
        for language, line, text in (
                ("de", "500 g grüne Bohnen", "Grüne Bohnen: 500 g"),
                ("en", "1 lb green beans", "Green beans: 500 g"),
                ("es", "300 g de judías verdes", "Judías verdes: 300 g"),
                ("fr", "300 g de haricots verts", "Haricots verts: 300 g"),
                ("it", "300 g di fagiolini", "Fagiolini: 300 g"),
                ("nl", "300 g sperziebonen", "Sperziebonen: 300 g"),
                ("de", "150 g Erdbeeren", "Erdbeeren: 150 g"),
                ("de", "100 g Heidelbeeren", "Blaubeeren: 100 g")):
            with self.subTest(line):
                self.assertEqual(self.on_the_list(language, line), [text])
                self.assertEqual(ingredients.section(ingredients.split(line)[0]["name"]), "Obst & Gemüse")
        self.check((("de", "1 Erdbeere", "Erdbeeren: 20 g"),
                    ("de", "100 g Him- und Brombeeren", "Him- und Brombeeren: 100 g"),
                    ("de", "100 g Him- und Brombeeren (TK)", "TK-Him- und Brombeeren: 100 g"),
                    ("de", "100 g Him- & Brombeeren", "Him- und Brombeeren: 100 g"),
                    ("de", "100 g Him- und/oder Brombeeren", "Him- und Brombeeren: 100 g"),
                    ("de", "1 Schale Erdbeeren", "1 Becher Erdbeeren"),
                    ("de", "100 g Him- oder Brombeeren", "Himbeeren: 100 g")))
        self.assertEqual(self.on_the_list("de", "400 g weiße Bohnen"), ["1 Dose Weiße Bohnen (je 400 g)"])

    def test_the_size_of_a_can_is_no_part_of_the_name(self):
        self.check((("de", "1 kleine Dose Mais", "1 Dose Mais (je 285 g)"),
                    ("de", "1 große oder 2 kleine Dosen Mais", "1 Dose Mais (je 285 g)"),
                    ("de", "1 kleines Bund Petersilie", "Petersilie: 1 Bund"),
                    ("en", "1 large can of black beans", "1 can black beans (400 g each)"),
                    ("fr", "1 grande boîte de haricots rouges", "1 boîte de haricots rouges (de 400 g)"),
                    ("fr", "1 boîte d'épinards", "1 boîte d’épinards"),
                    ("nl", "1 groot blik bonen", "1 blik bonen (à 400 g)"),
                    ("de", "2 große Zwiebeln", "2 Zwiebeln")))

    def test_what_lies_in_oil_is_the_product(self):
        self.check((("de", "200 g schwarze Oliven in Öl", "Schwarze Oliven: 200 g"),
                    ("en", "200 g black olives in oil", "Black olives: 200 g"),
                    ("en", "200 g tuna in water", "Tuna: 200 g"),
                    ("de", "100 g getrocknete Tomaten in Öl", "Getrocknete Tomaten: 100 g"),
                    ("de", "50 ml Öl", "Öl: 50 ml")))

    def test_a_choice_whose_first_part_is_only_a_kind(self):
        self.check((("de", "2 EL weißer oder Apfelessig", "Apfelessig: 30 ml"),
                    ("de", "1 Würfel frische oder 1 Packung Trockenhefe", "Hefe: 1 Würfel"),
                    ("en", "1 lb white or sweet potatoes", "Sweet potato: 500 g"),
                    ("en", "2 orange, red or yellow bell peppers", "2 bell peppers"),
                    ("en", "1 orange, red apples", "1 orange"),
                    ("de", "2 große,501g", "2"),                  # a comma before a digit is no list of kinds
                    ("de", "1 Orange oder Zitrone", "1 Orange")))

    def test_two_foods_joined_by_a_sign(self):
        for line, texts in (("Salz + Pfeffer", ["Salz", "Pfeffer"]),
                            ("100 g Butter&Mehl", ["Butter", "Mehl"]),
                            ("Salz und Pfeffer und Salz", ["Salz", "Pfeffer"]),
                            ("200 g Mehl + Mehl", ["Mehl: 200 g"]),
                            ("100 g Butter + 50 g Zucker", ["Butter", "Zucker"]),
                            ("500 g Hackfleisch Rind + Schwein", ["Hackfleisch: 500 g"]),
                            ("500 g Rinderhack + Schweinehack", ["Hackfleisch: 500 g"]),
                            ("200 g Hähnchenbrust + Garnelen", ["Hähnchenbrust", "Garnelen"]),
                            ("500 g Rind + Schwein", ["Rind", "Schwein"]),
                            ("200 g Speck + 100 g Wurst", ["Speck", "Wurst"]),
                            ("100 g Butter & 50 g Mehl", ["Butter", "Mehl"])):
            with self.subTest(line):
                self.assertEqual(self.on_the_list("de", line), texts)

    def test_the_word_for_frozen_behind_the_name(self):
        self.check((("de", "300 g Erbsen (TK)", "TK-Erbsen: 300 g"),
                    ("en", "300 g peas (frozen)", "Frozen peas: 300 g"),
                    ("en", "1 bag of sliced peaches, frozen", "1 pack frozen peaches"),
                    ("de", "300 g Pfirsiche, tiefgekühlt", "TK-Pfirsiche: 300 g"),
                    ("en", "300 g peaches, frozen or fresh", "Peaches: 300 g"),
                    ("en", "300 g large or small frozen dumplings", "Frozen dumplings: 300 g"),
                    ("en", "300 g chopped or frozen dumplings", "Dumplings: 300 g"),
                    ("en", "300 g frozen peaches or freshly picked peaches", "Peaches: 300 g")))

    def test_what_comes_in_a_can_stands_with_the_cans(self):
        i18n.apply("de")
        for lines, section in ((["1 Dose Tomaten"], "Nudeln, Reis & Konserven"),
                               (["1 Dose grüne Bohnen"], "Nudeln, Reis & Konserven"),
                               (["1 Glas Himbeeren"], "Nudeln, Reis & Konserven"),
                               (["200 g Himbeeren (Glas)"], "Nudeln, Reis & Konserven"),
                               (["200 g Erdbeeren, in Gläser füllen"], "Obst & Gemüse"),
                               (["1 Glas Petersilie"], "Obst & Gemüse"),
                               (["200 g grüne Bohnen aus der Dose"], "Nudeln, Reis & Konserven"),
                               (["200 g grüne Bohnen (Dose)"], "Nudeln, Reis & Konserven"),
                               (["1 Dose Tomaten", "3 Tomaten"], "Obst & Gemüse"),
                               (["1 Dose Thunfisch"], "Fleisch & Fisch"),
                               (["Ravioli aus der Dose"], "Nudeln, Reis & Konserven")):
            with self.subTest(lines):
                foods = [z for line in lines for z in ingredients.split(line)]
                self.assertEqual([e["section"] for e in ingredients.sort(ingredients.summarize(foods))], [section])

    def test_green_beans_from_a_can_are_one_product_however_they_are_written(self):
        self.check((("de", "200 g grüne Bohnen (Dose)", "1 Dose Grüne Bohnen (je 400 g)"),
                    ("de", "2 Dosen Buschbohnen", "2 Dosen Grüne Bohnen (je 400 g)"),
                    ("de", "1 Glas grüne Bohnen", "1 Dose Grüne Bohnen (je 400 g)"),
                    ("de", "grüne Bohnen aus der Dose", "Dosenbohnen"),
                    ("de", "300 g grüne Bohnen, frisch oder aus der Dose", "Grüne Bohnen: 300 g"),
                    ("en", "200 g green beans (canned)", "1 can green beans (400 g each)"),
                    ("en", "300 g fresh or canned green beans", "Green beans: 300 g"),
                    ("en", "1 (14 oz) can green beans", "1 canned green beans"),
                    ("fr", "200 g de haricots verts en conserve", "1 boîte de haricots verts (de 400 g)"),
                    ("de", "2 Konservendosen grüne Bohnen", "2 Dosenbohnen"),
                    ("en", "1 can green beans, not drained", "1 can green beans (400 g each)"),
                    ("en", "1 can no-salt-added green beans", "1 can green beans (400 g each)"),
                    ("de", "ca. 1 Dose grüne Bohnen", "1 Dose Grüne Bohnen (je 400 g)"),
                    ("en", "1 can green beans, drained or undrained", "1 can green beans (400 g each)"),
                    ("de", "200 g grüne Bohnen (Glas oder Dose)", "1 Dose Grüne Bohnen (je 400 g)"),
                    ("de", "1 Dose oder 1 Glas grüne Bohnen", "1 Dose Grüne Bohnen (je 400 g)"),
                    ("en", "1 can or jar green beans", "1 can green beans (400 g each)"),
                    ("en", "1 jar of green beans", "1 can green beans (400 g each)"),
                    ("es", "200 g de judías verdes frescas, no en conserva", "Judías verdes: 200 g"),
                    ("en", "200 g green beans (canned or frozen)", "Green beans: 200 g"),
                    ("nl", "200 g sperziebonen, blik of vers", "Sperziebonen: 200 g"),
                    ("en", "green beans (1 can)", "Canned green beans"),
                    ("nl", "200 g sperziebonen, 1 glas water", "Sperziebonen: 200 g"),
                    ("nl", "200 g sperziebonen voor in de pot", "Sperziebonen: 200 g"),
                    ("it", "200 g di fagiolini freschi, non in scatola", "Fagiolini: 200 g"),
                    ("en", "200 g frozen green beans, can be replaced", "Frozen green beans: 200 g"),
                    ("fr", "1 boîte de haricots verts", "1 boîte de haricots verts (de 400 g)"),
                    ("es", "1 lata de judías verdes", "1 lata de judías verdes (de 400 g)"),
                    ("it", "1 scatola di fagiolini", "1 lattina di fagiolini (da 400 g)"),
                    ("nl", "1 blik sperziebonen", "1 blik sperziebonen (à 400 g)")))

    def test_of_two_foods_only_the_one_in_the_can_is_canned(self):
        i18n.apply("de")
        fresh, canned = "Obst & Gemüse", "Nudeln, Reis & Konserven"
        for line, sections in (("1 Dose Himbeeren und 200 g Heidelbeeren", [canned, fresh]),
                               ("200 g Himbeeren & 1 Glas Heidelbeeren", [fresh, canned]),
                               ("1 Dose Mais und 200 g grüne Bohnen", [canned, fresh])):
            with self.subTest(line):
                self.assertEqual([ingredients.line_section(z) for z in ingredients.split(line)], sections)

    def test_only_the_part_of_the_product_says_whether_it_is_canned(self):
        fresh, canned = "Obst & Gemüse", "Nudeln, Reis & Konserven"
        two = {"de": ("1 Dose Mais und 200 g grüne Bohnen", "1 Dose Himbeeren und frische Heidelbeeren"),
               "en": ("1 can corn and 200 g green beans", "1 can corn and fresh green beans"),
               "es": ("1 lata de maíz y 200 g de judías verdes", "1 lata de maíz y judías verdes frescas"),
               "fr": ("1 boîte de maïs et 200 g de haricots verts", "1 boîte de maïs et des haricots verts frais"),
               "it": ("1 scatola di mais e 200 g di fagiolini", "1 scatola di mais e fagiolini freschi"),
               "nl": ("1 blik maïs en 200 g sperziebonen", "1 blik maïs en verse sperziebonen")}
        one = {"de": ("• 1 Dose grüne Bohnen", "1 Dose grüne Bohnen oder TK-Spinat",
                      "1 Dose grüne Bohnen, nicht gefroren",
                      "• 1 Glas Himbeeren", "1 Dose Himbeeren oder TK-Spinat", "Himbeeren: 1 Glas"),
               "en": ("• 1 can green beans", "1 can green beans or frozen spinach",
                      "200 g green beans (canned), not frozen", "1 can ravioli or canned corn"),
               "es": ("• 1 lata de judías verdes", "1 lata de judías verdes o espinacas congeladas",
                      "judías verdes en conserva, no congeladas", "200 g de judías verdes en una lata"),
               "fr": ("• 1 boîte de haricots verts", "1 boîte de haricots verts ou des épinards surgelés",
                      "haricots verts (en boîte), pas surgelés"),
               "it": ("• 1 scatola di fagiolini", "1 scatola di fagiolini o spinaci surgelati",
                      "fagiolini in scatola, non surgelati"),
               "nl": ("• 1 blik sperziebonen", "1 blik sperziebonen of diepvriesspinazie",
                      "sperziebonen uit blik, niet bevroren")}
        for language in two:
            i18n.apply(language)
            lines = [(x, [canned, fresh]) for x in two[language]] + [(x, [canned]) for x in one[language]]
            for line, sections in lines:
                with self.subTest(line):
                    read = ingredients.split(line)
                    self.assertEqual([ingredients.line_section(z) for z in read], sections)
                    for z in read:
                        if ingredients.entry(z["name"]).get("shown"):    # the canned product, not the fresh one
                            self.assertEqual(sections, [canned])
        i18n.apply("de")
        for line, sections in (("1 Dose Tomaten + 200 g grüne Bohnen", [canned, fresh]),
                               ("1 Dose Tomatenmark und 200 g Tomaten", [canned, fresh]),
                               ("200 g Tomaten und 1 Dose Tomatenmark", [fresh, canned]),
                               ("1 Dose Tomaten oder Tomatenmark und 200 g Tomaten", [canned]),
                               ("1 Dose Ananas und 200 g Tomaten", [fresh]),
                               ("1 Dose grüne Bohnen, 200 g TK-Erbsen", [canned]),
                               ("1 Dose grüne Bohnen, abgetropft", [canned]),
                               ("grüne Bohnen, 1 Dose, abgetropft", [canned]),
                               ("grüne Bohnen, 1 Dose (400 g)", [canned]),
                               ("grüne Bohnen, eine Dose", [canned]),
                               ("ggf. 1 Dose grüne Bohnen", [canned]),
                               ("grüne Bohnen, ½ Dose (240 g Abtropfgewicht)", [canned]),
                               ("200 g Himbeeren, 1 Glas Sekt", [fresh]),
                               ("grüne Bohnen, 1 Dose Mais", [fresh]),
                               ("200 g Tomaten und 1 Dose Mais", [fresh, canned])):
            with self.subTest(line):
                self.assertEqual([ingredients.line_section(z) for z in ingredients.split(line)], sections)
        for line in ("1 Glas Himbeeren oder 300 g TK-Himbeeren", "1 Dose Himbeeren oder gefrorene Himbeeren",
                     "– 1 Glas Himbeeren", "☐ 1 Dose grüne Bohnen", "1 Dose grüne Bohnen oder 300 g TK-Bohnen"):
            with self.subTest(line):
                self.assertEqual([ingredients.line_section(z) for z in ingredients.split(line)], [canned])
        self.assertEqual([ingredients.line_section(z) for z in ingredients.split("1 Dose Kichererbsen und Himbeeren")],
                         [canned, fresh])
        shared = ingredients.split("1 Dose Himbeeren und Heidelbeeren")              # both in the one can
        self.assertEqual([ingredients.line_section(z) for z in shared], [canned, canned])

    def test_the_first_choice_is_bought_in_its_can(self):
        for language, line, text in (
                ("en", "1 can green beans or 300 g frozen green beans", "1 can green beans (400 g each)"),
                ("fr", "1 boîte de haricots verts ou 300 g de haricots verts surgelés",
                 "1 boîte de haricots verts (de 400 g)"),
                ("it", "1 scatola di fagiolini o 300 g di fagiolini surgelati", "1 lattina di fagiolini (da 400 g)"),
                ("nl", "1 blik sperziebonen of 300 g diepvries sperziebonen", "1 blik sperziebonen (à 400 g)"),
                ("nl", "1 blik maïs of 200 g sperziebonen", "1 blik maïs (à 285 g)"),
                ("nl", "200 g spinazie of broccoli", "Spinazie: 200 g"),
                ("nl", "1 blik maïs of paprika", "1 blik maïs (à 285 g)"),
                ("nl", "juice of 1 lemon", "Lemon"),                           # an English line on a Dutch list
                ("nl", "200 g rode of groene paprika", "2 paprika's")):
            with self.subTest(line):
                i18n.apply(language)
                self.assertEqual([x["text"] for x in ingredients.summarize(ingredients.split(line))], [text])

    def test_fresh_counts_for_its_own_food(self):
        for language, line, names in (("fr", "200 g de haricots verts et thym frais", ["haricots verts", "thym frais"]),
                                      ("nl", "200 g sperziebonen en verse tijm", ["sperziebonen", "verse tijm"])):
            with self.subTest(line):
                i18n.apply(language)
                self.assertEqual([z["name"] for z in ingredients.split(line)], names)

    def test_the_food_behind_a_dutch_choice_stays(self):
        i18n.apply("nl")
        for line in ("boter of olie en zout", "boter of olie of margarine en zout", "boter of olie en zout of peper"):
            with self.subTest(line):
                self.assertEqual([z["name"] for z in ingredients.split(line)], ["boter", "zout"])

    def test_minced_meat_of_two_animals_is_one_product(self):
        for language, line in (("en", "500 g minced beef + pork"), ("es", "500 g de carne picada ternera + cerdo"),
                               ("fr", "500 g de viande hachée bœuf + porc"), ("nl", "500 g gehakt rund + varken"),
                               ("it", "500 g di carne trita manzo + maiale")):
            with self.subTest(line):
                i18n.apply(language)
                self.assertEqual(len(ingredients.split(line)), 1)
        i18n.apply("en")
        for line, foods in (("ground cumin + pork", 2), ("500 g minced beef + pork + onions", 2),
                            ("500 g minced beef + pork + prawns + onions", 3), ("500 g beef + pork mince", 1)):
            with self.subTest(line):
                self.assertEqual(len(ingredients.split(line)), foods)
        i18n.apply("de")
        names = [z["name"] for z in ingredients.split("500 g Hackfleisch + Schweinefilet")]
        self.assertEqual(names, ["hackfleisch", "schweinefilet"])

    def test_a_word_taken_away_loses_no_second_food(self):
        i18n.apply("fr")
        for line in ("haricots verts et petits pois", "200 g de petits pois et haricots verts"):
            with self.subTest(line):
                self.assertEqual({z["name"] for z in ingredients.split(line)}, {"haricots verts", "petits pois"})

    def test_a_step_may_name_only_the_kind(self):
        i18n.apply("de")
        for line, step, found in (("300 g Erdbeeren", "Beeren waschen.", [[0]]),
                                  ("4 Nackensteaks", "Die Steaks grillen.", [[0]]),
                                  ("300 g Buschbohnen", "Bohnen kochen.", [[0]]),
                                  ("1 Dose Prinzessbohnen", "Bohnen abgießen.", [[0]]),
                                  ("1 Dose Kidneybohnen", "Grüne Bohnen putzen.", [[]]),
                                  ("5 Wacholderbeeren", "Beeren waschen.", [[]])):
            with self.subTest(line):
                self.assertEqual(ingredients.step_mapping([line], [step]), found)

    def test_the_longer_name_wins_over_a_part_of_it(self):
        self.check((("en", "300 g frozen tuna steaks", "Frozen tuna steaks: 300 g"),
                    ("de", "3 Nackensteaks", "3 Nackensteaks"),
                    ("en", "2 cups fresh or frozen cheese ravioli", "Ravioli: 2 cups")))


if __name__ == "__main__":
    unittest.main()
