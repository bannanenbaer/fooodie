# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""ingredients: rare spellings and edge cases of reading ingredient lines, headings, units and summing up."""
import unittest
from unittest import mock

import i18n
import ingredients as Z


def items(*lines):
    t = []
    for z in lines:
        t += Z.split(z)
    return [e["text"] for e in Z.summarize(t)]


class Numbers(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(Z._number("½"), 0.5)
        self.assertEqual(Z._number("1 1/2"), 1.5)
        self.assertEqual([(t["amount"], t["name"]) for t in Z.split("1 1/16 kg Mehl")], [(1062.5, "mehl")])   # not 2
        self.assertEqual(Z.split("1 11/16 kg Mehl")[0]["amount"], 1687.5)
        self.assertEqual(Z.split("1 1 / 2 kg Mehl")[0]["amount"], 1500)
        self.assertEqual(Z._number("2½"), 2.5)
        self.assertIsNone(Z._number("1/0"))
        self.assertEqual(Z._number("1.000"), 1000)

    def test_a_size_after_the_count_is_no_fraction(self):
        for line, count in (("1 14/15 oz can black beans", 1), ("1 15/16 oz can pumpkin", 1), ("12 16/20 prawns", 12),
                            ("2 10/12 inch tortillas", 2), ("2 8/10 inch tortillas", 2)):
            with self.subTest(line):
                self.assertEqual(Z.split(line)[0]["amount"], count)

    def test_second_amount_and_odd_lines(self):
        self.assertEqual(Z._drop_second_amount("1 lb / 500g beef mince"), "1 lb beef mince")
        self.assertEqual(Z._drop_second_amount("1 lb. / 500 g. beef"), "1 lb. beef")
        self.assertEqual(Z._drop_second_amount("1 lb / beef"), "1 lb / beef")
        self.assertEqual(Z.split("- "), [])
        self.assertEqual(Z.split("1/0 Ei")[0]["amount"], None)


class Headings(unittest.TestCase):
    def test_groups_normal(self):
        self.assertEqual(Z.groups_normal(["", "## ", "Für den Teig:", "## Teig", "200 g Mehl", "## Zum Garnieren"]),
                         ["## Für den Teig", "## Teig", "200 g Mehl"])

    def test_groups_insert_refuses_unclear_cases(self):
        ingr = ["200 g Mehl", "1 Ei", "100 ml Milch"]
        self.assertEqual(Z.groups_insert(["## A", "1 Ei"], ["## A", "x"]), ["## A", "1 Ei"])      # already has headings
        self.assertEqual(Z.groups_insert(ingr, ["## A", "x"] * 200), ingr)                       # unrealistically long
        self.assertEqual(Z.groups_insert(ingr, ["## Teig", "200 g Mehl", "## Rest"]), ingr)       # heading without ingredient
        self.assertEqual(Z.groups_insert(ingr, ["## Teig", "Zucker", "## Rest", "Salz"]), ingr)  # not found in the list


class Languages(unittest.TestCase):
    def tearDown(self):
        i18n.apply(None)

    def test_other_languages(self):
        with mock.patch("i18n.language", side_effect=RuntimeError()):
            self.assertEqual(Z._language(), "de")
        i18n.apply("en")
        self.assertEqual(Z._word("Gibtsnicht"), "Gibtsnicht")
        self.assertEqual(Z.section_display("Gibtsnicht"), "Gibtsnicht")
        self.assertEqual(Z._t("Hallo", "Hello"), "Hello")
        i18n.apply("fr")
        self.assertTrue(items("1 Dose Tomaten"))


class Units(unittest.TestCase):
    def test_summing(self):
        self.assertEqual(Z.in_base({"name": "muskat", "amount": 1, "unit": "Msp"}), ("g", 0.3))
        self.assertEqual(Z.in_base({"name": "salz", "amount": 2, "unit": "Prise"}), ("g", 1.0))
        self.assertEqual(items("1 l Milch", "500 ml Milch"), ["Milch: 2 l"])            # bought by the litre
        self.assertTrue(any("Joghurt" in x for x in items("150 ml Joghurt", "500 g Joghurt")))
        self.assertTrue(any("Zwiebel" in x for x in items("200 g Zwiebeln", "1 Zwiebel")))
        self.assertTrue(items("2 l Wasser", "500 ml Wasser"))

    def test_variety_memory_is_limited(self):
        with mock.patch.dict(Z.VARIETY_BASE, {str(i): "x" for i in range(5001)}):
            Z.split("1 Dose Chili Bohnen")
            self.assertLess(len(Z.VARIETY_BASE), 10)

    def test_step_mapping_words(self):
        self.assertEqual(Z._stem("Zwiebelwürfel"), "zwiebe")
        m = Z.step_mapping(["## Teig", "2 Zwiebeln", "1 EL Olivenöl"], ["Zwiebelwürfel in Öl braten.", "Ab in den Ofen."])
        self.assertEqual(m[0], [1, 2])


if __name__ == "__main__":
    unittest.main()


TIKKA = ["1 St. Zwiebeln, gelb", "Prise Zucker", "600 g Hähnchenbrustfilets", "150 g Joghurt, natur", "3 EL Butter", "1 EL Öl",
         "Prise Salz", "300 g Basmatireis", "20 g Koriander, frisch", "1 St. Bio Limetten", "600 g Tomaten, gehackt",
         "300 ml Kokosnussmilch", "1 TL Garam Masala Gewürz"]
TIKKA_TITLE = "Chicken Tikka Masala mit Basmati-Reis und Koriander"
TIKKA_LAST = ("Hähnchen zur Soße geben und nach Belieben etwas vom Joghurt unterrühren. Chicken Tikka Masala mit Basmati-Reis "
              "auf Tellern anrichten und mit Koriander bestreut servieren. Info: Chicken Tikka Masala hat nur im weitesten "
              "Sinne etwas mit authentischer indischer Küche zu tun. Es handelt sich vielmehr um eine britische Erfindung.")


class DishNameAndTrivia(unittest.TestCase):
    """The Lidl Chicken Tikka Masala as imported: its last step ends in trivia, and its name holds “Masala”."""

    def test_the_dish_name_counts_for_no_ingredient(self):
        steps = ["Chicken Tikka Masala mit Basmati-Reis anrichten.", "0,5 TL Garam Masala zugeben.",
                 "Den Basmati-Reis kochen.", "Masala Chicken anbraten."]
        self.assertEqual(Z.step_mapping(TIKKA, steps, TIKKA_TITLE), [[7], [12], [7], [12]])   # not in the name's order: masala stays
        self.assertEqual(Z.step_mapping(TIKKA, steps[:1]), [[7, 12]])           # without the title as before
        self.assertEqual(Z.step_mapping(TIKKA, steps[:1], "Masala"), [[7, 12]])  # a one-word name takes nothing away

    def test_the_name_ends_at_a_linking_word_comma_or_bracket(self):
        self.assertEqual(Z._dish_name(TIKKA_TITLE), ["chicken", "tikka", "masala"])
        self.assertEqual(Z._dish_name("Pasta alla Norma, schnell (vegan)"), ["pasta", "alla", "norma"])
        self.assertEqual(Z._dish_name("Poulet tikka masala avec riz"), ["poulet", "tikka", "masala"])
        self.assertEqual(Z._dish_name(None), [])

    def test_a_run_that_is_an_ingredient_still_counts(self):
        self.assertEqual(Z.step_mapping(TIKKA, ["0,5 TL Garam Masala zugeben.", "Garam Masala Chicken servieren."],
                                        "Garam Masala Chicken"), [[12], []])

    def test_trivia_at_the_end_of_the_last_step_is_no_step(self):
        view = Z.view_steps(["Limette waschen.", TIKKA_LAST])
        self.assertEqual([t for t, _ in view], ["Limette waschen.", TIKKA_LAST[:TIKKA_LAST.index(" Info:")]])
        self.assertEqual([o for _, o in view], [0, 1])
        self.assertEqual(Z.view_info(["Limette waschen.", TIKKA_LAST]), [TIKKA_LAST[TIKKA_LAST.index("Info:"):]])
        self.assertEqual(Z.view_info(["Kochen. Wist je dat? Het komt uit Glasgow."]), ["Wist je dat? Het komt uit Glasgow."])
        self.assertEqual((Z.view_steps([]), Z.view_info([]), Z.view_info(None)), ([], [], []))
        self.assertEqual(Z.view_info(["Rühren. Info: 3 Hähnchen reichen für vier."]), ["Info: 3 Hähnchen reichen für vier."])

    def test_an_info_that_may_be_something_to_do_stays_a_step(self):
        for steps in (["Kochen.", "Info: nur Geschichte."],                       # a step of an info only
                      ["Kochen. Info: Den Teig 2 Stunden kühlen.", "Backen."],     # not the last step
                      ["Rühren. Info: Den Teig 2 Stunden kühlen."],                # a time in it
                      ["Rühren. Info: Bei 180 °C backen."],                        # a temperature in it
                      ["Rühren. Info: Dann 2h ruhen lassen."],                     # hours in short
                      ["Rühren. Info: 30 Sekunden ruhen lassen."], ["Rühren. Info: Rest 10 s."],   # seconds
                      ["Tipp: Den Reis vorher waschen."], ["Hinweis: Ofen vorheizen."],
                      ["Die Information: siehe Packung."], ["Siehe Kochinfo: 5 Minuten."]):
            with self.subTest(steps):
                self.assertEqual([t for t, _ in Z.view_steps(steps)], steps)
                self.assertEqual(Z.view_info(steps), [])

    def test_accents_one_line_per_run_and_the_name_capped(self):
        self.assertEqual(Z.step_mapping(["200 g Poulet"], ["Poulet rôti servieren."], "Poulet rôti"), [[0]])   # two words stay
        self.assertEqual(Z.step_mapping(["1 whole chicken"], ["Roast chicken until cooked through."], "Roast Chicken"), [[0]])
        self.assertEqual(Z.step_mapping(["2 Jalapeños"], ["Jalapeño Poppers mit Käse servieren.", "Jalapeño hacken."],
                                        "Jalapeño Poppers mit Käse"), [[0], [0]])
        self.assertEqual(Z.step_mapping(["1 Chili"], ["Chili con carne servieren."], "Chili con carne"), [[]])     # three words: the dish
        self.assertEqual(Z._dish_name("Jalapeño-Poppers"), ["jalapeño", "poppers"])
        self.assertEqual(Z.step_mapping(["## Dip", "100 ml Sweet Chili Sauce"], ["Sweet Chili Sauce zugeben."], "Sweet Chili Sauce"), [[1]])
        self.assertEqual(Z.step_mapping(["100 ml Sweet Chili Sauce", "1 Chili"], ["Sweet Chili Sauce zugeben.", "Chili hacken."],
                                        "Sweet Chili Sauce"), [[0], [0, 1]])       # the name maps to its line alone
        self.assertEqual(Z.step_mapping(["1 TL Garam Masala (für Chicken Tikka Masala)"], ["Chicken Tikka Masala servieren."],
                                        "Chicken Tikka Masala"), [[]])              # a note is no ingredient name
        self.assertEqual(Z.step_mapping(["200 g Joghurt (für Chicken Tikka Masala (optional))"], ["Chicken Tikka Masala servieren."],
                                        "Chicken Tikka Masala"), [[]])              # nor is a note with a note in it
        self.assertTrue(Z._holds("(" * 300 + "Chicken Tikka Masala", ["chick", "tikka", "masal"]))   # unclosed: no note
        self.assertFalse(Z._holds("1 TL Chicken-Tikka-Masala-Gewürz", ["chick", "tikka", "masal"]))    # a spice, not the dish
        self.assertTrue(Z._holds("200 g Chicken Tikka Masala, tiefgekühlt", ["chick", "tikka", "masal"]))
        self.assertTrue(Z._holds("1,5 EL Sweet Chili Sauce", ["sweet", "chili", "sauce"]))               # a decimal comma
        self.assertTrue(Z._holds("Sweet Chili Sauce", ["sweet", "chili", "sauce"]))
        self.assertFalse(Z._holds("1 TL Gewürz für Chicken Tikka Masala", ["chick", "tikka", "masal"]))  # for the dish
        self.assertFalse(Z._holds("1 TL Gewürz für das Chicken Tikka Masala", ["chick", "tikka", "masal"]))
        self.assertTrue(Z._holds("1 Dose Chicken Tikka Masala", ["chick", "tikka", "masal"]))
        self.assertTrue(Z._holds("St. Chicken Tikka Masala", ["chick", "tikka", "masal"]))                # a unit, no amount
        self.assertTrue(Z._holds("- 200 g Sweet Chili Sauce", ["sweet", "chili", "sauce"]))              # a bullet
        self.assertEqual(Z.step_mapping(["Clove Infused Oil"], ["Clove Infused Oil"], "Clove Infused Oil"), [[0]])  # a unit word
        self.assertTrue(Z._holds("100 ml Clove Infused Oil", ["clove", "infus", "oil"]))
        self.assertEqual(Z.step_mapping(["200 g Nuss Nougat Creme"], ["Nuss-Nougat-Creme zugeben."], "Nuss Nougat Creme"), [[0]])
        self.assertFalse(Z._holds("(" * 200 + "Chicken Tikka Masala" + ")" * 200, ["chick", "tikka", "masal"]))
        self.assertEqual(Z.step_mapping(["200 g dunkle belgische Schokolade"], ["Dunkle belgische Schokolade schmelzen."],
                                        "Dunkle Belgische Schokolade mit Beeren"), [[0]])   # the whole name is a listed one
        self.assertEqual(Z._dish_name(" ".join(["kuchen"] * 20)), ["kuchen"] * 8)
        self.assertEqual(Z.step_mapping(["2 sweet potatoes"], ["Peel and dice the sweet potato.", "Serve the sweet potato soup."],
                                        "Sweet Potato Soup"), [[0], []])       # compared by their beginnings; the whole name stays out
        self.assertEqual(Z.step_mapping(["2 Tomaten", "1 Mozzarella"], ["Tomaten, Mozzarella vermengen.",
                                        "Tomaten Mozzarella Salat anrichten."], "Tomaten Mozzarella Salat"), [[0, 1], []])
        self.assertEqual(Z.step_mapping(TIKKA, ["Chicken-Tikka-Masala servieren."], TIKKA_TITLE), [[]])   # hyphens join
        self.assertEqual(Z.step_mapping(["1 TL Garam Masala", "2 EL Chicken Curry Paste"], ["Chicken Curry, Garam Masala zugeben.",
                                        "Garam Masala Chicken Curry servieren."], "Garam Masala Chicken Curry"), [[0, 1], []])

    def test_a_crafted_recipe_maps_in_bounded_time(self):
        import time
        title, steps = " ".join(["aa"] * 66), [" ".join(["aa"] * 2000)] * 150
        start = time.thread_time()                     # its own work: a busy machine does not count
        m = Z.step_mapping(["200 g aa aa Mehl", "1 aa"], steps, title)
        self.assertLess(time.thread_time() - start, 5)
        self.assertEqual(m[0], [])                     # the whole step is the dish's name

    def test_an_info_naming_an_ingredient_lists_it_on_the_last_step(self):
        steps = ["Sauce pürieren. Info: Mit Sahne verdünnen."]
        self.assertEqual(Z.view_steps(steps), [("Sauce pürieren.", 0)])
        self.assertEqual(Z.mapped_view(steps), ["Sauce pürieren. Info: Mit Sahne verdünnen."])
        self.assertEqual(Z.step_mapping(["100 ml Sahne"], Z.mapped_view(steps)), [[0]])
        self.assertEqual(Z.mapped_view([]), [])

    def test_voice_and_print_keep_the_trivia(self):
        import assist
        import recipe_print
        r = {"title": TIKKA_TITLE, "ingredients": TIKKA, "steps": ["Limette waschen.", TIKKA_LAST], "servings": 4}
        info = TIKKA_LAST[TIKKA_LAST.index("Info:"):]
        shown = assist._as_shown(r)
        self.assertEqual(len(shown["steps"]), 2)                                 # no extra step …
        self.assertTrue(shown["steps"][-1].endswith(info))                       # … but read with the last one
        self.assertEqual(assist._as_shown({"steps": []})["steps"], [])
        sheet = recipe_print.sheet(r)
        self.assertEqual((sheet["info"], len(sheet["steps"])), ([info], 2))
        self.assertIn('<p class="info">Info: Chicken Tikka Masala', recipe_print.html(sheet))
        self.assertEqual(len(recipe_print.pages(sheet, 30)), 1)                  # drawn sheet: the info below the steps
        self.assertNotIn('class="info"', recipe_print.html(recipe_print.sheet(dict(r, steps=["Kochen."]))))


FRIKADELLEN = ["Brötchen einweichen.", "Hack, Ei und Zwiebel verkneten.", "Frikadellen formen und braten, 4 Minuten je Seite.",
               "TIPP: Wichtig ist, sie nicht zu oft zu wenden, sondern zunächst von einer Seite zu braten.",
               "Abtropfen lassen und servieren.",
               "Ich wünsche Dir mit meinem Frikadellen Rezept viel Freude und einen guten Appetit."]


class TipsAndWishes(unittest.TestCase):
    def test_a_tip_goes_to_its_step_a_closing_wish_below_the_steps(self):
        shown = Z.view_steps(FRIKADELLEN)
        self.assertEqual([o for _t, o in shown], [0, 1, 2, 4])                    # 4 steps to cook, not 6
        self.assertEqual(Z.view_tips(FRIKADELLEN), [[], [], ["Wichtig ist, sie nicht zu oft zu wenden, sondern zunächst "
                                                              "von einer Seite zu braten."], []])
        self.assertEqual(Z.view_info(FRIKADELLEN), [FRIKADELLEN[-1]])
        self.assertIn("nicht zu oft zu wenden", Z.mapped_view(FRIKADELLEN)[2])     # read (voice) and mapped with its step

    def test_a_pointer_to_the_recipe_page_is_no_step(self):
        hint = "*Hinweis: Schaue dir das Rezept-Video + Schritt-für-Schritt-Fotos oben im Blog-Beitrag an!"
        steps = [hint, "Zwiebeln 2 Minuten dünsten.", "Linsen 8 Minuten kochen."]
        self.assertEqual([t for t, _i in Z.view_steps(steps)], steps[1:])
        self.assertEqual(Z.view_info(steps), [hint])
        self.assertEqual(Z.view_info(["Watch the video above.", "Boil the pasta."]), ["Watch the video above."])
        for stays in (["Schau, dass das Wasser kocht, dann 10 Minuten garen.", "Servieren."],   # something to do
                      ["Siehe Foto: den Teig 3 mm dünn ausrollen.", "Backen."],                     # an amount
                      ["Soße wie oben zubereiten (siehe oben).", "Servieren."],                     # no pointer to the page
                      ["Verteile den Teig wie auf dem Foto oben.", "Backen."],                      # “Verteile” is no “ver”
                      ["Watch the video and knead the dough.", "Bake."],                            # no place on the page
                      ["Watch the video above and knead the dough until smooth.", "Bake."],         # something joined on
                      ["Watch the video above. Knead the dough until smooth.", "Bake."],            # a sentence to cook
                      ["Fold the dough as you see in the video above.", "Bake."],                   # cooking, not looking
                      ["Watch the sauce until it thickens, as shown in the video above.", "Serve."],  # looks at the sauce
                      ["Watch the video above, fold the dough until smooth.", "Bake."],            # a second clause
                      ["Watch the dough rise (video above).", "Bake."],                             # the dough is watched
                      ["Watch the video above while kneading the dough.", "Serve."],                # more than a pointer
                      ["Watch the 10min-video above.", "Serve."],                                   # a time in it
                      ["Watch the video + the photos + the photos + the photos + the photos + the photos + the photos above.", "Go."],
                      [hint]):                                                                       # the only step
            with self.subTest(stays=stays[0]):
                self.assertEqual(Z.view_info(stays), [])
        self.assertEqual(Z.view_steps([hint, "Kochen."], keep=(0,))[0], (hint, 0))         # with a picture: kept
        steps = ["Watch the video above.", "Tip: Serve warm.", "Cook."]                      # the tip has no step before it
        self.assertEqual([t for t, _i in Z.view_steps(steps)], ["Tip: Serve warm.", "Cook."])
        self.assertEqual(len(Z.view_steps([hint, "Watch the video above."])), 2)           # nothing else: both stay
        # a pointer after the closing wish: the wish is still found (the pass back from the end skips the pointer)
        steps = ["Linsen 8 Minuten kochen.", "Guten Appetit!", "Watch the video above."]
        self.assertEqual([t for t, _i in Z.view_steps(steps)], ["Linsen 8 Minuten kochen."])
        self.assertEqual(Z.view_info(steps), ["Guten Appetit!", "Watch the video above."])

    def test_what_stays_a_step(self):
        self.assertEqual(len(Z.view_steps(["Tipp: zuerst den Ofen vorheizen.", "Backen."])), 2)    # nothing before it
        self.assertEqual(Z.view_info(["Guten Appetit!"]), [])                                       # the only step
        self.assertEqual(Z.view_info(["Kochen.", "Guten Appetit und 10 Minuten ruhen lassen."]), [])  # still something to do
        long = "Servieren. " + "Dazu passt ein frischer Salat mit Kräutern. " * 8 + "Guten Appetit!"
        self.assertEqual(Z.view_info(["Kochen.", long]), [])                                        # a long step is cooking text
        self.assertEqual(Z.view_info(["Kochen.", "Guten Appetit!", "Tipp: warm essen."]), ["Guten Appetit!"])
        self.assertEqual(Z.view_info(["Kochen.", "Den Kuchen aus der Form lösen. Guten Appetit!"]), [])   # cooking text in it
        self.assertEqual(Z.view_info(["Kochen.", "Kartoffeln abgießen und guten Appetit!"]), [])
        self.assertEqual(len(Z.view_steps(FRIKADELLEN, keep={3, 5})), 6)       # picture or note: stays a step of its own
        self.assertEqual(len(Z.view_steps(["Teig kneten.", "Tipp: 10 Minuten ruhen lassen."])), 2)   # a time: a step (timer)
        self.assertEqual(len(Z.view_steps(["Prepare the batter.", "Tip: Bake at 350 F."])), 2)
        self.assertEqual(len(Z.view_steps(["Teig kneten.", "Tipp: ½ Stunde ruhen lassen."])), 2)
        for tip in ("Consejo: Dejar reposar 2 horas.", "Consiglio: lasciare riposare 2 ore.", "Tip: 2 uren laten rusten.",
                    "Consejo: 30 segundos más.", "Tip: Chill for 2 hrs before baking.", "Tip: rest 30 min.",
                    "Tip: Refrigerate the dough for 2 days.", "Tipp: 1 Woche ziehen lassen.",
                    "Tip: Laat het deeg 1 dag rijzen.", "Tipp: Eine halbe Stunde ruhen lassen.", "Tip: Chill overnight.",
                    "Consejo: Hornear a 180 grados.", "Consiglio: Cuocere a 180 gradi.", "Tip: Rest for 5 mins.",
                    "Tip: 30 secs more.", "Tip: 1 minuut laten staan.", "Tip: 30 seconden roeren.",
                    "Tip: Refrigerate for two hours before baking.", "Tipp: Zwei Stunden kühl stellen.",
                    "Tip: Leave the dough to rise for six hours.", "Tipp: Sechs Stunden gehen lassen.", "Tip: Stir for a minute.",
                    "Tip: Whisk for thirty seconds.", "Consiglio: Lascia riposare per un’ora.",
                    "Tip: Leave to rest for fifteen minutes.", "Tipp: Fünfzehn Minuten ruhen lassen."):
            self.assertEqual(len(Z.view_steps(["Kochen.", tip])), 2)
        self.assertEqual(len(Z.view_steps(["Cocinar la sopa.", "Consejo: servir caliente."])), 1)
        self.assertEqual(Z.view_info(["Teig vorbereiten.", "Lasst euch beim Kneten Zeit und gebt das Mehl nach und nach dazu."]), [])
        self.assertEqual(Z.view_info(["Kochen.", "Lasst es euch schmecken!"]), ["Lasst es euch schmecken!"])
        self.assertEqual(Z.view_info(["Cook the rice.", "Enjoy."]), ["Enjoy."])
        self.assertEqual(Z.view_info(["Cook the rice.", "Enjoy the rice with the sauce."]), [])
        self.assertEqual(Z.view_info(["Cook rice.", "Enjoy it with the sauce."]), [])
        self.assertEqual(Z.view_info(["Cook rice.", "Enjoy it!"]), ["Enjoy it!"])
        self.assertEqual(Z.view_info(["Cook.", "Happy cooking, and remove the bay leaf before serving!"]), [])
        self.assertEqual(Z.view_info(["Cook.", "Happy cooking!"]), ["Happy cooking!"])
        self.assertEqual(Z.view_info(["Cook.", "I hope you enjoy this, but remove the bay leaf before serving."]), [])
        self.assertEqual(Z.view_info(["Cook.", "I hope you enjoy this; remove the bay leaf!"]), [])
        self.assertEqual(Z.view_info(["Cook the pasta.", "I hope you enjoy this dish, and stir in 200 g cream."]), [])
        self.assertEqual(Z.view_info(["Cook pasta.", "I hope you enjoy this dish, and stir in two tablespoons of cream."]), [])
        self.assertEqual(Z.view_info(["Heat the soup.", "I hope you enjoy this soup, and stir in the cream."]), [])
        self.assertEqual(Z.view_info(["Heat the soup.", "I hope you enjoy it."]), ["I hope you enjoy it."])
        self.assertEqual(Z.view_info(["Kochen.", "Viel Spaß beim Nachkochen!"]), ["Viel Spaß beim Nachkochen!"])
        for wish in ("Ich wünsche euch eine tolle Party und guten Appetit!", "Ich wünsche euch richtig viel Spaß.",
                     "I hope you like it.", "I hope you enjoy this dish."):
            self.assertEqual(Z.view_info(["Kochen.", wish]), [wish])
        self.assertEqual(Z.view_tips(["Cook rice.", "Tip: Add two oranges for extra flavor."]), [["Add two oranges for extra flavor."]])
        self.assertEqual(Z.view_info(FRIKADELLEN), [FRIKADELLEN[-1]])                     # “… viel Freude und …” stays a wish
        self.assertEqual(Z.view_tips(["Fry onions.", "Tip: Add 2 minced garlic cloves for extra flavor."]),
                         [["Add 2 minced garlic cloves for extra flavor."]])          # “2 minced” is no time
        self.assertEqual(len(Z.view_steps(["Teig kneten.", "Tipp-Kick spielen.", "Tip-top servieren."])), 3)

    def test_voice_counts_the_steps_like_the_card(self):
        import assist
        import db
        db.reconnect(":memory:")
        rid = db.save_recipe({"title": "Frikadellen", "ingredients": ["500 g Hack"], "steps": FRIKADELLEN})
        self.assertEqual(len(assist._as_shown(db.recipe(rid))["steps"]), 4)
        db.run("INSERT INTO comments (recipe_id, who, text, step, ts) VALUES (?,?,?,?,?)", rid, "Anna", "lecker", 3, 0)
        self.assertEqual(len(assist._as_shown(db.recipe(rid))["steps"]), 4)        # a note changes nothing (session stays)
        db.run("UPDATE recipes SET step_images=? WHERE id=?", '[null, null, null, 1]', rid)
        self.assertEqual(len(assist._as_shown(db.recipe(rid))["steps"]), 5)        # a tip with a picture is a step there too
        self.assertEqual(db.step_keep({"steps": [], "step_images": [None, "x"]}), {1})
        self.assertEqual(Z.view_tips(["Kochen.", "Guten Appetit!", "Tipp: warm essen."]), [["warm essen."]])

    def test_print_keeps_a_pictured_tip_step_even_without_its_picture_bytes(self):
        import recipe_print
        r = {"title": "F", "ingredients": [], "steps": FRIKADELLEN, "step_images": [None, None, None, 1], "servings": 4}
        self.assertEqual(len(recipe_print.sheet(r, 4, None, [None] * 6)["steps"]), 5)       # the picture failed to load

    def test_print_shows_the_tip_under_its_step(self):
        import recipe_print
        sheet = recipe_print.sheet({"title": "Frikadellen", "ingredients": ["500 g Hack"], "steps": FRIKADELLEN, "servings": 4})
        self.assertEqual(len(sheet["steps"]), 4)
        self.assertIn("nicht zu oft zu wenden", recipe_print.html(sheet))
        self.assertEqual(len(recipe_print.pages(sheet, 30)), 1)


class MadeInAnEarlierStep(unittest.TestCase):
    def test_a_marinade_made_earlier_is_named_where_it_is_used_again(self):
        z = ["500 g Hähnchen", "150 g Joghurt", "2 EL Sojasauce", "1 TL Paprika"]
        s = ["Joghurt, Sojasauce und Paprika zur Joghurtmarinade verrühren und beiseitestellen.", "Hähnchen schneiden.",
             "Hähnchen in der Marinade wenden, mit Sojasauce würzen. Die Marinade 30 Minuten ziehen lassen.",
             "Die restlichen Marinaden aufkochen."]
        self.assertEqual(Z.step_components(z, s), [[], [], [{"name": "Joghurtmarinade", "step": 0}],
                                                   [{"name": "Joghurtmarinade", "step": 0}]])

    def test_bought_ones_and_verbs_are_not_made(self):
        z = ["1 Glas Pesto", "200 g Nudeln"]
        s = ["Nudeln kochen, Pesto unterrühren.", "Mit Pesto servieren, dip and rub."]
        self.assertEqual(Z.step_components(z, s), [[], []])
        self.assertEqual(Z.step_components(None, None), [])
        self.assertEqual(Z.step_components(["200 ml Soße"], ["Die Soßen erwärmen.", "Die Soßen servieren."]), [[], []])
        self.assertEqual(Z.step_components(["200 ml Tomatensauce"], ["Tomatensauce erhitzen.", "Die Sauce dazu.", "Mit der Sauce."]),
                         [[], [], []])
        self.assertEqual(Z.step_components([], ["Joghurtmarinade anrühren.", "Joghurtmarinaden verteilen."]),
                         [[], [{"name": "Joghurtmarinade", "step": 0}]])
        self.assertEqual(Z.step_components(["200 g Joghurt (für die Marinade)", "1 EL Öl für die Sauce"],
                                           ["Marinade anrühren.", "In der Marinade wenden."]), [[], [{"name": "Marinade", "step": 0}]])
        self.assertEqual(Z.step_components([], ["Make the dough.", "Roll the dough, then the doughs."]),
                         [[], [{"name": "Dough", "step": 0}]])

    def test_two_sauces_stay_apart_and_a_plain_word_needs_one_kind(self):
        s = ["Tomatensauce kochen.", "Käsesauce anrühren.", "Käsesauce über die Nudeln, dann die Sauce.", "Tomatensauce dazu."]
        self.assertEqual(Z.step_components([], s), [[], [], [{"name": "Käsesauce", "step": 1}],
                                                    [{"name": "Tomatensauce", "step": 0}]])
        s = ["Käsesauce anrühren.", "Die Sauce und die Käsesauce verteilen."]                # one kind: the plain word is it
        self.assertEqual(Z.step_components([], s), [[], [{"name": "Käsesauce", "step": 0}]])
        s = ["Die Sauce anrühren.", "Käsesauce dazu.", "Mit Sauce servieren."]          # two sauces by then: which one?
        self.assertEqual(Z.step_components([], s), [[], [], []])
        self.assertEqual(Z.step_components([], ["Sauce anrühren.", "Sauce dazu."]), [[], [{"name": "Sauce", "step": 0}]])
        s = ["Make tomato sauce.", "Make cheese sauce.", "Add cheese sauce, then the sauce."]      # “the sauce”: of two
        self.assertEqual(Z.step_components(["400 g tomatoes", "100 g cheese"], s), [[], [], [{"name": "Cheese sauce", "step": 1}]])
        s = ["Tomaten-Sauce kochen.", "Käse-Sauce anrühren.", "Käse-Sauce dazu."]
        self.assertEqual(Z.step_components([], s), [[], [], [{"name": "Käse-Sauce", "step": 1}]])

    def test_a_heading_of_the_list_is_no_purchase(self):
        self.assertEqual(Z.step_components(["## Für die Marinade", "2 EL Öl"], ["Marinade anrühren.", "In der Marinade wenden."]),
                         [[], [{"name": "Marinade", "step": 0}]])


    def test_linking_words_bought_sauces_noodles_and_mixtures(self):
        s = ["Die Marinade anrühren.", "Fleisch und Marinade mischen.", "Hähnchen, Marinade dazu."]
        self.assertEqual(Z.step_components(["Salz und Pfeffer"], s), [[], [{"name": "Marinade", "step": 0}], [{"name": "Marinade", "step": 0}]])
        s = ["Make the cheese sauce.", "Pour the cheese sauce over, add soy sauce."]
        self.assertEqual(Z.step_components(["1 cup soy sauce", "100 g cheese"], s), [[], [{"name": "Cheese sauce", "step": 0}]])
        self.assertEqual(Z.step_components(["2 EL Sojasauce"], ["Für die Sauce aufkochen.", "Mit der Sauce servieren."]),
                         [[], [{"name": "Sauce", "step": 0}]])
        self.assertEqual(Z.step_components([], ["Faire la pâte brisée.", "Cuire les pâtes."]), [[], []])
        self.assertEqual(Z.step_components(["Mehl zum Bestäuben des Teigs"], ["Zu einem Teig verkneten.", "Den Teig ruhen lassen."]),
                         [[], [{"name": "Teig", "step": 0}]])
        s = ["Den Dampf aufsteigen lassen.", "Wenn der Teig zu steigen beginnt.", "Den Teig formen.", "Den Ausguss reinigen, Ausguss."]
        self.assertEqual(Z.step_components([], s), [[], [], [{"name": "Teig", "step": 1}], []])
        self.assertEqual(Z.step_components([], ["Keksteig kneten.", "Keksteig ausrollen."]), [[], [{"name": "Keksteig", "step": 0}]])
        self.assertEqual(Z.step_components(["2 EL Sojasauce"], ["Soja-Sauce erhitzen.", "Soja-Sauce dazu."]), [[], []])
        self.assertEqual(Z.step_components(["1 Dose Sauce"], ["Die Sauce erhitzen.", "Die Sauce zugeben."]), [[], []])
        self.assertEqual(Z.step_components(["1 Glas fertige Sauce"], ["Die Sauce erhitzen.", "Die Sauce zugeben."]), [[], []])
        s = ["For the marinade, mix oil and vinegar.", "Coat the chicken in the marinade."]   # “For the …,” starts making it
        self.assertEqual(Z.step_components([], s), [[], [{"name": "Marinade", "step": 0}]])
        s = ["Make the sauce.", "Serve with the sauce."]
        self.assertEqual(Z.step_components(["2 tbsp olive oil, divided between the sauce and the pan"], s),
                         [[], [{"name": "Sauce", "step": 0}]])
        s = ["Make white sauce.", "Make brown sauce.", "Add brown sauce."]
        self.assertEqual(Z.step_components(["100 ml white wine", "50 g brown sugar"], s), [[], [], [{"name": "Brown sauce", "step": 1}]])
        self.assertEqual(Z.step_components(["milk", "flour", "butter"], s), [[], [], [{"name": "Brown sauce", "step": 1}]])
        s = ["Eine weiße Sauce zubereiten.", "Eine braune Sauce zubereiten.", "Mit der weißen Sauce servieren."]
        self.assertEqual(Z.step_components([], s), [[], [], [{"name": "Weiße Sauce", "step": 0}]])
        s = ["Make the mixture.", "Make a new mixture.", "Fold the mixture in."]
        self.assertEqual(Z.step_components([], s), [[], [{"name": "Mixture", "step": 0}], [{"name": "Mixture", "step": 1}]])


class ThousandsDot(unittest.TestCase):
    def test_a_dot_groups_thousands_only_before_a_small_unit(self):
        amounts = [(e["amount"], e["unit"]) for x in ["1.250 kg Rindfleisch", "1.000 g Mehl", "0.125 l Milch"] for e in Z.split(x)]
        self.assertEqual(amounts, [(1250.0, "g"), (1000.0, "g"), (125.0, "ml")])
        self.assertEqual(Z.split("1.000 gramos harina")[0]["amount"], 1000.0)
        self.assertEqual(Z._number("1.250", not Z.LARGE_UNIT.match(" tablespoons olive oil")), 1.25)
        self.assertTrue(all(Z.LARGE_UNIT.match(" " + u) for u in ["tbs", "tsps", "cucchiaio", "cucchiaino", "tazza"]))
        self.assertEqual([(e["amount"], e["unit"]) for x in ["1 to 2 kg rice", "2 oder 3 Eier", "2 OR 3 eggs"] for e in Z.split(x)],
                         [(2000.0, "g"), (3.0, None), (3.0, None)])
        self.assertEqual(Z.step_components(["100 ml white-sauce"], ["Warm the white sauce.", "Add the white sauce."]), [[], []])
        self.assertEqual((Z._number("1.000.000", False), Z._number("1.250", False), Z._number("1.250")), (1000000.0, 1.25, 1250.0))
