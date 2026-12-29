# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""An AI that answers nonsense no longer ends the import: the next one gets the same text, each at most once; a clearly
structured text needs no AI at all; if nothing helps, the pasted text goes into the form for own recipes."""
import contextlib
import io
import json
import time
import unittest
from unittest import mock

import ai
import api
import assist
import classify
import db
import filters
import ingredients_ai
import providers
import recipe_import
import recipe_search
import recipe_text
import recipe_translate
import shopping
import translation
from tests.test_card_startup import NODE, run

SOUP = """Hier ist ein Rezept für eine klassische deutsche Hühnersuppe (ca. 4–6 Portionen, Garzeit ca. 1,5–2 Stunden). [1, 2, 3]

Zutaten

* Brühe & Fleisch: 1 Suppenhuhn (alternativ ca. 1 kg Schenkel), ca. 2,5–3 l kaltes Wasser, 1–2 TL Salz [1, 2]
* Aromaten: 1 Zwiebel (halbiert, gern mit Schale), 1–2 Lorbeerblätter, optional 2 Nelken [3]
* Einlage: ca. 200 g Suppennudeln, frisch gehackte Petersilie [1; 4]

Zubereitung

1. Kalt ansetzen: Das Fleisch in einen Topf legen und mit dem Wasser bedecken. [1]
2. Simmern: Etwa 90 Minuten sanft ziehen lassen und den Schaum abnehmen. [2, 3]
3. Servieren: Die Nudeln darin garen und mit Petersilie bestreuen. [4]
"""
FLOWING = ("Für mein Dal nehme ich 200 g Linsen, 1 Zwiebel, 400 ml Kokosmilch und 2 EL Öl. Die Zwiebel wird im Öl angebraten, "
           "dann kommen die Linsen und die Kokosmilch dazu, und das kocht zwanzig Minuten, bis alles weich ist.")
GOOD = {"recipe_found": True, "title": "Dal", "servings": 4, "ingredients": ["200 g Linsen", "1 Zwiebel", "400 ml Kokosmilch", "2 EL Öl"],
        "steps": ["Die Zwiebel im Öl anbraten.", "Linsen und Kokosmilch dazugeben und kochen."]}
ENGLISH = dict(GOOD, steps=["Fry the onion in the oil and then add the lentils to it.", "Cook it with the milk until it is soft, and stir."])


class Ais(unittest.TestCase):
    """Two providers of one's own, then the AI from Home Assistant; what each answers is given per test."""

    def setUp(self):
        self.asked, self.steps = [], []

    def ask(self, *answers, images=False, ha=None):
        """Run with these answers (an exception is raised) -> context; self.asked: (which AI, prompt)."""
        kinds = ["ollama", "gemini", "claude"][:len(answers)]

        def question(x, prompt, images=None):
            self.asked.append((x["kind"], prompt))
            a = answers[kinds.index(x["kind"])]
            if isinstance(a, Exception):
                raise a
            return a

        def home_assistant(prompt):
            self.asked.append(("ha", prompt))
            return ha
        stack = contextlib.ExitStack()
        self.out = io.StringIO()
        for p in (mock.patch.object(providers, "items", return_value=[{"kind": k} for k in kinds]),
                  mock.patch.object(providers, "question", side_effect=question),
                  mock.patch.object(ai, "_ha_ai", return_value="ai_task.google" if ha is not None else ""),
                  mock.patch.object(ai, "ha_gemini_json", side_effect=home_assistant),
                  mock.patch.dict(ai._gemini, {"pause_until": 0}),
                  mock.patch.object(recipe_import, "report", side_effect=lambda n, t: self.steps.append(t)),
                  contextlib.redirect_stdout(self.out)):
            stack.enter_context(p)
        return stack


