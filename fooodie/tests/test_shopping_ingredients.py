# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Shopping list: bugs from Alex's screenshots of 26.11.2026."""
import os
import unittest
from unittest import mock

import i18n
import ingredients


def items(*lines):
    t = []
    for z in lines:
        t += ingredients.split(z)
    return {e["text"]: ingredients.section(e["name"]) for e in ingredients.summarize(t)}


class List(unittest.TestCase):
    def test_paprika_spice_is_no_pod_and_not_liquid(self):
        found = items("1 TL Rosenpaprika", "1 rote Paprika", "2 TL Paprika, edelsüß", "1 TL Paprikapulver (edelsüß)")
        self.assertEqual(found, {"Paprikapulver": ingredients.SPICE, "1 Paprika": ingredients.OG})

    def test_spice_mix_keeps_names(self):
        self.assertIn("Chili-con-Carne-Gewürz", items("2 TL Chili con Carne Gewürz (glutenfrei)"))

    def test_salt_and_pepper_both_without_amount(self):
        self.assertEqual(set(items("Salz & Pfeffer", "1 Prise Salz", "1 TL Salz", "etwas Muskatnuss")), {"Salz", "Pfeffer", "Muskatnuss"})

    def test_spices_plural_and_right(self):
        found = items("2 Lorbeerblätter", "5 Wacholderbeeren", "2 Gewürznelken", "4 Pfefferkörner")
        self.assertEqual(set(found), {"Lorbeerblätter", "Wacholderbeeren", "Gewürznelken", "Pfefferkörner"})
        self.assertEqual(set(found.values()), {ingredients.SPICE})

    def test_oil_together_and_spoon_not_ml_at_fixed(self):
        found = items("10 EL Öl", "Pflanzenöl", "2 EL Cranberrys", "4 Scheiben Kassler")
        self.assertIn("Öl: 150 ml", found)
        self.assertIn("Cranberrys: 2 EL", found)
        self.assertIn("Kassler: 4 Scheiben", found)

    def test_can_and_sections(self):
        found = items("285 g Mais (285 g)", "600 g Hähnchenbrüste", "500 g Sauerkraut", "1 Packung Yufkateig", "4 Walnusskerne",
                  "200 g Cornflakes", "150 g Ziegenfrischkäse", "200 g Frischkäse")
        self.assertEqual(found["1 Dose Mais (je 285 g)"], ingredients.DRY)
        self.assertEqual(found["Hähnchenbrust: 600 g"], ingredients.MEAT)
        self.assertEqual(found["1 Packung Yufkateig"], ingredients.CHILLED)
        self.assertEqual(found["4 Walnusskerne"], ingredients.SPICE)
        self.assertEqual(found["Ziegenfrischkäse: 150 g"], ingredients.CHILLED)
        self.assertIn("1 Packung Frischkäse (je 200 g)", found)
        self.assertNotIn(None, found.values())

    def test_same_goods_together(self):
        found = items("600 g Hähnchenbrustfilet", "600 g Hähnchenbrüste", "200 g Sahne", "1 Becher Sahne")
        self.assertIn("Hähnchenbrust: 1,2 kg", found)
        self.assertIn("2 Becher Sahne (je 200 ml)", found)

    def test_hamburger(self):
        found = items("4 Gewürzgurken", "4 Blätter Kopfsalat", "2 Tomaten", "3 Stiele Basilikum", "1 Kugel Mozzarella", "1 Salatgurke")
        self.assertEqual(found["4 Gewürzgurken"], ingredients.DRY)
        self.assertIn("1 Kopfsalat", found)
        self.assertIn("1 Salatgurke", found)
        self.assertIn("1 Bund Basilikum", found)
        self.assertIn("1 Packung Mozzarella (je 125 g)", found)
        self.assertNotIn("4 Gurken", found)

    def test_variety_is_own_article(self):
        found = items("420 g REWE Beste Wahl Chili Bohnen", "1 Dose Kidneybohnen", "50 g Kräuterbutter", "100 g Butter",
                  "1 Knoblauchbaguette", "2 Knoblauchzehen", "1 Gemüsebrühwürfel")
        self.assertEqual(found["Chili-Bohnen: 450 g"], ingredients.DRY)
        self.assertIn("1 Dose Kidneybohnen (je 400 g)", found)
        self.assertEqual(found["Kräuterbutter: 50 g"], ingredients.CHILLED)
        self.assertEqual(found["1 Knoblauchbaguette"], ingredients.BREAD)
        self.assertEqual(found["Knoblauch: 2 Zehen"], ingredients.OG)
        self.assertEqual(found["1 Gemüsebrühwürfel"], ingredients.SPICE)

    def test_rule_for_unknown(self):
        for name, a in [("rinderbeinscheibe", ingredients.MEAT), ("pute in streifen", ingredients.MEAT), ("ricotta light", ingredients.CHILLED),
                        ("schwarzkümmel-samen", ingredients.SPICE), ("tk-himbeeren", ingredients.TK)]:
            with self.subTest(name):
                self.assertEqual(ingredients.section(name), a, name)
        self.assertEqual(ingredients.section("hähnchenbrüste xl", {"hähnchenbrüste xl": ingredients.ELSE}), ingredients.MEAT)


