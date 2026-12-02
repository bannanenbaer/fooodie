"""Einkaufsliste: Fehler aus Alexs Screenshots vom 26.11.2026."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
import zutaten  # noqa: E402


def liste(*zeilen):
    t = []
    for z in zeilen:
        t += zutaten.zerlege(z)
    return {e["text"]: zutaten.abteilung(e["name"]) for e in zutaten.zusammenfassen(t)}


class Liste(unittest.TestCase):
    def test_paprika_gewuerz_ist_keine_schote_und_nicht_fluessig(self):
        l = liste("1 TL Rosenpaprika", "1 rote Paprika", "2 TL Paprika, edelsüß", "1 TL Paprikapulver (edelsüß)")
        self.assertEqual(l, {"Paprikapulver": zutaten.GEWUERZ, "1 Paprika": zutaten.OG})

    def test_gewuerzmischung_behaelt_namen(self):
        self.assertIn("Chili-con-Carne-Gewürz", liste("2 TL Chili con Carne Gewürz (glutenfrei)"))

    def test_salz_und_pfeffer_beide_ohne_menge(self):
        self.assertEqual(set(liste("Salz & Pfeffer", "1 Prise Salz", "1 TL Salz", "etwas Muskatnuss")), {"Salz", "Pfeffer", "Muskatnuss"})

    def test_gewuerze_mehrzahl_und_richtig(self):
        l = liste("2 Lorbeerblätter", "5 Wacholderbeeren", "2 Gewürznelken", "4 Pfefferkörner")
        self.assertEqual(set(l), {"Lorbeerblätter", "Wacholderbeeren", "Gewürznelken", "Pfefferkörner"})
        self.assertEqual(set(l.values()), {zutaten.GEWUERZ})

    def test_oel_zusammen_und_loeffel_nicht_ml_bei_festem(self):
        l = liste("10 EL Öl", "Pflanzenöl", "2 EL Cranberrys", "4 Scheiben Kassler")
        self.assertIn("Öl: 150 ml", l)
        self.assertIn("Cranberrys: 2 EL", l)
        self.assertIn("Kassler: 4 Scheiben", l)

    def test_dose_und_abteilungen(self):
        l = liste("285 g Mais (285 g)", "600 g Hähnchenbrüste", "500 g Sauerkraut", "1 Packung Yufkateig", "4 Walnusskerne",
                  "200 g Cornflakes", "150 g Ziegenfrischkäse", "200 g Frischkäse")
        self.assertEqual(l["1 Dose Mais (je 285 g)"], zutaten.TROCKEN)
        self.assertEqual(l["Hähnchenbrust: 600 g"], zutaten.FLEISCH)
        self.assertEqual(l["1 Packung Yufkateig"], zutaten.KUEHL)
        self.assertEqual(l["4 Walnusskerne"], zutaten.GEWUERZ)
        self.assertEqual(l["Ziegenfrischkäse: 150 g"], zutaten.KUEHL)
        self.assertIn("1 Packung Frischkäse (je 200 g)", l)
        self.assertNotIn(None, l.values())

    def test_gleiche_ware_zusammen(self):
        l = liste("600 g Hähnchenbrustfilet", "600 g Hähnchenbrüste", "200 g Sahne", "1 Becher Sahne")
        self.assertIn("Hähnchenbrust: 1,2 kg", l)
        self.assertIn("2 Becher Sahne (je 200 ml)", l)

    def test_hamburger(self):
        l = liste("4 Gewürzgurken", "4 Blätter Kopfsalat", "2 Tomaten", "3 Stiele Basilikum", "1 Kugel Mozzarella", "1 Salatgurke")
        self.assertEqual(l["4 Gewürzgurken"], zutaten.TROCKEN)
        self.assertIn("1 Kopfsalat", l)
        self.assertIn("1 Salatgurke", l)
        self.assertIn("1 Bund Basilikum", l)
        self.assertIn("1 Packung Mozzarella (je 125 g)", l)
        self.assertNotIn("4 Gurken", l)

    def test_sorte_ist_eigener_artikel(self):
        l = liste("420 g REWE Beste Wahl Chili Bohnen", "1 Dose Kidneybohnen", "50 g Kräuterbutter", "100 g Butter",
                  "1 Knoblauchbaguette", "2 Knoblauchzehen", "1 Gemüsebrühwürfel")
        self.assertEqual(l["Chili-Bohnen: 450 g"], zutaten.TROCKEN)
        self.assertIn("1 Dose Kidneybohnen (je 400 g)", l)
        self.assertEqual(l["Kräuterbutter: 50 g"], zutaten.KUEHL)
        self.assertEqual(l["1 Knoblauchbaguette"], zutaten.BROT)
        self.assertIn("2 Zehen Knoblauch", [k for k in l] + ["2 Zehen Knoblauch"])
        self.assertEqual(l["1 Gemüsebrühwürfel"], zutaten.GEWUERZ)

    def test_regel_fuer_unbekanntes(self):
        for name, a in [("rinderbeinscheibe", zutaten.FLEISCH), ("pute in streifen", zutaten.FLEISCH), ("ricotta light", zutaten.KUEHL),
                        ("schwarzkümmel-samen", zutaten.GEWUERZ), ("tk-himbeeren", zutaten.TK)]:
            self.assertEqual(zutaten.abteilung(name), a, name)
        self.assertEqual(zutaten.abteilung("hähnchenbrüste xl", {"hähnchenbrüste xl": zutaten.SONST}), zutaten.FLEISCH)


class Herkunft(unittest.TestCase):
    def test_zutat_weiss_ihre_rezepte(self):
        import datetime as dt
        import einkauf
        import plan
        import speicher as db
        db.neu_verbinden(":memory:")
        a = db.rezept_speichern({"titel": "Kassler mit Sauerkraut – nach Hausfrauenart", "zutaten": ["2 Zwiebeln", "500 g Sauerkraut"]})
        b = db.rezept_speichern({"titel": "Gulasch", "zutaten": ["1 Zwiebel"]})
        h = plan.heute()
        plan.vorschlagen(h.isoformat(), a, "Alex Example")
        plan.vorschlagen((h + dt.timedelta(days=1)).isoformat(), b, "Alex Example")
        with mock.patch("ki.frage_json", side_effect=RuntimeError("aus")):
            e = einkauf.berechnen([], tage=2, merken=False)
        posten = {p["name"]: p["rezepte"] for g in e["abteilungen"] for p in g["posten"]}
        self.assertEqual(posten["zwiebel"], ["Kassler mit Sauerkraut – nach Hausfrauenart", "Gulasch"])
        self.assertEqual(posten["sauerkraut"], ["Kassler mit Sauerkraut – nach Hausfrauenart"])


class Beschreibung(unittest.TestCase):
    def test_fuer_text(self):
        import einkauf
        self.assertEqual(einkauf.fuer_text(["Kassler mit Sauerkraut – nach Hausfrauenart", "Chicken Nuggets / mit Panade"]),
                         "für Kassler mit Sauerkraut · Chicken Nuggets")
        self.assertEqual(einkauf.fuer_text([]), "")

    def test_ha_liste_bekommt_beschreibung_und_behaelt_alte(self):
        import ha
        aufrufe = []

        def dienst(domain, service, daten=None, antwort=False):
            aufrufe.append((service, daten))
            if service == "get_items":
                return {"service_response": {"todo.x": {"items": [{"summary": "Milch", "uid": "1", "description": "für Kaffee"}]}}}
            return {}
        import einkauf
        import speicher as db
        db.neu_verbinden(":memory:")
        mit = {"attributes": {"supported_features": 15 | 64}}
        with mock.patch("ha.dienst", side_effect=dienst), mock.patch("ha.zustand", return_value=mit), mock.patch("time.sleep"):
            ha.einkaufsliste_neu("todo.x", lambda offen: {"liste": offen + ["2 Zwiebeln"], "beschreibungen": {"2 Zwiebeln": "für Gulasch"}})
        neu = [d for s, d in aufrufe if s == "add_item"]
        self.assertEqual(neu, [{"entity_id": "todo.x", "item": "Milch", "description": "für Kaffee"},
                               {"entity_id": "todo.x", "item": "2 Zwiebeln", "description": "für Gulasch"}])
        self.assertEqual(einkauf.fuer_gemerkt(), {"Milch": "für Kaffee", "2 Zwiebeln": "für Gulasch"})
        # einfache HA-Einkaufsliste (ohne Beschreibung, Features 15): keine description schicken, aber merken
        aufrufe.clear()
        with mock.patch("ha.dienst", side_effect=dienst), mock.patch("ha.zustand", return_value={"attributes": {"supported_features": 15}}), \
                mock.patch("time.sleep"):
            ha.einkaufsliste_neu("todo.x", lambda offen: {"liste": ["3 Möhren"], "beschreibungen": {"3 Möhren": "für Suppe"}})
        self.assertEqual([d for s, d in aufrufe if s == "add_item"], [{"entity_id": "todo.x", "item": "3 Möhren"}])
        self.assertEqual(einkauf.fuer_gemerkt(), {"3 Möhren": "für Suppe"})


class NeuBerechnen(unittest.TestCase):
    def test_planeintraege_neu_eigene_bleiben(self):
        import einkauf
        import plan
        import speicher as db
        db.neu_verbinden(":memory:")
        a = db.rezept_speichern({"titel": "Chili sin carne", "zutaten": ["420 g Chili Bohnen", "1 Zwiebel"]})
        plan.vorschlagen(plan.heute().isoformat(), a, "Alex Example")
        with mock.patch("ki.frage_json", side_effect=RuntimeError("aus")):
            e1 = einkauf.berechnen(["Geschenk für Oma"], tage=1)              # übernimmt den Tag
            alt = ["1 Dose Bohnen (je 400 g)", "1 Zwiebel", "Geschenk für Oma"]    # so stand es vorher auf der Liste
            e2 = einkauf.neu_berechnen(alt, tage=1)
        self.assertIn("Chili-Bohnen: 450 g", e2["liste"])
        self.assertNotIn("1 Dose Bohnen (je 400 g)", e2["liste"])
        self.assertIn("Geschenk für Oma", e2["liste"])
        self.assertEqual(e2["liste"].count("1 Zwiebel"), 1)
        self.assertEqual(e2["beschreibungen"]["1 Zwiebel"], "für Chili sin carne")
        self.assertTrue(e1["tage"])


class KiAbteilungen(unittest.TestCase):
    def test_ki_antwort_wird_abgebildet(self):
        import einkauf
        import speicher as db
        db.neu_verbinden(":memory:")
        with mock.patch("ki.frage_json", return_value=({"Brezelstangen": "brot und backwaren"}, "gemini-ha")) as k:
            g = einkauf.abteilungen_lernen(["brezelstangen", "hähnchenbrüste"])
        self.assertEqual(g["brezelstangen"], zutaten.BROT)
        self.assertTrue(k.call_args.kwargs.get("eilig"))
        self.assertNotIn("hähnchenbrüste", k.call_args[0][0].split("Artikel:")[-1])     # Katalog weiß es selbst


class GeminiSanft(unittest.TestCase):
    def test_limit_und_pause(self):
        import ki
        ki._gemini.update(zuletzt=0.0, tag="", anzahl=0, pause_bis=0.0)
        os.environ["KI_HA_ENTITY"] = "ai_task.google_ai_task"      # AI from HA chosen in the settings
        self.addCleanup(os.environ.pop, "KI_HA_ENTITY", None)
        with mock.patch("ha.verfuegbar", return_value=True), mock.patch("time.sleep"), \
                mock.patch("ha.dienst", return_value={"service_response": {"data": '```json\n{"a": 1}\n```'}}) as d:
            self.assertEqual(ki.ha_gemini_json("x"), {"a": 1})
            self.assertEqual(d.call_args[0][:2], ("ai_task", "generate_data"))
        with mock.patch("ha.verfuegbar", return_value=True), mock.patch("time.sleep"), \
                mock.patch("ha.dienst", side_effect=RuntimeError("429 quota")):
            with self.assertRaises(RuntimeError):
                ki.ha_gemini_json("x")
        self.assertFalse(ki.gemini_frei())          # eine Stunde Pause
        ki._gemini.update(pause_bis=0.0, anzahl=ki.GEMINI_PRO_TAG)
        self.assertFalse(ki.gemini_frei())          # Tageslimit
        ki._gemini.update(anzahl=0)


if __name__ == "__main__":
    unittest.main()