class NextAi(Ais):
    def test_every_kind_of_nonsense_goes_to_the_next_ai_with_the_same_text(self):
        for name, wrong in (("no json", json.JSONDecodeError("x", "y", 0)), ("a list of words", ["a", "b"]), ("text", "Dal"),
                            ("too few", dict(GOOD, ingredients=["200 g Linsen"])), ("no steps", dict(GOOD, steps=[])),
                            ("invented", dict(GOOD, ingredients=["3 Trüffel", "1 Hummer"])),
                            ("another language", ENGLISH), ("no recipe", {"recipe_found": False}),
                            ("letters", dict(GOOD, ingredients=list("Linsen"))), ("a form of its own", dict(GOOD, ingredients=[7, 8]))):
            with self.subTest(name):
                self.asked, self.steps = [], []
                with self.ask(wrong, GOOD):
                    r = recipe_import.off_pasted(FLOWING)
                self.assertEqual(r["ingredients"], GOOD["ingredients"])
                self.assertEqual([k for k, _p in self.asked], ["ollama", "gemini"])         # each once
                self.assertEqual(self.asked[0][1], self.asked[1][1])                        # the same prompt …
                self.assertIn(FLOWING, self.asked[1][1])                                    # … with the original text
                self.assertTrue(any("Google Gemini" in s for s in self.steps), self.steps)  # shown while it works
                self.assertIn("Google Gemini", r["hint"])                                   # and who read it in the end
                self.assertIn("4", self.out.getvalue())

    def test_the_ai_from_home_assistant_comes_after_ones_own(self):
        with self.ask({"recipe_found": False}, OSError("away"), ha=GOOD):
            r = recipe_import.off_pasted(FLOWING)
        self.assertEqual([k for k, _p in self.asked], ["ollama", "gemini", "ha"])
        self.assertIn("Google Gemini (Home Assistant)", r["hint"])

    def test_only_nonsense_from_all(self):
        with self.ask({"recipe_found": False}, [1], ha={"recipe_found": True}), self.assertRaises(RuntimeError) as e:
            recipe_import.off_pasted(FLOWING)
        self.assertNotIsInstance(e.exception, ai.Unusable)
        self.assertEqual(len(self.asked), 3)
        self.assertEqual(self.out.getvalue().count("\n"), 3)          # one line per AI in the log: which and why

    def test_only_one_ai(self):
        with self.ask(GOOD):
            self.assertEqual(recipe_import.off_pasted(FLOWING)["title"], "Dal")
        with self.ask(dict(GOOD, steps=[])), self.assertRaises(RuntimeError):
            recipe_import.off_pasted(FLOWING)
        self.assertEqual(len(self.asked), 2)

    def test_nobody_answers_is_another_message(self):
        with self.ask(OSError("away")), self.assertRaisesRegex(RuntimeError, "away"):
            recipe_import.off_pasted(FLOWING)

    def test_no_recipe_in_a_text_without_a_list_is_right(self):
        with self.ask({"recipe_found": False}, GOOD), self.assertRaises(RuntimeError):
            recipe_import.off_pasted("Heute war das Wetter schön und wir sind lange spazieren gegangen. " * 4)
        self.assertEqual(len(self.asked), 1)

    def test_the_steps_the_page_gave_need_not_come_again(self):
        with self.ask(dict(GOOD, steps=[])):
            r, _hint = recipe_import._off_source({"title": "Dal", "steps": ["Kochen."]}, FLOWING, None)
        self.assertEqual((len(r["ingredients"]), r["steps"]), (4, ["Kochen."]))

    def test_a_clear_page_text_is_read_when_no_ai_can(self):
        with self.ask({"recipe_found": False}):
            r, hint = recipe_import._off_source(None, SOUP, "Omas Suppe")
        self.assertEqual((r["title"], len(r["steps"])), ("Omas Suppe", 3))
        self.assertTrue(hint)

    def test_a_long_page_starts_shortly_before_the_ingredients(self):
        with self.ask(GOOD):
            recipe_import.off_text_with_ai("x" * 5000 + " Zutaten " + FLOWING + "y" * 9000)
        self.assertEqual(self.asked[0][1].count("x" * 1499 + " Zutaten"), 1)
        self.assertNotIn("x" * 1500, self.asked[0][1])

    def test_a_site_copy_with_amounts_on_their_own_lines(self):
        text = ("Zutaten\nfür 4 Portionen\n1\nZwiebel\n200 g\nMehl\n500 ml\nMilch\n2 EL\nÖl\nRezept speichern\nZur Einkaufsliste\nDrucken\n"
                "Nährwerte pro Portion\n300 kcal\n10 g Eiweiß\n12 g Fett\n30 g Zucker\n5 g Salz\n9 g Butter\n8 g Käse\nZubereitung\n"
                "Zwiebel im Öl braten, Mehl und Milch dazu.\nKochen und servieren.")
        good = dict(GOOD, ingredients=["1 Zwiebel", "200 g Mehl", "500 ml Milch", "2 EL Öl"])
        with self.ask(good):
            self.assertEqual(len(recipe_import.off_pasted(text)["ingredients"]), 4)

    def test_far_too_few_of_a_clear_list(self):
        text = "Zutaten\n" + "".join("- %d g %s\n" % (i + 100, n) for i, n in enumerate(("Mehl", "Zucker", "Butter", "Quark", "Reis", "Linsen"))) \
            + "Zubereitung\nAlles gut verrühren und\nim Ofen backen, bis es braun ist, dann abkühlen lassen."
        few = dict(GOOD, ingredients=["100 g Mehl", "101 g Zucker"])
        full = dict(GOOD, ingredients=["%d g %s" % (i + 100, n) for i, n in enumerate(("Mehl", "Zucker", "Butter", "Quark", "Reis", "Linsen"))])
        with self.ask(few, full):
            self.assertEqual(len(recipe_import.off_pasted(text)["ingredients"]), 6)
        self.assertEqual(len(self.asked), 2)

    def test_a_page_in_two_languages(self):
        text = ("I love to cook this soup for my family, and it is one of the best dishes that you can make with the things you have at home. "
                "Heat it and add some of your own ideas to the pot. " + FLOWING)
        with self.ask(GOOD):
            self.assertEqual(recipe_import.off_pasted(text)["title"], "Dal")
        self.assertEqual(len(self.asked), 1)
        self.assertEqual(recipe_text.language(text), "en")
        german = ["Die Linsen und die Zwiebel in den Topf geben, das Salz ist für den Schluss.", "Mit der Milch kochen und mit Salz abschmecken."]
        self.assertEqual(recipe_text.language(" ".join(german)), "de")
        with self.ask(dict(GOOD, steps=german)):
            self.assertEqual(len(recipe_import.off_pasted(text[:-len(FLOWING)] + text + " " + " ".join(german))["steps"]), 2)
        self.assertEqual(len(self.asked), 2)

    def test_photos(self):
        with self.ask({"recipe_found": False}, dict(GOOD, ingredients={"Linsen": "200 g", "Öl": "2 EL"})), \
                mock.patch("read.jpeg_b64", return_value="b64"):
            r, who = recipe_import.off_images_with_ai(["a.jpg"])
        self.assertEqual((r["ingredients"], who), (["200 g Linsen", "2 EL Öl"], "Google Gemini"))

    def test_a_photo_with_one_ingredient_under_a_heading_is_not_enough(self):
        with self.ask(dict(GOOD, ingredients={"Teig": ["200 g Mehl"]}), dict(GOOD, ingredients={"Teig": ["200 g Mehl", "2 Eier"]})), \
                mock.patch("read.jpeg_b64", return_value="b64"):
            r, who = recipe_import.off_images_with_ai(["a.jpg"])
        self.assertEqual((r["ingredients"], who), (["## Teig", "200 g Mehl", "2 Eier"], "Google Gemini"))
        self.assertIn("1 Zutaten, 2 Schritte", self.out.getvalue())

    def test_recipe_data_is_not_sent_to_an_ai(self):
        data = json.dumps({"@type": "Recipe", "name": "Dal", "recipeIngredient": GOOD["ingredients"], "description": "Schnell gemacht. " * 20})
        with self.ask(GOOD), self.assertRaisesRegex(RuntimeError, "fehlen die Schritte"):       # long, but without steps: said so
            recipe_import.off_pasted(data)
        data = json.dumps({"@type": "Recipe", "name": "Dal", "recipeIngredient": ["Linsen"], "recipeInstructions": ["Kochen."] * 40})
        with self.ask(GOOD), self.assertRaisesRegex(RuntimeError, "fehlt die Zutatenliste"):
            recipe_import.off_pasted(data)
        self.assertEqual(self.asked, [])

    def test_recipe_data_without_a_name(self):
        data = json.dumps({"@type": "Recipe", "recipeIngredient": GOOD["ingredients"], "recipeInstructions": ["Kochen, bis alles weich ist."],
                           "description": "Ein Dal, wie es bei uns jeden Freitag auf den Tisch kommt."})
        with self.ask(GOOD):
            r = recipe_import.off_pasted(data)
        self.assertEqual((r["title"], r["ingredients"], len(r["steps"])), ("Rezept ohne Namen", GOOD["ingredients"], 1))
        self.assertEqual(self.asked, [])                          # all is there, and there is no name to be found

    def test_an_overloaded_ai_that_then_answers_nonsense(self):
        def busy(prompt):
            if self.asked:
                self.asked.append(1)
                return []
            self.asked.append(1)
            ai._gemini["pause_until"] = time.time() + 30
            raise RuntimeError("503")
        with self.ask(ha={}), mock.patch.object(ai, "ha_gemini_json", side_effect=busy), mock.patch("time.sleep"), \
                self.assertRaises(ai.Unusable):
            ai.question_json("x", urgent=True, check=ai.about(["a"]))
        self.assertEqual(len(self.asked), 2)


