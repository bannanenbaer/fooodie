# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Brand names in ingredient lines and steps: the plain product in the recipe, on the shopping list and in the cart."""
import json
import unittest
from unittest import mock

import brands
import db as db
import i18n
import ingredients


class Plain(unittest.TestCase):
    def test_store_brands_go_product_brands_become_the_product(self):
        self.assertEqual(brands.plain("250 g REWE Beste Wahl Butter"), "250 g Butter")
        self.assertEqual(brands.plain("1 Pck. Backin"), "1 Pck. Backpulver")
        self.assertEqual(brands.plain("1 Pck. Dr. Oetker Vanillezucker"), "1 Pck. Vanillezucker")
        self.assertEqual(brands.plain("200 g Philadelphia®"), "200 g Frischkäse")
        self.assertEqual(brands.plain("ja! Sahne, 200 ml"), "Sahne, 200 ml")
        self.assertEqual(brands.plain("1 TL Maggi Würze"), "1 TL Flüssigwürze")
        self.assertEqual(brands.plain("2 EL Mondamin", "en"), "2 EL cornflour")
        self.assertEqual(brands.plain("1 Backin", "xx"), "1 baking powder")      # a language without own words: English
        self.assertEqual(brands.plain("2 EL Nesquik"), "2 EL Trinkkakao-Pulver")      # sweetened drink powder, not cocoa
        for line in ("Rama zum Braten", "250 ml Rama Cremefine zum Kochen", "250 ml Rama cremefine"):
            self.assertEqual(brands.plain(line), line)                                     # Rama: margarine or cooking cream
        self.assertEqual(brands.plain("200 g Philadelphia natur"), "200 g Frischkäse natur")
        self.assertEqual(brands.plain("200 g Philadelphia natur", None), "200 g Philadelphia natur")   # language unknown
        self.assertEqual(brands.plain("2 EL Mondamin Soßenbinder"), "2 EL Mondamin Soßenbinder")      # a product line: stays
        for line, plain in (("Aldi Nord Tomaten", "Tomaten"), ("Kirkland Signature Olivenöl", "Olivenöl"),
                            ("Tesco Value Tomaten", "Tomaten"), ("1 Dose Knorr Fix", "1 Dose Knorr Fix"),
                            ("Backin-Pulver", "Backin-Pulver"), ("Nutella-Brötchen", "Nutella-Brötchen"),
                            ("Coop-Laden", "Coop-Laden"), ("Globusstraße", "Globusstraße"),
                            ("Nutella®-Brötchen", "Nutella®-Brötchen"), ("250 g Barilla nach Belieben", "250 g Barilla nach Belieben"),
                            ("250 g Barilla Spaghetti", "250 g Spaghetti"), ("250 g Barilla al dente", "250 g Barilla al dente"),
                            ("250 g REWE Beste Wahl nach Belieben", "250 g REWE Beste Wahl nach Belieben"), ("Aldi Nord", "Aldi Nord"),
                            ("200 g Philadelphia Frischkäse-Kuchen", "200 g Philadelphia Frischkäse-Kuchen"),
                            ("Barilla nach Belieben Butter", "Barilla nach Belieben Butter")):
            self.assertEqual(brands.plain(line), plain)
        self.assertEqual(brands.plain("200 g Philadelphia Frischkäse"), "200 g Frischkäse")
        self.assertEqual(brands.plain("200 g Philadelphia® Frischkäse"), "200 g Frischkäse")
        self.assertEqual(brands.plain("1 TL Maggi® Würze"), "1 TL Flüssigwürze")
        self.assertEqual(brands.plain("200 g Philadelphia cream cheese", "en"), "200 g cream cheese")
        self.assertEqual(brands.plain("200 g Philadelphia Cream Cheese", "en"), "200 g Cream Cheese")
        self.assertEqual(brands.plain("1 can Tesco black beans", "en"), "1 can black beans")
        self.assertEqual(brands.plain("2 EL Mondamin soßenbinder"), "2 EL Mondamin soßenbinder")
        self.assertEqual(brands.plain("Backin, 1 Pck."), "Backpulver, 1 Pck.")
        self.assertEqual(brands.plain("1 c. à café de Backin levure chimique", "fr"), "1 c. à café de levure chimique")
        self.assertEqual(brands.plain("Barilla in Salzwasser kochen.", prose=True), "Barilla in Salzwasser kochen.")    # a step
        self.assertEqual(brands.plain("Mit Backin mischen.", prose=True), "Mit Backpulver mischen.")
        keep = brands.kept(["2 EL Mondamin soßenbinder", "1 TL Salz"])
        self.assertEqual(brands.plain("Mondamin soßenbinder einrühren.", prose=True, keep=keep), "Mondamin soßenbinder einrühren.")
        self.assertEqual(brands.plain("Backin vorsichtig unterheben.", prose=True, keep=keep), "Backpulver vorsichtig unterheben.")
        self.assertEqual(brands.plain("Mondamin einrühren.", prose=True, keep=keep), "Mondamin einrühren.")
        self.assertEqual(brands.plain("Mondamin, dann einrühren.", prose=True, keep=keep), "Mondamin, dann einrühren.")
        self.assertEqual(brands.plain("250 g Kerrygold Butter mit Meersalz"), "250 g Butter mit Meersalz")
        self.assertEqual(brands.canonical("100 g hazelnut spread"), "100 g Nuss-Nougat-Creme")
        self.assertEqual(brands.kept(["Nutella"]), frozenset())
        self.assertEqual(brands.plain("Mit Backin mischen.\n\nBacken.", prose=True), "Mit Backpulver mischen.\n\nBacken.")

    def test_lines_without_a_brand_stay_exactly_as_they_are(self):
        for line in ("1 Pck. Dr. Oetker", "Brewer's yeast", "Jumbo-Garnelen", "  2 Eier ", "", None,
                     "Die Butter von REWE schmelzen.", "Butter from Tesco melted"):
            self.assertEqual(brands.plain(line), str(line or ""))

    def test_language_of_a_recipe(self):
        self.assertEqual(brands.language_of(["2 cups flour", "1 tbsp sugar", "1 tsp salt"]), "en")
        self.assertEqual(brands.language_of(["200 g di farina", "1 cucchiaio di zucchero"]), "it")
        self.assertEqual(brands.language_of(["Butter"], "fr"), "fr")                        # unsure: the default
        self.assertIsNone(brands.language_of([]))
        self.assertIsNone(brands.language_of(["1 EL Mehl", "2 cups sugar"]))              # a tie: unsure
        self.assertEqual(brands.plain("1 Backin", None), "1 Backin")                     # language unknown: product brand stays
        self.assertEqual(brands.plain("REWE Butter", None), "Butter")                    # shop names go all the same


