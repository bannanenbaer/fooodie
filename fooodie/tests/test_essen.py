"""Tests ohne Netz und ohne Browser:  python -m unittest discover -s tests  (im Ordner dienst/)"""
import datetime as dt
import json
import os
import random
import sys
import threading
import unittest
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["ESSEN_LOKAL_TEST"] = "1"   # requests from 127.0.0.1 count as local only in tests
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"
os.environ["OLLAMA_BUSY_FILE"] = os.path.join(os.path.dirname(__file__), "_gibtsnicht", ".ollama_busy")

import einkauf  # noqa: E402
import plan  # noqa: E402
import rezeptimport  # noqa: E402
import speicher as db  # noqa: E402
import zutaten  # noqa: E402

B, S, W = "Alex Example", "Sam Example", "Kim Example"
KEINE_KI = mock.patch("ki.frage_json", side_effect=RuntimeError("aus"))


def liste(*zeilen):
    t = []
    for z in zeilen:
        t += zutaten.zerlege(z)
    return {e["text"] for e in zutaten.zusammenfassen(t)}


def rezept(titel, zut):
    return db.rezept_speichern({"titel": titel, "zutaten": zut, "schritte": ["Kochen."]})


def tag_in(n):
    return (plan.heute() + dt.timedelta(days=n)).isoformat()



def geraet(wer):
    """Personenschlüssel wie für ein bestätigtes Gerät (die Seitenleiste legt ihn an) – für Tests über HTTP."""
    import hashlib, secrets, time
    import speicher
    roh = "fp_" + secrets.token_urlsafe(16)
    speicher.tu("INSERT INTO api_schluessel (name, hash, wer, recht, erstellt) VALUES (?,?,?,?,?)",
                "Test", hashlib.sha256(roh.encode()).hexdigest(), wer, "person", time.time())
    return roh

class Mengen(unittest.TestCase):
    def test_beispiele_aus_dem_plan(self):
        self.assertIn("Zucker: 40 g", liste("2 TL Zucker", "1 EL Zucker", "20 g Zucker"))
        self.assertIn("3 Zwiebeln", liste("1 Zwiebel", "2 Zwiebeln"))
        self.assertIn("2 Becher Sahne (je 200 ml)", liste("150 ml Sahne", "200 ml Sahne"))

    def test_dosen_und_stueck(self):
        self.assertIn("2 Dosen Gehackte Tomaten (je 400 g)", liste("1 Dose gehackte Tomaten", "400 g stückige Tomaten"))
        self.assertIn("2 Stück Butter (je 250 g)", liste("1 Stück Butter", "30 g Butter"))
        self.assertIn("Knoblauch: 3 Zehen", liste("2 Knoblauchzehen", "1 Zehe Knoblauch"))

    def test_genaue_namen_bleiben(self):
        l = liste("500 g Rindergulasch", "500 g Spaghetti", "500 g Penne", "250 g rote Linsen", "2 Lachsfilets",
                  "800 g Kartoffeln", "3 Kartoffeln", "1 Paprika", "2 Paprikaschoten")
        for t in ("Rindergulasch: 500 g", "1 Packung Spaghetti (je 500 g)", "1 Packung Penne (je 500 g)",
                  "Rote Linsen: 250 g", "2 Lachsfilets", "Kartoffeln: 1,1 kg", "3 Paprika"):
            self.assertIn(t, l)

    def test_eigene_ausgabe_wird_wieder_gelesen(self):
        self.assertIn("4 Becher Sahne (je 200 ml)", liste("2 Becher Sahne (je 200 ml)", "300 ml Sahne"))
        self.assertIn("Zucker: 50 g", liste("Zucker: 40 g", "10 g Zucker"))

    def test_salz_und_pfeffer_sind_zwei_zutaten_und_vorrat_startet_leer(self):
        t = zutaten.zerlege("Salz und Pfeffer")
        self.assertEqual([x["name"] for x in t], ["salz", "pfeffer"])
        self.assertFalse(any(zutaten.ist_vorrat(x["name"]) for x in t))
        self.assertTrue(zutaten.ist_vorrat("salz", {"salz": True}))

    def test_kartoffeln_nur_in_gramm_bleiben_gewicht(self):
        self.assertIn("Kartoffeln: 1,8 kg", liste("800 g Kartoffeln", "1 kg Kartoffeln"))

    def test_dose_mit_klammer_endung(self):
        self.assertIn("2 Dosen Gehackte Tomaten (je 400 g)", liste("2 Dose(n) REWE Beste Wahl stückige Tomaten (à 400 g)"))
        self.assertIn("Paniermehl: 20 g", liste("2 EL ja! Paniermehl"))

    def test_unbekanntes_bleibt_wie_es_ist(self):
        self.assertIn("Geschenk für Oma", liste("Geschenk für Oma"))

    def test_sortierung_nach_markt(self):
        t = []
        for z in ("TK-Erbsen", "Milch", "2 Zwiebeln", "500 g Spaghetti", "Hackfleisch", "Brot"):
            t += zutaten.zerlege(z)
        reihe = [e["abteilung"] for e in zutaten.sortieren(zutaten.zusammenfassen(t))]
        self.assertEqual(reihe, ["Obst & Gemüse", "Brot & Backwaren", "Kühlregal", "Fleisch & Fisch",
                                 "Nudeln, Reis & Konserven", "Tiefkühl"])