class OtherPlaces(Ais):
    def test_names_of_the_ais(self):
        self.assertEqual(ai.label("o"), "o")
        with mock.patch.object(ai, "_ha_ai", return_value="ai_task.local"):
            self.assertNotIn("Google", ai.label("ha"))

    def test_checks(self):
        ai.has("fits")({"fits": []})
        ai.about(["Mehl"])({"mehl": "Backen"})
        for check, wrong in ((ai.has("fits"), {"fits": 1}), (ai.has("fits"), []), (ai.about(["Mehl"]), {"x": 1}), (ai.about(["Mehl"]), [])):
            self.assertRaises(ai.Unusable, check, wrong)

    def test_every_other_question_goes_on_to_the_next_ai_too(self):
        db.reconnect(":memory:")
        rid = db.save_recipe({"title": "Dal", "ingredients": ["200 g Linsen"], "steps": ["Kochen."]})
        item = {"id": rid, "kind": "main", "effort": "easy", "cost": "cheap"}
        for name, ask, right in (
                ("classify", lambda: classify.ai_classify([rid]), {"recipes": [item]}),
                ("filters", lambda: filters.ai_assign({"id": 0, "changed": 0, "name": "x", "description": ""}, [rid]), {"fits": [rid]}),
                ("ingredients", lambda: ingredients_ai._ask("de", "de", ["2 onions"]), {"1": "2 Zwiebeln"}),
                ("ideas", lambda: recipe_search.ideas({"wishes": ["Curry"]}), {"dishes": ["Linsencurry", "Kichererbsencurry"]}),
                ("shopping", lambda: shopping.sections_learn(["Quibbelkram"]), {"Quibbelkram": "Sonstiges"})):
            with self.subTest(name):
                self.asked = []
                with self.ask({"error": "?"}, right):
                    ask()
                self.assertEqual([k for k, _p in self.asked], ["ollama", "gemini"])

    def test_translation_of_a_recipe(self):
        r = {"title": "Dal", "ingredients": ["200 g Linsen"], "steps": ["Kochen."]}
        good = {"title": "Dal", "ingredients": ["200 g lentils"], "steps": ["Cook."]}
        with self.ask(dict(good, ingredients=["300 g lentils"]), good):
            self.assertEqual(recipe_translate.translate(r, "en")["steps"], ["Cook."])
        self.assertEqual(len(self.asked), 2)
        with self.ask({}), self.assertRaises(recipe_translate.Error):
            recipe_translate.translate(r, "en")
        self.assertEqual(len(self.asked), 4)                      # once more with the hint, as before

    def test_translation_of_the_interface(self):
        for answers, packages in ((({}, []), 1), (({}, {"error": "busy"}), 1), (({"error": "busy"}, {"Save": "%s"}), 2)):
            with self.subTest(answers), self.ask(*answers), mock.patch.object(translation, "_write"), \
                    mock.patch.object(translation, "_load", return_value={}), mock.patch.object(translation, "_read", return_value={}), \
                    mock.patch.dict(translation._state, {"pt": {"running": True, "error": None}}):
                translation._run("pt", ["Save"], None)
                self.assertEqual((translation._state["pt"]["error"], translation._state["pt"]["done_packages"]), (None, packages))

    def test_an_error_object_is_no_translation(self):
        # the next AI gets its turn, for the terms and for the texts
        with self.ask({"error": "busy"}, {"week": "semana", "Save": "Guardar"}), mock.patch.object(translation, "_write") as write, \
                mock.patch.object(translation, "_load", return_value={}), mock.patch.object(translation, "_read", return_value={}), \
                mock.patch.dict(translation._state, {"pt": {"running": True, "error": None}}):
            translation._run("pt", ["Save"], None)
        self.assertEqual([who for who, _prompt in self.asked], ["ollama", "gemini"] * 2)
        self.assertEqual([c.args[1] for c in write.call_args_list], [{"week": "semana"}, {"Save": "Guardar"}])

    def test_a_translation_with_a_defect_goes_to_the_next_ai(self):
        with self.ask({"%d days": "días"}, {"%d days": "%d días"}), mock.patch.object(translation, "_write") as write, \
                mock.patch.object(translation, "_load", return_value={}), \
                mock.patch.object(translation, "_read", return_value={"week": "semana"}), \
                mock.patch.dict(translation._state, {"pt": {"running": True, "error": None}}):
            translation._run("pt", ["%d days"], None)
        self.assertEqual([who for who, _prompt in self.asked], ["ollama", "gemini"])
        self.assertEqual([c.args[1] for c in write.call_args_list], [{"%d days": "%d días"}])

    def test_voice_sentences(self):
        with self.ask({"days": 1}, {"sentences": [], "days": 2}), self.assertRaises(ai.Unusable):
            assist._ai_generate("pt")
        self.assertEqual(len(self.asked), 2)
        with mock.patch.object(assist.S, "check_days", return_value=True), self.assertRaises(assist.Error):
            assist._sentences({"sentences": ["a"], "days": []})