class Origin(unittest.TestCase):
    def test_ingredient_knows_their_recipes(self):
        import datetime as dt

        import db as db
        import plan
        import shopping
        db.reconnect(":memory:")
        a = db.save_recipe({"title": "Kassler mit Sauerkraut – nach Hausfrauenart", "ingredients": ["2 Zwiebeln", "500 g Sauerkraut"]})
        b = db.save_recipe({"title": "Gulasch", "ingredients": ["1 Zwiebel"]})
        h = plan.today()
        plan.suggest(h.isoformat(), a, "Alex Example")
        plan.suggest((h + dt.timedelta(days=1)).isoformat(), b, "Alex Example")
        with mock.patch("ai.question_json", side_effect=RuntimeError("off")):
            e = shopping.compute([], days=2, remember=False)
        post = {p["name"]: p["recipes"] for g in e["sections"] for p in g["post"]}
        self.assertEqual(post["zwiebel"], ["Kassler mit Sauerkraut – nach Hausfrauenart", "Gulasch"])
        self.assertEqual(post["sauerkraut"], ["Kassler mit Sauerkraut – nach Hausfrauenart"])


class Description(unittest.TestCase):
    def test_for_text(self):
        import shopping
        self.assertEqual(shopping.for_text(["Kassler mit Sauerkraut – nach Hausfrauenart", "Chicken Nuggets / mit Panade"]),
                         "für Kassler mit Sauerkraut · Chicken Nuggets")
        self.assertEqual(shopping.for_text([]), "")

    def test_ha_list_gets_description_and_keeps_old(self):
        import ha
        calls = []

        def call_service(domain, service, data=None, answer=False):
            calls.append((service, data))
            if service == "add_item":
                on.append({"summary": data["item"], "uid": "n%d" % len(calls)})
            elif service == "remove_item":
                on[:] = [e for e in on if e["uid"] not in data["item"]]
            return {"service_response": {"todo.x": {"items": list(on)}}}
        on = [{"summary": "Milch", "uid": "1", "description": "für Kaffee"}]
        import db as db
        import shopping
        db.reconnect(":memory:")
        with_ = {"attributes": {"supported_features": 15 | 64}}
        with mock.patch("ha.call_service", side_effect=call_service), mock.patch("ha.state", return_value=with_), mock.patch("time.sleep"):
            ha.shopping_list_new("todo.x", lambda pending: {"items": pending + ["2 Zwiebeln"], "descriptions": {"2 Zwiebeln": "für Gulasch"}})
        new = [d for s, d in calls if s == "add_item"]
        self.assertEqual(new, [{"entity_id": "todo.x", "item": "Milch", "description": "für Kaffee"},
                               {"entity_id": "todo.x", "item": "2 Zwiebeln", "description": "für Gulasch"}])
        self.assertEqual(shopping.for_remembered(), {"Milch": "für Kaffee", "2 Zwiebeln": "für Gulasch"})
        # simple HA shopping list (no description, features 15): do not send a description, but remember it
        calls.clear()
        with mock.patch("ha.call_service", side_effect=call_service), mock.patch("ha.state", return_value={"attributes": {"supported_features": 15}}), \
                mock.patch("time.sleep"):
            ha.shopping_list_new("todo.x", lambda pending: {"items": ["3 Möhren"], "descriptions": {"3 Möhren": "für Suppe"}})
        self.assertEqual([d for s, d in calls if s == "add_item"], [{"entity_id": "todo.x", "item": "3 Möhren"}])
        self.assertEqual(shopping.for_remembered(), {"3 Möhren": "für Suppe"})


