"""1.16.0: Einstufung (Mittagsgericht/Aufwand/Kosten), KI-Plan-Regeln, Rezeptsuche im Netz (ohne Netz getestet)."""
import datetime as dt
import json
import os
import random
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"
os.environ["OLLAMA_BUSY_FILE"] = os.path.join(os.path.dirname(__file__), "_gibtsnicht", ".ollama_busy")

import auswahl  # noqa: E402
import plan  # noqa: E402
import rezeptsuche  # noqa: E402
import speicher as db  # noqa: E402

B = "Alex Example"
KEINE_KI = mock.patch("ki.frage_json", side_effect=RuntimeError("aus"))


def rezept(titel, zut, minuten=None):
    return db.rezept_speichern({"titel": titel, "zutaten": zut, "schritte": ["Kochen."], "minuten": minuten})


def montag_in_wochen(n=1):
    h = plan.heute()
    return h + dt.timedelta(days=7 * n - h.weekday())


class Einstufung(unittest.TestCase):
    def test_schaetzen(self):
        art = lambda t, m=None, z=(): auswahl.schaetzen({"titel": t, "minuten": m, "zutaten": list(z)})  # noqa: E731
        for t in ("Omas Apfelkuchen mit Rührteig", "Mutzen mit Ingwer-Birnenkompott", "Saftiges Brownie Rezept",
                  "Zitronen-Tiramisu", "Klassischer Käsekuchen"):
            self.assertEqual(art(t)["art"], "suess", t)
        for t in ("Eierkuchen", "Flammkuchen mit Birne", "Spaghetti alla carbonara", "Milchreis - Grundrezept",
                  "Chicken Teriyaki – schnell und einfach"):
            self.assertEqual(art(t)["art"], "haupt", t)
        self.assertEqual(art("Naan Brot")["art"], "beilage")
        self.assertEqual(art("Mango-Chili Grill-Dip")["art"], "beilage")
        self.assertEqual(art("Pizza Donuts / Fingerfood")["art"], "snack")
        self.assertEqual(art("Haferbrei")["art"], "fruehstueck")
        self.assertEqual(art("Reste")["art"], "sonstiges")
        r = art("Rinderbraten mit Glühweinsoße, Wurzelgemüse und Polenta", 150, ["1 kg Rinderbraten"])
        self.assertEqual((r["aufwand"], r["kosten"]), ("aufwendig", "teuer"))
        r = art("Linsensuppe", 30, ["250 g rote Linsen", "2 Möhren"])
        self.assertEqual((r["aufwand"], r["kosten"]), ("einfach", "guenstig"))

    def test_von_hand_bleibt(self):
        db.neu_verbinden(":memory:")
        rid = rezept("Pfannkuchen", ["Mehl", "Eier", "Milch"], 20)
        auswahl.regeln_nachholen()
        auswahl.von_hand(rid, {"art": "suess"})
        self.assertEqual(db.rezept(rid)["einstufung"], "hand")
        with mock.patch("ki.frage_json", return_value=({"rezepte": [{"id": rid, "art": "haupt", "aufwand": "einfach", "kosten": "guenstig"}]}, "ollama")):
            auswahl.ki_einstufen([rid])
        self.assertEqual(db.rezept(rid)["art"], "suess")

    def test_ki_irrtum_wird_korrigiert(self):
        r = lambda t, z=(): {"titel": t, "zutaten": list(z)}  # noqa: E731
        self.assertEqual(auswahl.plausibel("suess", r("Korean Fried Chicken", ["500 g Hähnchen"])), "haupt")
        self.assertEqual(auswahl.plausibel("suess", r("Pulled Pork Sandwiches", ["1 kg Schweinenacken"])), "haupt")
        self.assertEqual(auswahl.plausibel("snack", r("Burger Hawaii", ["Rinderhack", "Ananas"])), "haupt")
        self.assertEqual(auswahl.plausibel("suess", r("Milchreis", ["Milchreis", "Zucker"])), "haupt")
        self.assertEqual(auswahl.plausibel("suess", r("Zitronen-Tiramisu", ["Zucker"])), "suess")
        self.assertEqual(auswahl.plausibel("beilage", r("Naan Brot", ["Mehl"])), "beilage")

    def test_ki_einstufung_prueft_werte(self):
        db.neu_verbinden(":memory:")
        rid = rezept("Gulasch", ["Rindfleisch"], 120)
        auswahl.regeln_nachholen()
        with mock.patch("ki.frage_json", return_value=({"rezepte": [{"id": rid, "art": "quatsch", "aufwand": "aufwendig", "kosten": "teuer"}]}, "ollama")):
            auswahl.ki_einstufen([rid])
        r = db.rezept(rid)
        self.assertEqual((r["art"], r["aufwand"], r["kosten"], r["einstufung"]), ("haupt", "aufwendig", "teuer", "ki"))