class ClearText(unittest.TestCase):
    def test_the_soup_without_any_ai(self):
        with mock.patch.object(ai, "question_json") as q, contextlib.redirect_stdout(io.StringIO()):
            r = recipe_import.off_pasted(SOUP)
        q.assert_not_called()
        self.assertEqual(r["title"], "Klassische deutsche Hühnersuppe")
        self.assertEqual(r["servings"], 4)
        self.assertEqual(r["ingredients"], [
            "## Brühe & Fleisch", "1 Suppenhuhn (alternativ ca. 1 kg Schenkel)", "ca. 2,5–3 l kaltes Wasser", "1–2 TL Salz",
            "## Aromaten", "1 Zwiebel (halbiert, gern mit Schale)", "1–2 Lorbeerblätter", "optional 2 Nelken",
            "## Einlage", "ca. 200 g Suppennudeln", "frisch gehackte Petersilie"])
        self.assertEqual(len(r["steps"]), 3)
        self.assertNotIn("[", "".join(r["steps"]))

    def test_without_a_name(self):
        text = SOUP[SOUP.index("Zutaten"):]
        with mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI")), contextlib.redirect_stdout(io.StringIO()):
            named = recipe_import.off_pasted(text)
            short = recipe_import.off_pasted("Zutaten\n- 1 Ei\n- 2 EL Mehl\n- 3 g Salz\nZubereitung\n1. Rühren.\n2. Braten.")
        self.assertTrue(named["title"] and short["title"])
        self.assertEqual((len(named["steps"]), len(short["ingredients"])), (3, 3))

    def test_layouts(self):
        r = recipe_text.read("Rezept: Pfannkuchen\nfür 2 Personen\nIngredients (for 2 people)\nFor the dough\n- 200 g flour\n- 2 eggs\nTopping:\n- 1 apple\n"
                             "Instructions\nMix everything well.\n\nBake it in a hot pan.\nNotes\nKeeps two days.")
        self.assertEqual((r["title"], r["servings"], len(r["steps"])), ("Pfannkuchen", 2, 2))
        self.assertEqual(r["ingredients"], ["## For the dough", "200 g flour", "2 eggs", "## Topping", "1 apple"])
        steps = "Zutaten\n1 Ei\n2 EL Mehl\n3 g Salz\nZubereitung\n"
        self.assertEqual(recipe_text.read(steps + "1. Rühren\nund ruhen.\n\ngut so\n2. Braten.\n\nGuten Appetit!")["steps"],
                         ["Rühren und ruhen. gut so", "Braten."])
        self.assertEqual(len(recipe_text.read(steps + "- Rühren\n- Braten")["steps"]), 2)
        # behind the last number: a wish goes, a tip stays, an instruction is never lost
        for behind, kept in (("30 Minuten backen.", ["30 Minuten backen."]), ("Mit Salz bestreuen.\n\nGuten Appetit!", ["Mit Salz bestreuen."]),
                             ("Tipp: Schmeckt\nauch kalt.", ["Tipp: Schmeckt auch kalt."]), ("Guten Appetit! 😊", []),
                             ("Ich wünsche euch\nguten Appetit!", []), ("Quelle: example.org", ["Quelle: example.org"]), ("🍽️", []), ("---", [])):
            with self.subTest(behind):
                self.assertEqual(recipe_text.read(steps + "1. Rühren.\n2. Formen.\n\n" + behind)["steps"], ["Rühren.", "Formen.", *kept])
        # a list of ingredients among the steps: an AI has to say, else the peanuts were missing from the ingredients
        for more in ("Für die Soße:\n50 g Erdnüsse\n2 EL Sojasoße", "Soße:\n- 1 EL Senf\n- 2 EL Öl", "Dressing\n100 ml Sahne", "50 g Nüsse", "2 Eier",
                     "Soße: 50 g Erdnüsse, 2 EL Sojasoße",
                     "Für die Soße:\nErdnüsse 50 g\nSojasoße 2 EL", "Zutaten für die Soße:\nErdnüsse", "100 g Zauberpulver"):
            for gap in ("\n\n", "\n"):
                with self.subTest(more, gap=gap):
                    self.assertIsNone(recipe_text.read(steps + "1. Rühren.\n2. Formen." + gap + more))
        self.assertIsNone(recipe_text.read(steps + "- Rühren\n- Braten\n- 50 g Erdnüsse"))
        for unclear in ("Das Mehl in eine Schüssel geben und mit den\nEiern und dem Salz zu einem Teig\nverrühren, dann ruhen lassen.",
                        "1. Teig kneten.\n2. Ruhen lassen.\nZutaten\n500 g Quark\nZubereitung\n3. Rühren.",
                        "1. Kneten.\n2. Ruhen.\nHinweis\n3. Backen.", "1. Rühren.\n1. Braten.", "Erst:\n1. Rühren.\n2. Braten.",
                        "- Rühren und ruhen lassen.\nBraten und dann servieren.",
                        "kurz\nauch kurz", "1. Rühren.\n2. Braten.\n\n" + "Und dann noch viel mehr. " * 20, "1. Nur einer."):
            with self.subTest(unclear):
                self.assertIsNone(recipe_text.read(steps + unclear))
        clear = "\nZubereitung\n1. a\n2. b"
        parts = "Zutaten\nFür den Teig\n200 g Mehl\n2 Eier\nSalz\nFür den Belag\n100 g Quark" + clear
        self.assertEqual(recipe_text.read(parts)["ingredients"], ["## Für den Teig", "200 g Mehl", "2 Eier", "Salz", "## Für den Belag", "100 g Quark"])
        self.assertEqual(recipe_text.read("Zutaten\n- Für den Teig\n- 200 g Mehl\n- 2 Eier\n- 1 TL Salz\n- Pfeffer" + clear)["ingredients"][0],
                         "## Für den Teig")
        for unclear in ("Belag", "Für die Form Butter"):
            self.assertIsNone(recipe_text.read(parts.replace("Für den Belag", unclear)))
        for text in ("Zutaten\n200 g Linsen, gewaschen und\nabgetropft\n1 Zwiebel\n1 EL Mehl" + clear,
                     "Zutaten\n- 200 g Mehl\nSalz und Pfeffer\n- 2 Eier\n- 100 ml Milch" + clear,
                     "Zutaten\n200 g Mehl\n2 Eier\n1 Ei\nNährwerte pro Portion\n300 kcal" + clear,
                     "Zutaten\n200 g Mehl\n2 Eier\n1 Ei\nTipps\nMehl sieben" + clear,
                     "Zutaten\n200 g Mehl\n2 Eier\n1 Ei\nButter: 20 g für die Form, 100 g für den Teig" + clear,
                     "Zutaten\n1 Ei", "nichts", "Zutaten\n200 g\nMehl\n2\nEier\n1 TL\nSalz\nZubereitung\n1. a\n2. b",
                     "Zutaten\nMehl\nZucker\nSalz\nZubereitung\n1. a\n2. b"):
            with self.subTest(text):
                self.assertIsNone(recipe_text.read(text))

    def test_ingredients_among_the_steps(self):
        # as a step they would be missing from the ingredients, and from the allergy check: an AI has to say
        missing = ("50 g Erdnüsse", "2 EL Sojasoße.", "250 g Erdnüsse, gehackt.", "200 g krabben", "50 g weizen", "2 semmeln",
                   "50 g Butter, zerlassen", "50 g Butter zerlassen", "50 g Käse in würfeln", "1 EL Öl zum braten",
                   "Soße: 50 g Erdnüsse, 2 EL Sojasoße", "Erdnüsse 50 g", "Erdnüsse ca. 50 g.", "Erdnüsse (50 g), gehackt", "Erdnüsse 50 g gehackt",
                   "Eier 2", "je 50 g Erdnüsse", "+ 50 g Nüsse", "(50 g Nüsse)", "„50 g Nüsse“", "🥜 50 g Erdnüsse", "etwa 50 g Erdnüsse",
                   "1 1/2 EL Erdnussmus", "1 ½ EL Erdnussmus", "½ TL Senf", "2 - 3 Eier", "50 - 60 g Erdnüsse", "1 gehäufter EL Erdnussmus",
                   "1 (50 g) Packung Erdnüsse", "1 Glas Tahin", "2 x 50 g Erdnüsse", "2 eggs", "100 g peanuts, chopped.", "50 g de cacahuètes",
                   "1 eetlepel sojasaus", "Zutaten für die Soße:", "200 g Mehl sieben", "1 c. peanut butter", "10 dag Erdnüsse",
                   "1 Portion Erdnüsse", "2x50 g Erdnüsse", "2×50 g Erdnüsse", "2x 50 g Erdnüsse", "1½ EL Erdnussmus", "1⁄2 TL Senf", "2 bis 3 Eier",
                   "1 to 2 eggs", "Senf ½ TL", "Senf 1 1/2 TL", "Senf 1½ TL.", "Senf 2 – 3 TL", "Senf 1 bis 2 TL", "Erdnüsse 2x50 g",
                   "Erdnüsse (2 x 50 g)", "Eier 2-3")
        steps = ("Rühren.", "Milch kochen", "30 Minuten backen.", "Etwa 90 Minuten sanft ziehen lassen", "180 Grad vorheizen", "180 °C Umluft",
                 "180°C", "2-mal wenden", "1/2 Stunde ruhen lassen", "2 - 3 Std. kühlen", "Mit 50 g Nüssen bestreuen.",
                 "Tipp: Mit 50 g Nüssen bestreuen", "Add 200 g flour.", "Bake for 30 minutes.", "20 minutes in the oven", "300 kcal", "4 Portionen",
                 "5 von 5 Sternen", "Die Nudeln in 2 l Wasser garen.", "Guten Hunger", "400 F for 20 minutes", "30 bis 40 Minuten backen",
                 "1½ Stunden ruhen lassen", "Ofen auf 180–200 °C heizen")
        text = "Zutaten\n1 Ei\n2 EL Mehl\n3 g Salz\n50 g Nüsse\n1 l Milch\n1 kg Nudeln\nZubereitung\n"
        for lines, kept in ((missing, False), (steps, True)):
            for z in lines:
                for layout in ("1. Rühren.\n2. Braten.\n3. %s", "1. Rühren.\n2. Braten.\n\n%s", "- Rühren\n- Braten\n- %s"):
                    with self.subTest(z, layout=layout):
                        r = recipe_text.read(text + layout % z)
                        self.assertEqual(r and r["steps"][-1], z if kept else None)

    def test_a_food_only_in_the_steps(self):
        # however the amount is written: what is not among the ingredients would be missing from the allergy check
        text = ("Nudeln\nZutaten\n500 g Nudeln\n2 EL Öl\n1 Zwiebel\n1 TL Salz\n200 g Mehl\nZubereitung\n"
                "1. Die Nudeln in 2 l Wasser 10 Minuten kochen.\n2. Die Zwiebel braten.\n3. %s")
        for z in ("Erdnüsse 50 g, fein gehackt", "Erdnüsse 2 Handvoll", "Für den Dip 2 Handvoll Erdnüsse zerstoßen.", "Für die Soße 50 g Erdnüsse",
                  "Soße (50 g Erdnüsse, 2 EL Öl)", "Erdnüsse 10 dag", "Erdnüsse [50 g]", "max. 50 g Erdnüsse", "Dann 50 g gehackte Erdnüsse unterheben.",
                  "Mit 2 EL Sojasoße abschmecken.", "Mehl 200 g, Erdnüsse 50 g", "Erdnüsse ... 50 g", "Eier (2)", "Eier x2", "Add 50 g peanuts and stir.",
                  "Dann 1 Ei unterrühren.", "Dann 1 Pck. Erdnüsse unterheben.", "Erdnüsse zerstoßen und darüber streuen."):
            with self.subTest(z):
                self.assertIsNone(recipe_text.read(text % z))
        for z in ("Das Mehl 5 Minuten rühren.", "Bei 180 °C 20 Minuten backen.", "Die Nudeln mit 1 TL Salz würzen.", "In 4 Stücke schneiden.",
                  "Mit Reis servieren.", "Die Spaghetti in 4 l Salzwasser garen.", "Auf 2 Bleche verteilen.", "Dann 3 EL Mehl darüber stäuben.",
                  "Die Karotten fein hacken und salzen."):
            with self.subTest(z):
                self.assertEqual(recipe_text.read(text % z)["steps"][2], z)

    def test_names_of_dishes(self):
        for before, title in ((["Ein Rezept für einen klassischen Eintopf."], "Eintopf"), (["Das Rezept für die Familie, einfach."], ""),
                              (["Here is a recipe for a creamy tomato soup, ready soon."], "Creamy tomato soup"), (["Einfach nur Text."], ""),
                              (["Startseite", "Rezepte", "Dal mit Reis"], ""), (["Startseite", "Rezept: Dal"], "Dal"), (["Dal", "Serves 4"], "Dal")):
            self.assertEqual(recipe_text.title_of(before), title)

    def test_lines(self):
        self.assertEqual(recipe_text.servings_in(["Serves 6"]), 6)
        for whole in ("1 Dose Kidneybohnen, 240 g Abtropfgewicht", "1 Lachsfilet, 2 cm dick", "2 Eier, 1 davon getrennt", "1 Zwiebel, 1 cm Würfel",
                      "Butter: 20 g für die Form, 100 g für den Teig", "Lachs: 4 Filets à 150 g, Haut 2 mm eingeschnitten", "Mehl: Type 405, 200 g"):
            with self.subTest(whole):
                self.assertEqual(recipe_text.ingredient_lines(whole), [whole])
        for line, out in (("Zucker: 40 g", ["40 g Zucker"]), ("Für den Teig:", ["## Für den Teig"]), ("## Teig", ["## Teig"]), ("* ", []),
                          ("Zwiebel: 1 große", ["Zwiebel: 1 große"]), ("1 Zwiebel, fein gehackt", ["1 Zwiebel, fein gehackt"]),
                          ("200 g Mehl, 2,5 l Milch", ["200 g Mehl", "2,5 l Milch"]), ("1 Dose (offen, 2 Eier", ["1 Dose (offen, 2 Eier"]),
                          ("Einlage: 200 g Nudeln", ["## Einlage", "200 g Nudeln"])):
            with self.subTest(line):
                self.assertEqual(recipe_text.ingredient_lines(line), out)

    def test_hostile_text_is_quick(self):
        start = time.monotonic()
        for text in ("Zutaten" + "personen" * 5000, "Zutaten " + "personen " * 5000 + "x", " " * 60000 + "x",
                     "Zutaten\n" + "(" * 50000 + "\nZubereitung\n1. a", "Zutaten\n" + "a," * 25000 + "\nZubereitung\n1. a"):
            recipe_text.draft(text)
            recipe_text.has_list(text)
        self.assertLess(time.monotonic() - start, 3)