class NewCompute(unittest.TestCase):
    def test_plan_entries_new_own_stay(self):
        import db as db
        import plan
        import shopping
        db.reconnect(":memory:")
        a = db.save_recipe({"title": "Chili sin carne", "ingredients": ["420 g Chili Bohnen", "1 Zwiebel"]})
        plan.suggest(plan.today().isoformat(), a, "Alex Example")
        with mock.patch("ai.question_json", side_effect=RuntimeError("off")):
            e1 = shopping.compute(["Geschenk für Oma"], days=1)              # takes over the day
            old = ["1 Dose Bohnen (je 400 g)", "1 Zwiebel", "Geschenk für Oma"]    # this is how it was on the list before
            e2 = shopping.new_compute(old, days=1)
        self.assertIn("Chili-Bohnen: 450 g", e2["items"])
        self.assertNotIn("1 Dose Bohnen (je 400 g)", e2["items"])
        self.assertIn("Geschenk für Oma", e2["items"])
        self.assertEqual(e2["items"].count("1 Zwiebel"), 1)
        self.assertEqual(e2["descriptions"]["1 Zwiebel"], "für Chili sin carne")
        self.assertTrue(e1["days"])


class AiSections(unittest.TestCase):
    def test_ai_answer_becomes_pictured(self):
        import db as db
        import shopping
        db.reconnect(":memory:")
        with mock.patch("ai.question_json", return_value=({"Brezelstangen": "brot und backwaren"}, "gemini-ha")) as k:
            g = shopping.sections_learn(["brezelstangen", "hähnchenbrüste"])
        self.assertEqual(g["brezelstangen"], ingredients.BREAD)
        self.assertTrue(k.call_args.kwargs.get("urgent"))
        self.assertNotIn("hähnchenbrüste", k.call_args[0][0].split("Artikel:")[-1])     # the catalogue knows it itself


class GeminiGentle(unittest.TestCase):
    def test_limit_and_pause(self):
        import ai
        ai._gemini.update(last_used=0.0, day="", count=0, pause_until=0.0)
        os.environ["AI_HA_ENTITY"] = "ai_task.google_ai_task"      # AI from HA chosen in the settings
        self.addCleanup(os.environ.pop, "AI_HA_ENTITY", None)
        with mock.patch("ha.available", return_value=True), mock.patch("time.sleep"), \
                mock.patch("ha.call_service", return_value={"service_response": {"data": '```json\n{"a": 1}\n```'}}) as d:
            self.assertEqual(ai.ha_gemini_json("x"), {"a": 1})
            self.assertEqual(d.call_args[0][:2], ("ai_task", "generate_data"))
        with mock.patch("ha.available", return_value=True), mock.patch("time.sleep"), \
                mock.patch("ha.call_service", side_effect=OSError("429 quota")):
            with self.assertRaises(RuntimeError):
                ai.ha_gemini_json("x")
        self.assertFalse(ai.gemini_free())          # an hour's pause
        ai._gemini.update(pause_until=0.0, count=ai.GEMINI_PRO_DAY)
        self.assertFalse(ai.gemini_free())          # Tageslimit
        ai._gemini.update(count=0)