class Abstimmung(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        self.a, self.b, self.c = rezept("Gulasch", ["500 g Rindergulasch"]), rezept("Pizza", ["Mehl"]), rezept("Suppe", ["Möhren"])

    def test_kiosk_darf_nicht(self):
        d = tag_in(3)
        with self.assertRaises(plan.Fehler):
            plan.vorschlagen(d, self.a, "Kiosk")
        v = plan.vorschlagen(d, self.a, B)
        with self.assertRaises(plan.Fehler):
            plan.abstimmen(v, "Kiosk", "ja")

    def test_mehrheit(self):
        d = tag_in(5)
        v1 = plan.vorschlagen(d, self.a, B)
        plan.vorschlagen(d, self.b, S)
        plan.abstimmen(v1, W, "ja")
        t = plan.tag(d)
        self.assertEqual((t["gewinner"], t["status"]), (v1, "mehrheit"))

    def test_nur_eine_ja_stimme_pro_tag(self):
        d = tag_in(5)
        v1 = plan.vorschlagen(d, self.a, B)
        v2 = plan.vorschlagen(d, self.b, B)
        t = plan.tag(d)
        self.assertEqual([v["dafuer"] for v in t["vorschlaege"]], [[], [B]])
        self.assertNotEqual(v1, v2)

    def test_eins_eins_eins_wird_gelost_und_bleibt_gleich(self):
        d = tag_in(5)
        ids = {plan.vorschlagen(d, self.a, B), plan.vorschlagen(d, self.b, S), plan.vorschlagen(d, self.c, W)}
        t1, t2 = plan.tag(d), plan.tag(d)
        self.assertEqual(t1["status"], "ausgelost")
        self.assertIn(t1["gewinner"], ids)
        self.assertEqual(t1["gewinner"], t2["gewinner"])

    def test_offen_solange_stimmen_fehlen(self):
        d = tag_in(5)
        plan.vorschlagen(d, self.a, B)
        plan.vorschlagen(d, self.b, S)
        self.assertEqual(plan.tag(d)["status"], "offen")
        # spätestens morgen wird gelost
        d2 = tag_in(1)
        plan.vorschlagen(d2, self.a, B)
        plan.vorschlagen(d2, self.b, S)
        self.assertEqual(plan.tag(d2)["status"], "ausgelost")

    def test_mehrheit_dagegen_fliegt_raus(self):
        d = tag_in(5)
        v1 = plan.vorschlagen(d, self.a, B)
        with mock.patch("plan.ersatz"):          # ohne automatischen KI-Ersatz (eigener Test in test_lernen.py)
            plan.abstimmen(v1, S, "nein")
            plan.abstimmen(v1, W, "nein")
        self.assertEqual(plan.tag(d)["status"], "abgelehnt")


class Plaene(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        self.r = {
            "gulasch": rezept("Gulasch mit Kartoffeln", ["500 g Rindergulasch", "800 g Kartoffeln"]),
            "schnitzel": rezept("Schnitzel mit Pommes", ["4 Schnitzel", "TK-Pommes"]),
            "bolo": rezept("Spaghetti Bolognese", ["400 g Hackfleisch", "500 g Spaghetti"]),
            "risotto": rezept("Pilzrisotto", ["300 g Risottoreis", "250 g Champignons"]),
            "gratin": rezept("Kartoffelgratin", ["1 kg Kartoffeln", "200 ml Sahne"]),
            "lachs": rezept("Lachs mit Reis", ["2 Lachsfilets", "200 g Reis"]),
            "pasta": rezept("Pasta mit Tomaten", ["500 g Penne", "1 Dose Tomaten"]),
            "suppe": rezept("Linsensuppe", ["250 g rote Linsen", "2 Möhren"]),
            "curry": rezept("Hähnchencurry", ["500 g Hähnchenbrust", "Kokosmilch", "Reis"]),
        }

    def test_einordnung(self):
        e = plan.einordnung(db.rezept(self.r["gulasch"]))
        self.assertEqual(e, {"fleisch": "fleisch", "beilage": "kartoffel"})
        self.assertEqual(plan.einordnung(db.rezept(self.r["suppe"])), {"fleisch": None, "beilage": None})

    def test_ki_plan_ohne_wiederholung(self):
        import aktivitaeten
        aktivitaeten.speichern([])          # hier nur Rezepte (Aktivitäten: test_aktivitaeten)
        for seed in range(30):
            db.tu("DELETE FROM vorschlaege")
            info = plan.ki_plan(B, tage=7, zufall=random.Random(seed))
            folge = [(t["datum"], db.rezept(t["rezept_id"])) for t in info["tage"]]
            self.assertEqual(plan.abwechslung(folge), [], "seed %d" % seed)
            self.assertEqual(len({t["rezept_id"] for t in info["tage"]}), 7)

    def test_ki_plan_laesst_belegte_tage_in_ruhe(self):
        plan.vorschlagen(tag_in(0), self.r["gulasch"], B)
        info = plan.ki_plan(B, tage=3, zufall=random.Random(1))
        self.assertEqual([t["datum"] for t in info["tage"]], [tag_in(1), tag_in(2)])
        morgen = db.rezept(info["tage"][0]["rezept_id"])
        self.assertEqual(plan._konflikt(plan.einordnung(db.rezept(self.r["gulasch"])), plan.einordnung(morgen)), [])

    def test_hand_plan_genehmigen_und_aendern(self):
        p = plan.hand_plan(B, {tag_in(2): self.r["gulasch"], tag_in(3): self.r["schnitzel"], tag_in(4): self.r["suppe"]})
        self.assertFalse(p["genehmigt"])
        self.assertEqual(p["hinweise"][0]["text"].split(": ")[1], "zweimal Fleisch hintereinander")
        # Sam schlägt für Tag 3 etwas anderes vor und genehmigt den Rest
        plan.aenderung(tag_in(3), self.r["pasta"], S)
        p = plan.genehmigen(p["id"], S)
        self.assertTrue(p["genehmigt"])
        self.assertEqual(plan.tag(tag_in(2))["status"], "mehrheit")
        t3 = plan.tag(tag_in(3))
        self.assertEqual(t3["status"], "offen")          # 1:1, Kim fehlt noch
        v_pasta = next(v["id"] for v in t3["vorschlaege"] if v["rezept_id"] == self.r["pasta"])
        plan.abstimmen(v_pasta, W, "ja")
        self.assertEqual(plan.tag(tag_in(3))["gewinner"], v_pasta)


class Einkauf(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")

    def test_liste_aus_plan_ohne_vorrat_und_nur_einmal(self):
        for n in ("Salz", "Pfeffer", "Zucker"):
            einkauf.vorrat_setzen(n, True)            # „immer im Haus“ selbst markiert
        a = rezept("A", ["2 Zwiebeln", "150 ml Sahne", "Salz und Pfeffer", "2 TL Zucker"])
        b = rezept("B", ["1 Zwiebel", "200 ml Sahne", "1 Prise Salz"])
        plan.vorschlagen(tag_in(0), a, B)
        plan.vorschlagen(tag_in(1), b, B)
        with KEINE_KI:
            e = einkauf.berechnen(["Milch", "Geschenk für Oma"], tage=2)
            self.assertEqual(e["liste"], ["3 Zwiebeln", "2 Becher Sahne (je 200 ml)", "Milch", "Geschenk für Oma"])
            self.assertIn("Salz", e["weggelassen"])
            # zweiter Lauf: Tage sind schon übernommen, nur die offenen Einträge bleiben
            e2 = einkauf.berechnen(e["liste"], tage=2)
            self.assertEqual(e2["liste"], e["liste"])
            # Liste geleert: übernommene Tage erscheinen in Schritt 1 als „schon“ und kommen nur ausdrücklich gewählt wieder
            t = einkauf.berechnen([], tage=2, merken=False, nur_tage=True)
            self.assertEqual((t["tage"], [x["titel"] for x in t["schon"]]), ([], ["A", "B"]))
            e3 = einkauf.berechnen([], tage=2, tage_wahl=[tag_in(1)])
            self.assertEqual(e3["liste"], ["1 Zwiebel", "1 Becher Sahne (je 200 ml)"])

    def test_auswahl_nur_angehakte(self):
        a = rezept("A", ["2 Zwiebeln", "150 ml Sahne", "1 Prise Salz"])
        plan.vorschlagen(tag_in(0), a, B)
        with KEINE_KI:
            vorschau = einkauf.berechnen([], tage=1, merken=False)
            self.assertEqual(vorschau["liste"], ["2 Zwiebeln", "1 Becher Sahne (je 200 ml)", "Salz"])   # nichts versteckt
            self.assertEqual([p["name"] for g in vorschau["abteilungen"] for p in g["posten"]], ["zwiebel", "sahne", "salz"])
            e = einkauf.berechnen(["Brot"], tage=1, auswahl=["zwiebel"])
            self.assertEqual(e["liste"], ["2 Zwiebeln", "Brot"])        # Selbsteingetragenes bleibt immer
        self.assertEqual(einkauf.vorrat_liste(), [])

    def test_ist_alle(self):
        einkauf.vorrat_setzen("Salz", True)
        einkauf.ist_alle("Salz")
        with KEINE_KI:
            self.assertEqual(einkauf.berechnen([], tage=0)["liste"], ["Salz"])
            self.assertEqual(einkauf.berechnen([], tage=0)["liste"], [])

    def test_unbekanntes_lernt_ki_einmal(self):
        with mock.patch("ki.frage_json", return_value=({"tahin": "Nudeln, Reis & Konserven"}, "ollama")) as k:
            e = einkauf.berechnen(["Tahin"], tage=0)
            einkauf.berechnen(["Tahin"], tage=0)
        self.assertEqual(e["abteilungen"][0]["name"], "Nudeln, Reis & Konserven")
        self.assertEqual(k.call_count, 2)          # einmal die Zeile verstehen, einmal die Abteilung – beim zweiten Mal nichts mehr


class Import(unittest.TestCase):
    def test_jsonld_mit_graph_und_abschnitten(self):
        block = json.dumps({"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "name": "x"},
            {"@type": ["Recipe"], "name": "Kartoffelsuppe &amp; Würstchen", "recipeYield": ["4", "4 Portionen"],
             "totalTime": "PT1H5M", "image": [{"url": "https://bild/x.jpg"}],
             "recipeIngredient": ["1 kg Kartoffeln", "2 Würstchen"],
             "recipeInstructions": [{"@type": "HowToSection", "name": "Suppe", "itemListElement": [
                 {"@type": "HowToStep", "text": "Kartoffeln <b>schälen</b>."}, {"@type": "HowToStep", "text": "Kochen."}]}]}]})
        r = rezeptimport.aus_jsonld(["kaputt{", block])
        self.assertEqual(r["titel"], "Kartoffelsuppe & Würstchen")
        self.assertEqual(r["schritte"], ["Kartoffeln schälen .", "Kochen."])
        self.assertEqual((r["portionen"], r["minuten"], r["bild_url"]), (4, 65, "https://bild/x.jpg"))
        self.assertTrue(rezeptimport.vollstaendig(r))

    def test_schritte_als_text(self):
        r = rezeptimport.aus_jsonld([json.dumps({"@type": "Recipe", "name": "X", "recipeIngredient": ["a", "b"],
                                                 "recipeInstructions": "1. Erst das. 2. Dann das.<br>3. Fertig"})])
        self.assertEqual(r["schritte"], ["Erst das.", "Dann das.", "Fertig"])


class KiSchutz(unittest.TestCase):
    TEXT = ("Spaghetti Bolognese Zutaten 500 g Spaghetti 400 g Hackfleisch 1 Zwiebel 1 Dose Tomaten "
            "Zubereitung Zwiebel würfeln, Hack anbraten, Tomaten dazu, mit Spaghetti servieren. " * 2)

    def test_erfundenes_rezept_wird_verworfen(self):
        erfunden = {"rezept_gefunden": True, "titel": "Rührkuchen", "zutaten": ["200 g Mehl", "2 Eier", "125 g Zucker"],
                    "schritte": ["Backen."]}
        with mock.patch("ki.frage_json", return_value=(erfunden, "ollama")):
            with self.assertRaises(RuntimeError):
                rezeptimport.aus_text_mit_ki(self.TEXT)

    def test_kein_rezept_im_text(self):
        with mock.patch("ki.frage_json", return_value=({"rezept_gefunden": False}, "ollama")):
            with self.assertRaises(RuntimeError):
                rezeptimport.aus_text_mit_ki("Nur einen Moment … Zeig uns, dass du kein Roboter bist. " * 5)

    def test_eingefuegter_text(self):
        echt = {"rezept_gefunden": True, "titel": "Spaghetti Bolognese", "portionen": 4,
                "zutaten": ["500 g Spaghetti", "400 g Hackfleisch", "1 Zwiebel", "1 Dose Tomaten"],
                "schritte": ["Zwiebel würfeln.", "Hack anbraten.", "Mit Spaghetti servieren."]}
        with mock.patch("ki.frage_json", return_value=(echt, "ollama")):
            r = rezeptimport.aus_eingefuegtem(self.TEXT, "https://www.rewe.de/rezepte/x/")
        self.assertEqual((r["titel"], len(r["zutaten"]), r["quelle"]), ("Spaghetti Bolognese", 4, "https://www.rewe.de/rezepte/x/"))

    def test_eingefuegtes_jsonld_ohne_ki(self):
        j = json.dumps({"@type": "Recipe", "name": "X", "recipeIngredient": ["1 Ei", "100 g Mehl"], "recipeInstructions": "Rühren."})
        with KEINE_KI:
            self.assertEqual(rezeptimport.aus_eingefuegtem(j)["titel"], "X")


class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import essen
        db.neu_verbinden(":memory:")
        cls.srv = essen.ThreadingHTTPServer(("127.0.0.1", 0), essen.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d/api" % cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def ruf(self, pfad, daten=None, ohne_schluessel=False):
        if daten and daten.get("wer") and not ohne_schluessel:          # wie ein bestätigtes Gerät
            daten = dict(daten, schluessel=geraet(daten["wer"]))
        req = urllib.request.Request(self.url + pfad, json.dumps(daten).encode() if daten is not None else None,
                                     {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode())

    def test_nur_bestaetigte_personen(self):
        rid = rezept("Linsen", ["200 g Linsen"])
        code, v = self.ruf("/vorschlag", {"wer": B, "datum": tag_in(3), "rezept_id": rid}, ohne_schluessel=True)
        self.assertEqual(code, 400)
        self.assertIn("Seitenleiste", v["fehler"])
        code, v = self.ruf("/vorschlag", {"wer": B, "datum": tag_in(3), "rezept_id": rid})
        self.assertEqual(code, 200)
        # fremder Name mit eigenem Schlüssel: zählt als der Schlüsselinhaber, nicht als der angegebene Name
        code, t = self.ruf("/stimme", {"wer": B, "vorschlag_id": v["id"], "wert": "nein", "schluessel": geraet(S)}, ohne_schluessel=True)
        self.assertEqual(code, 200)
        self.assertEqual([s["wer"] for s in t["tag"]["vorschlaege"][0]["stimmen"] if s["wert"] == "nein"], [S])
        # ungültiger Schlüssel: wie ohne
        code, _ = self.ruf("/stimme", {"wer": B, "vorschlag_id": v["id"], "wert": "ja", "schluessel": "fp_falsch"}, ohne_schluessel=True)
        self.assertEqual(code, 400)

    def test_ablauf(self):
        rid = rezept("Gulasch", ["500 g Gulasch"])
        self.assertEqual(self.ruf("/status")[1]["rezepte"], 1)
        code, v = self.ruf("/vorschlag", {"wer": B, "datum": tag_in(2), "rezept_id": rid})
        self.assertEqual(code, 200)
        self.assertEqual(self.ruf("/stimme", {"wer": "Kiosk", "vorschlag_id": v["id"], "wert": "ja"})[0], 400)
        code, t = self.ruf("/stimme", {"wer": S, "vorschlag_id": v["id"], "wert": "unbedingt"})
        self.assertEqual(t["tag"]["status"], "mehrheit")
        p = self.ruf("/plan?tage=3")[1]
        self.assertEqual(p["tage"][2]["rezept_id"], rid)
        self.assertEqual(self.ruf("/rezept/%d" % rid)[1]["einordnung"]["fleisch"], "fleisch")
        self.assertEqual(self.ruf("/gibtsnicht")[0], 404)


if __name__ == "__main__":
    unittest.main()


class EinkaufAuswahl(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")

    def test_nur_gewaehlte_gerichte_und_rest_bleibt_offen(self):
        a = rezept("A", ["2 Zwiebeln"])
        b = rezept("B", ["500 g Penne"])
        plan.vorschlagen(tag_in(0), a, B)
        plan.vorschlagen(tag_in(1), b, B)
        with KEINE_KI:
            alle = einkauf.berechnen([], tage=2, merken=False)
            self.assertEqual([t["titel"] for t in alle["tage"]], ["A", "B"])
            e = einkauf.berechnen([], tage=2, tage_wahl=[tag_in(1)])
            self.assertEqual(e["liste"], ["1 Packung Penne (je 500 g)"])
            self.assertEqual([t["titel"] for t in e["tage"]], ["B"])
            spaeter = einkauf.berechnen([], tage=2, merken=False)          # A kommt beim nächsten Mal noch
            self.assertEqual([t["titel"] for t in spaeter["tage"]], ["A"])
            leer = einkauf.berechnen([], tage=2, tage_wahl=[], merken=False)
            self.assertEqual(leer["liste"], [])