class AnswerForms(unittest.TestCase):
    def test_ingredients(self):
        for given, out in (
                ("200 g Mehl, 2 Eier, 1 Prise Salz", ["200 g Mehl", "2 Eier", "1 Prise Salz"]),
                ("200 g Mehl\n2 Eier", ["200 g Mehl", "2 Eier"]),
                ([{"name": "Mehl", "quantity": 200, "unit": "g"}, {"item": "Eier", "amount": "2", "note": "groß"}], ["200 g Mehl", "2 Eier, groß"]),
                ([{"name": "Zucker", "quantity": "200 g", "unit": "g"}, {"name": "Mehl", "value": 1000000.0, "measure": "g"}, {"name": "Salz", "quantity": 0}],
                 ["200 g Zucker", "1000000 g Mehl", "Salz"]),
                ([{"name": "Salz", "quantity": None, "unit": "nach Geschmack", "calories": 0}, {"name": "Salz", "unit": "Prise"},
                  {"Name": "Salz", "Quantity": 0},
                  {"name": "2-Minuten-Nudeln", "quantity": 2}, {"name": "Mehl", "quantity": "200 g (gesiebt)", "unit": "g"}],
                 ["Salz, nach Geschmack", "Prise Salz", "Salz", "2 2-Minuten-Nudeln", "200 g (gesiebt) Mehl"]),
                ({"Mehl": "200 g", "Salz": "", "Pfeffer": None}, ["200 g Mehl", "Salz", "Pfeffer"]),
                ([{"name": "Mehl", "unit": "200 g", "id": 3}, {"name": "200 g Quark", "quantity": 200, "unit": "g"}], ["200 g Mehl", "200 g Quark"]),
                ([{"name": "Milch", "quantity": {"value": 0.5, "unit": "l"}}], ["0.5 l Milch"]),
                ({"Teig": ["200 g Mehl"], "Belag": {"Käse": "100 g"}}, ["## Teig", "200 g Mehl", "## Belag", "100 g Käse"]),
                ([{"group": "Teig", "items": ["200 g Mehl"]}, {"items": ["1 Ei"]}], ["## Teig", "200 g Mehl", "1 Ei"]),
                ({"Teig": "200 g Mehl, 2 Eier", "Zwiebel": "1 große", "Salz": "nach Geschmack"},
                 ["## Teig", "200 g Mehl", "2 Eier", "1 große Zwiebel", "Salz, nach Geschmack"]),
                (["Teig: 200 g Mehl, 2 Eier\n1 Apfel"], ["## Teig", "200 g Mehl", "2 Eier", "1 Apfel"])):
            with self.subTest(given):
                self.assertEqual(recipe_text.lines_from(given), out)
        for wrong in ([{"name": "Zucker", "unit": "g"}], [{"name": "Zucker", "grams": 200}], [{"name": "Mehl", "quantity": float("nan")}],
                      {"Teig": "200 g Xyz, 2 Foo"}, 5, [5], [None], {"Mehl": "viel"}, [{"name": True}], [{"name": ["Mehl"]}]):
            with self.subTest(wrong):
                self.assertRaises(recipe_text.Form, recipe_text.lines_from, wrong)

    def test_small_amounts(self):
        for amount, line in ((0.0004, "0.0004 kg Safran"), (0.00001, "0.00001 kg Safran"), (0.5, "0.5 kg Safran"), (0.1 + 0.2, "0.3 kg Safran"),
                             (200.0, "200 kg Safran"), (1.0005, "1 kg Safran"), (0.0, "Safran"), (1e-06, "0.000001 kg Safran")):
            with self.subTest(amount):
                self.assertEqual(recipe_text.lines_from([{"name": "Safran", "quantity": amount, "unit": "kg"}]), [line])

        for amount in (-0.5, 1e-300, float("nan"), float("inf")):
            with self.subTest(amount), self.assertRaises(recipe_text.Form):
                recipe_text.lines_from([{"name": "Safran", "quantity": amount, "unit": "kg"}])

    def test_steps(self):
        for given, out in (("1. Rühren. 2. Braten.", ["Rühren.", "Braten."]), ("Rühren.\nBraten.", ["Rühren.", "Braten."]),
                           ({"1": "Rühren.", "2": "Braten."}, ["Rühren.", "Braten."]), ({"text": "Rühren."}, ["Rühren."]),
                           ([{"step": 1, "text": "Rühren."}, {"title": "Dann", "description": "Braten."}, ""], ["Rühren.", "Dann: Braten."]),
                           ([{"step": "Schritt 1", "description": "Rühren."}, {"step": 2, "instruction": "Braten."}], ["Rühren.", "Braten."]),
                           ([{"title": "Step 1", "text": "Rühren."}], ["Rühren."]), ("Backen auf der 2. Schiene.", ["Backen auf der 2. Schiene."]),
                           ({"10": "Backen.", "2": "Rühren."}, ["Rühren.", "Backen."]),
                           ([{"name": "Teig", "steps": ["Rühren."]}], ["Rühren."])):
            with self.subTest(given):
                self.assertEqual(recipe_text.steps_from(given), out)
        for wrong in (5, [5], [{"foo": "x"}], [{"step": 1}]):
            with self.subTest(wrong):
                self.assertRaises(recipe_text.Form, recipe_text.steps_from, wrong)

    def test_the_whole_answer(self):
        self.assertEqual(recipe_text.from_answer([{"recipe": GOOD}])["title"], "Dal")
        self.assertIsNone(recipe_text.from_answer({"recipe_found": False, "ingredients": []}))
        r = recipe_text.from_answer(dict(GOOD, title=["x"], servings={"a": 1}))
        self.assertEqual((r["title"], r["servings"]), ("", None))
        self.assertRaises(recipe_text.Form, recipe_text.from_answer, "Dal")
        self.assertRaises(recipe_text.Form, recipe_text.from_answer, dict(GOOD, steps=list("Kochen")))


