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
                    ("de", "1 Orange oder Zitrone", "1 Orange")))

    def test_two_foods_joined_by_a_sign(self):
        for line, texts in (("Salz + Pfeffer", ["Salz", "Pfeffer"]),
                            ("100 g Butter&Mehl", ["Butter", "Mehl"]),
                            ("200 g Mehl + Mehl", ["Mehl: 200 g"]),
                            ("100 g Butter + 50 g Zucker", ["Butter", "Zucker"]),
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
                               (["1 Dose Tomaten", "3 Tomaten"], "Obst & Gemüse"),
                               (["1 Dose Thunfisch"], "Fleisch & Fisch"),
                               (["Ravioli aus der Dose"], "Nudeln, Reis & Konserven")):
            with self.subTest(lines):
                foods = [z for line in lines for z in ingredients.split(line)]
                self.assertEqual([e["section"] for e in ingredients.sort(ingredients.summarize(foods))], [section])

    def test_a_step_may_name_only_the_kind(self):
        i18n.apply("de")
        for line, step, found in (("300 g Erdbeeren", "Beeren waschen.", [[0]]),
                                  ("4 Nackensteaks", "Die Steaks grillen.", [[0]]),
                                  ("300 g Buschbohnen", "Bohnen kochen.", [[0]]),
                                  ("5 Wacholderbeeren", "Beeren waschen.", [[]])):
            with self.subTest(line):
                self.assertEqual(ingredients.step_mapping([line], [step]), found)

    def test_the_longer_name_wins_over_a_part_of_it(self):
        self.check((("en", "300 g frozen tuna steaks", "Frozen tuna steaks: 300 g"),
                    ("de", "3 Nackensteaks", "3 Nackensteaks"),
                    ("en", "2 cups fresh or frozen cheese ravioli", "Ravioli: 2 cups")))


if __name__ == "__main__":
    unittest.main()