class HotDogBuns(unittest.TestCase):
    """Benno, 20.12.2026: “4 Hot Dog Brötchen” was “Brötchen” on the list – the long rolls are a product of their own."""

    def tearDown(self):
        i18n.apply(None)

    def test_every_spelling_is_one_item_apart_from_rolls(self):
        found = items("4 Hot Dog Brötchen", "2 Hotdog-Brötchen", "1 Hotdogbrötchen", "1 Hot-Dog-Brötchen", "4 Brötchen",
                      "4 Burgerbrötchen")
        self.assertEqual(found, {"8 Hotdog-Brötchen": ingredients.BREAD, "4 Brötchen": ingredients.BREAD,
                                 "4 Burgerbrötchen": ingredients.BREAD})
        self.assertEqual(set(items("1 Hotdog Brötchen", "2 Hot-Dog Brötchen", "1 Hot Dog-Brötchen")), {"4 Hotdog-Brötchen"})

    def test_one_piece_and_no_amount_are_written_well(self):
        self.assertEqual(set(items("1 Hot Dog Brötchen")), {"1 Hotdogbrötchen"})
        self.assertEqual(set(items("Hot Dog Brötchen")), {"Hotdogbrötchen"})
        self.assertEqual(set(items("2 Pck. Hot Dog Brötchen")), {"2 Packungen Hotdogbrötchen"})

    def test_other_list_languages(self):
        for language, lines, text in (("en", ("4 hot dog buns", "1 hotdog bun", "1 hot-dog bun"), "6 hot dog buns"),
                                      ("en", ("1 hot dog bun",), "1 hot dog bun"),
                                      ("es", ("4 panes de perrito caliente", "1 pan de hot dog", "1 pan para hot dog"),
                                       "6 panes de perrito caliente"),
                                      ("es", ("2 Pan para Hot Dog", "1 panes para hot-dog", "1 pan de hotdog", "1 panes para perritos calientes",
                                              "1 pan para perritos"),
                                       "6 panes de perrito caliente"),
                                      ("fr", ("4 pains à hot-dog", "1 pain hot-dog", "1 pains hot dog"), "6 pains à hot-dog"),
                                      ("nl", ("4 hotdogbroodjes", "1 hotdog-broodje", "1 hotdog broodjes"), "6 hotdogbroodjes"),
                                      ("it", ("4 panini per hot dog", "2 pane per hot dog"), "6 panini per hot dog")):
            with self.subTest(language):
                i18n.apply(language)
                self.assertEqual(items(*lines), {text: ingredients.BREAD})

    def test_bread_stays_bread(self):
        for language, line, text in (("de", "2 Brot", "2 Brote"), ("en", "2 loaves of bread", "2 loaves"), ("en", "2 bread", "2 loaves"),
                                     ("fr", "2 pains", "2 pains"), ("es", "2 pan", "2 panes"), ("it", "2 pane", "2 pani"), ("it", "2 panini", "2 panini"),
                                     ("nl", "2 brood", "2 broden"), ("nl", "4 broodjes", "4 broodjes"),
                                     ("nl", "1 broodje", "1 broodje"), ("it", "1 panino", "1 panino"), ("en", "4 bread rolls", "4 bread rolls")):
            with self.subTest(line):
                i18n.apply(language)
                self.assertEqual(items(line), {text: ingredients.BREAD})
                self.assertEqual(items(text), {text: ingredients.BREAD})             # and once more, as the list is read back
        i18n.apply("nl")
        self.assertEqual(set(items("3 sneetjes brood")), {"Brood: 3 plakjes"})      # slices, not three loaves
        self.assertTrue(ingredients.fresh("panino") and ingredients.fresh("broodje"))      # kept as short as bread

    def test_spanish_para_still_ends_other_names(self):
        i18n.apply("es")
        self.assertEqual(ingredients.split("200 g de salsa para perritos")[0]["name"], "salsa")
        self.assertEqual(ingredients.split("2 mostaza para hot dog")[0]["name"], "mostaza")
        # CodeRabbit on #192: all capitals too
        for mixed in ("2 PaN para hot dog", "4 pAnEs para Hot Dog"):         # Copilot: any mix of capitals
            self.assertEqual(ingredients.split(mixed)[0]["name"], ingredients.split(mixed.lower())[0]["name"])
        self.assertEqual(ingredients.split("2 PAN para hot dog")[0]["name"], ingredients.split("2 pan para hot dog")[0]["name"])


if __name__ == "__main__":
    unittest.main()