class WriteItYourself(unittest.TestCase):
    def test_draft(self):
        self.assertEqual(recipe_text.draft(SOUP)["servings"], 4)
        half = recipe_text.draft("Dal\nZutaten\n- 200 g Linsen\nZubereitung\n1. Kochen.")
        self.assertEqual((half["title"], half["ingredients"], half["steps"]), ("Dal", ["200 g Linsen"], ["Kochen."]))
        self.assertEqual(recipe_text.draft("Linsen kochen.\n\nWürzen.")["steps"], ["Linsen kochen.", "Würzen."])

    def test_data_is_no_text(self):
        for text, data in (('{"@type": "Recipe"}', True), ('[{"@type": "Recipe"}]', True), ("[Familienrezept] Dal", False),
                           ("[Dal](https://x.y) kochen", False), ("[2026]", False), ('{"Omas" Dal} für 4', False),
                           ('[{}, {"@type": "Recipe"}]', True), ('[[ { } , {"a": 1}]]', True), ('[{}, "Dal"]', False),
                           ('[{Omas Dal}]', False), ('{"a \\"b\\"": 1}', True), ("[{\"a\": 1},", True), ("Dal", False)):
            with self.subTest(text[:30]):
                self.assertIs(recipe_text.is_data(text), data)

    def test_a_failed_import_gives_the_text_back(self):
        db.reconnect(":memory:")
        with mock.patch.object(api.import_queue, "put"), mock.patch.object(ai, "question_json", side_effect=ai.Unusable("x")), \
                contextlib.redirect_stdout(io.StringIO()):
            jid = api.import_trigger(None, "Anna", text="[Familienrezept] " + FLOWING)
            data = api.import_trigger(None, "Anna", text='{"@type": "Recipe"}')
            photo = db.run("INSERT INTO imports (who, status, ts, text) VALUES ('Anna', 'error', 1, ?)", api.MARKER + '["/x/1.jpg"]')
            api.import_run(jid)
            api.import_run(data)
        c = mock.Mock(safe_who="Anna")
        j = self.job(jid, c)
        self.assertEqual((j["status"], j["draft"]["steps"]), ("error", ["[Familienrezept] " + FLOWING]))
        self.assertNotIn("text", j)
        self.assertNotIn("draft", self.job(data, c))
        self.assertNotIn("draft", self.job(photo, c))                 # the list of the uploaded files is internal
        self.assertIsNone(self.job(jid, mock.Mock(safe_who="Berta")).get("draft"))          # someone else's text

    def job(self, jid, c):
        return api.route(c, "GET", "/import/%d" % jid, {}, {})

    @unittest.skipUnless(NODE, "node not installed")
    def test_the_form_starts_with_it(self):
        r = run(r"""
let got;
const own = card({ _window: () => ({}), _recipeEditor: (f, r) => { got = r; } });
own._f_self({ draft: { id: 7, title: "Dal", ingredients: ["200 g Linsen"], steps: ["Kochen."] } });
const first = got; own._f_self();
console.log(JSON.stringify([first, got]));
""")
        self.assertEqual(r, [{"title": "Dal", "ingredients": ["200 g Linsen"], "steps": ["Kochen."]}, {"title": "", "ingredients": [], "steps": []}])


if __name__ == "__main__":
    unittest.main()