class KiPlanRegeln(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS vorrat (name TEXT PRIMARY KEY, ist_vorrat INTEGER, alle INTEGER DEFAULT 0);")
        self.kuchen = rezept("Omas Apfelkuchen", ["Äpfel", "Mehl", "Zucker"], 60)
        self.braten = rezept("Rinderbraten mit Rotkohl", ["1 kg Rinderbraten", "Rotkohl"], 180)
        # nur zwei werktagstaugliche Gerichte, dafür viele aufwendige (für Mo–Fr fehlt also etwas)
        self.einfach = [rezept(t, z, 30) for t, z in (("Linsensuppe", ["250 g rote Linsen"]), ("Pasta mit Tomaten", ["500 g Penne"]))]
        self.aufwendig = [rezept(t, z, 150) for t, z in (
            ("Rinderrouladen", ["4 Rinderrouladen"]), ("Gulasch", ["1 kg Rindergulasch"]), ("Sauerbraten", ["1 kg Rinderbraten"]),
            ("Schweinebraten", ["1 kg Schweinenacken", "Kartoffeln"]), ("Kartoffelgratin", ["1 kg Kartoffeln", "Sahne"]),
            ("Gemüselasagne", ["Lasagneplatten", "Zucchini"]))]
        auswahl.regeln_nachholen()
        plan.SUCHE = None

    def tearDown(self):
        plan.SUCHE = None

    def test_kein_kuchen_und_werktags_kein_braten(self):
        mo = montag_in_wochen()
        for seed in range(15):
            db.tu("DELETE FROM vorschlaege")
            info = plan.ki_plan(B, mo.isoformat(), 7, zufall=random.Random(seed), suchen=False)
            for t in info["tage"]:
                self.assertNotEqual(t["rezept_id"], self.kuchen)
                if plan._datum(t["datum"]).weekday() < 5:
                    self.assertNotEqual(t["rezept_id"], self.braten)

    def test_fehlende_tage_werden_gesucht(self):
        aufrufe = []
        plan.SUCHE = lambda wer, start, tage, bedarf: aufrufe.append(bedarf) or [b["datum"] for b in bedarf]
        mo = montag_in_wochen()
        info = plan.ki_plan(B, mo.isoformat(), 7, zufall=random.Random(1))
        self.assertEqual(len(aufrufe), 1)
        frei = [b["datum"] for b in aufrufe[0]]
        self.assertTrue(frei)
        self.assertTrue(all(b["werktag"] for b in aufrufe[0] if plan._datum(b["datum"]).weekday() < 5))
        self.assertEqual(sorted(frei + [t["datum"] for t in info["tage"]]), [(mo + dt.timedelta(days=i)).isoformat() for i in range(7)])
        self.assertIn("suche im Netz", info["hinweise"][0]["text"])

    def test_ohne_suche_bleiben_tage_frei_mit_hinweis(self):
        mo = montag_in_wochen()
        info = plan.ki_plan(B, mo.isoformat(), 7, zufall=random.Random(2), suchen=False)
        self.assertLess(len(info["tage"]), 7)
        self.assertIn("kein passendes Rezept", " ".join(h["text"] for h in info["hinweise"]))


class Abwechslung(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS vorrat (name TEXT PRIMARY KEY, ist_vorrat INTEGER, alle INTEGER DEFAULT 0);")
        self.burger = [rezept(t, ["Brötchen", "Rinderhack"], 30) for t in ("Klassischer Hamburger", "Smashburger", "Schweizer Burger")]
        self.andere = [rezept(t, z, 30) for t, z in (
            ("Linsensuppe", ["Linsen"]), ("Pasta mit Tomaten", ["Penne"]), ("Hähnchencurry", ["Hähnchen", "Reis"]),
            ("Kartoffelgratin", ["Kartoffeln"]), ("Gemüsepfanne", ["Paprika"]), ("Pfannkuchen", ["Mehl", "Eier"]),
            ("Käsespätzle", ["Spätzle", "Käse"]), ("Frikadellen", ["Hack"]), ("Flammkuchen", ["Teig", "Speck"]),
            ("Gemüselasagne", ["Lasagneplatten"]), ("Ofengemüse", ["Kürbis"]), ("Milchreis", ["Reis", "Milch"]),
            ("Wraps", ["Tortilla"]), ("Gnocchi mit Salbei", ["Gnocchi"]))]
        auswahl.regeln_nachholen()

    def test_gerichtsart(self):
        self.assertEqual(plan.gerichtsart({"titel": "Saftiger Smashburger"}), "Burger/Sandwich")
        self.assertEqual(plan.gerichtsart({"titel": "Korean Fried Chicken"}), "Paniertes")
        self.assertIsNone(plan.gerichtsart({"titel": "Käsespätzle"}))

    def test_burger_hoechstens_einmal_pro_woche(self):
        mo = montag_in_wochen()
        for seed in range(10):
            db.tu("DELETE FROM vorschlaege")
            info = plan.ki_plan(B, mo.isoformat(), 14, zufall=random.Random(seed), suchen=False)
            tage = sorted(plan._datum(t["datum"]) for t in info["tage"] if plan.gerichtsart(db.rezept(t["rezept_id"])) == "Burger/Sandwich")
            for a, b in zip(tage, tage[1:]):
                self.assertGreaterEqual((b - a).days, 7, "seed %d" % seed)

    def test_vor_kurzem_gegessen_kommt_nicht(self):
        vor14 = (plan.heute() - dt.timedelta(days=14)).isoformat()
        plan.vorschlagen(vor14, self.andere[0], B)
        db.tu("UPDATE vorschlaege SET fest=? WHERE datum=?", B, vor14)
        self.assertEqual(plan.gewinner_rezept(vor14), self.andere[0])
        for seed in range(10):
            db.tu("DELETE FROM vorschlaege WHERE datum>?", vor14)
            info = plan.ki_plan(B, None, 7, zufall=random.Random(seed), suchen=False)
            self.assertNotIn(self.andere[0], [t["rezept_id"] for t in info["tage"]])


SEITE = """<html><script type="application/ld+json">%s</script></html>"""


def ld(name, wert, stimmen, minuten=30, zut=("500 g Nudeln", "1 Brokkoli", "Sahne")):
    return SEITE % json.dumps({"@type": "Recipe", "name": name, "recipeIngredient": list(zut), "totalTime": "PT%dM" % minuten,
                               "aggregateRating": {"ratingValue": wert, "ratingCount": stimmen}})


class Rezeptsuche(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")

    def test_duckduckgo_links(self):
        h = '<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fa.de%2Fx&amp;rut=1">x</a>'
        with mock.patch.object(rezeptsuche, "_holen", return_value=("", h)):
            self.assertEqual(rezeptsuche.ddg_links("x"), ["https://a.de/x"])

    def test_bewertung_und_auswahl(self):
        seiten = {"https://a.de/1": ld("Brokkoli-Nudeln", "4,8", 3), "https://b.de/2": ld("Nudeln mit Brokkoli", 4.6, 250),
                  "https://www.chefkoch.de/3": ld("Brokkolinudeln", 5, 9999),
                  "https://c.de/4": ld("Nudelauflauf mit Garnelen", 4.9, 500), "https://d.de/5": "<html>kein Rezept</html>"}
        with mock.patch.object(rezeptsuche, "_holen", side_effect=lambda u, timeout=20: (u, seiten[u])), \
                mock.patch.object(rezeptsuche, "suchen", return_value=list(seiten)), KEINE_KI:
            k = rezeptsuche.bestes_fuer({"datum": "2026-11-23", "werktag": True}, versuche=1)
        self.assertEqual(k["url"], "https://b.de/2")       # viele gute Bewertungen schlagen drei sehr gute; Chefkoch/teuer raus
        self.assertEqual(k["stimmen"], 250)

    def test_schon_vorhandenes_nicht_noch_mal(self):
        db.rezept_speichern({"titel": "Nudeln mit Brokkoli", "zutaten": ["x"], "schritte": ["y"], "quelle": "https://b.de/2"})
        k = {"url": "https://b.de/2", "titel": "Nudeln mit Brokkoli", "sterne": 4.6, "stimmen": 9, "minuten": 20,
             "zutaten": ["a", "b", "c"]}
        self.assertFalse(rezeptsuche.passt(k, {}))


if __name__ == "__main__":
    unittest.main()