class Everywhere(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def tearDown(self):
        i18n.apply(None)

    def test_shopping_list_and_cart_get_the_plain_name(self):
        i18n.apply("de")
        butter = ingredients.split("250 g REWE Beste Wahl Butter")[0]
        self.assertEqual((butter["name"], butter["amount"], butter["unit"]), ("butter", 250, "g"))
        self.assertIn("Backpulver", ingredients.split("Backin")[0]["display"])     # unknown and without amount: still plain

    def test_saved_recipes_are_shown_without_brands_in_their_own_language(self):
        rid = db.save_recipe({"title": "Kuchen", "ingredients": ["1 Pck. Backin", "250 g Mehl", "2 EL Zucker", "1 Prise Salz"],
                              "steps": ["Mehl mit Backin mischen."]})
        r = db.recipe(rid)
        self.assertEqual((r["ingredients"][0], r["steps"][0]), ("1 Pck. Backpulver", "Mehl mit Backpulver mischen."))
        raw = db.one("SELECT ingredients FROM recipes WHERE id=?", rid)["ingredients"]
        self.assertIn("Backin", json.loads(raw)[0])                                 # stored as it was, shown plain

    def test_new_imports_are_stored_without_brands(self):
        import server
        api = server.api
        found = {"title": "Pancakes", "ingredients": ["2 cups flour", "1 tbsp Backin", "1 tsp salt"],
                 "steps": ["Mix the flour with the Backin."], "image": None, "source": "https://www.example.org/p"}
        jid = db.run("INSERT INTO imports (url, who, status, ts, auto) VALUES (?,?,?,?,?)", found["source"], "Anna", "open", 0, 0)
        with mock.patch("recipe_import.import_recipe", return_value=dict(found)), mock.patch("classify.trigger"), \
                mock.patch("filters.trigger"):
            api._import_job(jid, db.one("SELECT * FROM imports WHERE id=?", jid))
        rid = db.one("SELECT recipe_id FROM imports WHERE id=?", jid)["recipe_id"]
        row = db.one("SELECT ingredients, steps FROM recipes WHERE id=?", rid)
        self.assertEqual(json.loads(row["ingredients"])[1], "1 tbsp baking powder")        # English recipe: English word
        self.assertEqual(json.loads(row["steps"]), ["Mix the flour with the baking powder."])


if __name__ == "__main__":
    unittest.main()
