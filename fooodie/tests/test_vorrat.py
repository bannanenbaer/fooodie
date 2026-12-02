"""Tests für Vorrat, Mindestbestand, „gekocht“, Ablauf-Bonus im KI-Plan und die Einordnung (ohne Netz)."""
import datetime as dt
import os
import random
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["ESSEN_LOKAL_TEST"] = "1"   # requests from 127.0.0.1 count as local only in tests
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"

import einkauf  # noqa: E402
import plan  # noqa: E402
import speicher as db  # noqa: E402
import vorrat  # noqa: E402

B = "Alex Example"
KEINE_KI = mock.patch("ki.frage_json", side_effect=RuntimeError("aus"))


def tag(n):
    return (plan.heute() + dt.timedelta(days=n)).isoformat()


def rezept(titel, zut):
    return db.rezept_speichern({"titel": titel, "zutaten": zut, "schritte": ["Kochen."]})



def geraet(wer):
    """Personenschlüssel wie für ein bestätigtes Gerät (die Seitenleiste legt ihn an) – für Tests über HTTP."""
    import hashlib, secrets, time
    import speicher
    roh = "fp_" + secrets.token_urlsafe(16)
    speicher.tu("INSERT INTO api_schluessel (name, hash, wer, recht, erstellt) VALUES (?,?,?,?,?)",
                "Test", hashlib.sha256(roh.encode()).hexdigest(), wer, "person", time.time())
    return roh

class Vorrat(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        vorrat.einrichten()

    def test_mengen_aus_packungstext(self):
        self.assertEqual(vorrat._menge_aus("500 g"), (500, "g"))
        self.assertEqual(vorrat._menge_aus("1,5 l"), (1500, "ml"))
        self.assertEqual(vorrat._menge_aus("6 x 0,33 l"), (1980, "ml"))
        self.assertEqual(vorrat._menge_aus("Stück"), (1.0, "stk"))

    def test_produkt_von_open_food_facts_und_gemerkt(self):
        antwort = mock.MagicMock()
        antwort.__enter__.return_value.read.return_value = (
            b'{"status":1,"product":{"product_name":"H-Milch 3,5%","brands":"Weihenstephan","product_quantity":1000,"product_quantity_unit":"ml"}}')
        with mock.patch("urllib.request.urlopen", return_value=antwort):
            p = vorrat.produkt("4008452027701")
        self.assertEqual((p["zutat"], p["menge"], p["einheit"], p["bekannt"]), ("milch", 1000, "ml", False))
        vorrat.einbuchen(dict(p, ablauf=tag(9)), B)
        p2 = vorrat.produkt("4008452027701")
        self.assertEqual((p2["bekannt"], p2["haltbar_tage"]), (True, 9))

    def test_kiosk_darf_nicht_einbuchen(self):
        with self.assertRaises(plan.Fehler):
            vorrat.einbuchen({"name": "Milch", "zutat": "milch", "menge": 1000, "einheit": "ml"}, "Kiosk")

    def test_verbrauchen_aelteste_zuerst(self):
        vorrat.einbuchen({"name": "Sahne", "zutat": "sahne", "menge": 200, "einheit": "ml", "ablauf": tag(5)}, B)
        vorrat.einbuchen({"name": "Sahne", "zutat": "sahne", "menge": 200, "einheit": "ml", "ablauf": tag(2)}, B)
        vorrat.verbrauchen(B, zutat="sahne")
        self.assertEqual([r["ablauf"] for r in db.alle("SELECT ablauf FROM bestand")], [tag(5)])

    def test_mindestbestand_kommt_auf_die_liste(self):
        vorrat.einbuchen({"name": "Milch", "zutat": "milch", "menge": 1000, "einheit": "ml"}, B)
        vorrat.mindest_setzen("milch", 2000, "ml", B)
        self.assertEqual(vorrat.knapp(), [{"zutat": "milch", "fehlt": 1000, "einheit": "ml"}])
        with KEINE_KI:
            self.assertEqual(einkauf.berechnen([], tage=0)["liste"], ["Milch: 1 l"])
            # steht schon drauf -> nicht doppelt
            self.assertEqual(einkauf.berechnen(["Milch: 1 l"], tage=0)["liste"], ["Milch: 1 l"])

    def test_gekocht_zieht_ab(self):
        rid = rezept("Gulasch", ["500 g Rindergulasch", "2 Zwiebeln", "100 ml Sahne"])
        plan.vorschlagen(tag(0), rid, B)
        vorrat.einbuchen({"name": "Zwiebeln", "zutat": "zwiebel", "menge": 1, "einheit": "stk", "anzahl": 3}, B)
        vorrat.einbuchen({"name": "Sahne", "zutat": "sahne", "menge": 200, "einheit": "ml"}, B)
        erg = vorrat.gekocht(tag(0), B)
        self.assertEqual(sorted(erg["abgezogen"]), ["Sahne", "Zwiebel"])
        s = vorrat.summen()
        self.assertEqual((s["zwiebel"]["menge"], s["sahne"]["menge"]), (1, 100))
        with self.assertRaises(plan.Fehler):
            vorrat.gekocht(tag(0), B)          # nicht doppelt

    def test_ki_plan_nimmt_bald_ablaufendes(self):
        for i in range(8):
            rezept("Gericht %d" % i, ["200 g Reis", "1 Möhre"] if i % 2 else ["300 g Kartoffeln", "1 Zwiebel"])
        sahne = rezept("Nudeln mit Sahnesoße", ["200 ml Sahne", "500 g Nudeln"])
        vorrat.einbuchen({"name": "Sahne", "zutat": "sahne", "menge": 200, "einheit": "ml", "ablauf": tag(1)}, B)
        info = plan.ki_plan(B, tage=3, zufall=random.Random(3))
        v = db.eins("SELECT * FROM vorschlaege WHERE rezept_id=?", sahne)
        self.assertIsNotNone(v, info)
        self.assertIn("Sahne", v["notiz"])


class Kochmodus(unittest.TestCase):
    def test_zutaten_je_schritt(self):
        import zutaten
        z = ["4 Zwiebeln", "2 Knoblauchzehen", "4 EL Olivenöl", "500 g Hackfleisch (gemischt)", "1 Ei (M)", "1 TL Oregano", "60 g Mandeln"]
        s = ["Zwiebeln und Knoblauch würfeln, in 1 EL Öl andünsten.", "Hack und Ei verkneten, mit Oregano würzen.", "Mit Mandeln bestreuen."]
        self.assertEqual(zutaten.schritt_zuordnung(z, s), [[0, 1, 2], [3, 4, 5], [6]])

    def test_notizen(self):
        import essen, json as js, threading, urllib.request
        db.neu_verbinden(":memory:")
        rid = rezept("Gulasch", ["500 g Gulasch"])
        srv = essen.ThreadingHTTPServer(("127.0.0.1", 0), essen.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:%d/api/rezept/%d" % (srv.server_address[1], rid)

        def post(pfad, d):
            d = dict(d, schluessel=geraet(d["wer"])) if d.get("wer") else d
            req = urllib.request.Request(url + pfad, js.dumps(d).encode(), {"Content-Type": "application/json"})
            try:
                return js.loads(urllib.request.urlopen(req).read())
            except urllib.error.HTTPError as e:
                return {"code": e.code}
        k = post("/kommentar", {"wer": B, "text": "Weniger Salz", "schritt": 0})
        self.assertEqual(post("/kommentar", {"wer": "Kiosk", "text": "x"}), {"code": 400})
        self.assertEqual(post("/kommentar_weg", {"wer": "Sam Example", "id": k["id"]}), {"code": 400})
        r = js.loads(urllib.request.urlopen(url).read())
        self.assertEqual([(x["wer"], x["text"], x["schritt"]) for x in r["kommentare"]], [(B, "Weniger Salz", 0)])
        self.assertEqual(r["schritt_zutaten"], [[]])
        self.assertEqual(post("/kommentar_weg", {"wer": B, "id": k["id"]}), {"ok": True})
        srv.shutdown()


class BildNachtraeglich(unittest.TestCase):
    def test_bild_hochladen_und_link(self):
        import base64, essen, json as js, threading, urllib.request
        db.neu_verbinden(":memory:")
        rid = rezept("Pasta", ["500 g Nudeln"])
        srv = essen.ThreadingHTTPServer(("127.0.0.1", 0), essen.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:%d/api/rezept/%d/bild" % (srv.server_address[1], rid)

        def post(d):
            if d.get("wer"):                    # als bestätigtes Gerät dieser Person
                d = dict(d, schluessel=geraet(d["wer"]))
            req = urllib.request.Request(url, js.dumps(d).encode(), {"Content-Type": "application/json"})
            try:
                return js.loads(urllib.request.urlopen(req).read())
            except urllib.error.HTTPError as e:
                return {"code": e.code, **js.loads(e.read())}
        roh = b"\xff\xd8\xff\xe0BILD"
        daten = base64.b64encode(roh).decode()
        with mock.patch("rezeptimport.bild_speichern") as speichern:
            self.assertEqual(post({"wer": "Kiosk", "daten": daten})["code"], 400)
            v = post({"wer": B, "daten": daten})["bild"]
            self.assertGreater(v, 1)
            self.assertEqual(speichern.call_args[0][1], roh)
            with mock.patch("rezeptimport.bild_laden", return_value=None):
                self.assertIn("Datei hochladen", post({"wer": B, "url": "https://cdn.lidl.example/x.jpg"})["fehler"])
        self.assertEqual(db.eins("SELECT bild FROM rezepte WHERE id=?", rid)["bild"], v)
        srv.shutdown()


class PlanVerschieben(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")

    def test_verschieben_und_tauschen(self):
        a, b = rezept("A", ["1 Ei", "100 g Mehl"]), rezept("B", ["2 Zwiebeln", "1 Möhre"])
        va = plan.vorschlagen(tag(2), a, B)
        plan.abstimmen(va, "Sam Example", "ja")
        plan.vorschlagen(tag(3), b, B)
        plan.verschieben(tag(2), tag(3), B)                 # belegt -> tauschen
        self.assertEqual(plan.gewinner_rezept(tag(3)), a)
        self.assertEqual(plan.gewinner_rezept(tag(2)), b)
        self.assertEqual(plan.tag(tag(3))["status"], "mehrheit")   # Stimmen ziehen mit
        plan.verschieben(tag(3), tag(5), B)                 # frei -> verschieben
        self.assertEqual((plan.gewinner_rezept(tag(5)), plan.gewinner_rezept(tag(3))), (a, None))
        with self.assertRaises(plan.Fehler):
            plan.verschieben(tag(3), tag(4), B)             # leerer Tag
        with self.assertRaises(plan.Fehler):
            plan.verschieben(tag(5), tag(6), "Kiosk")


class RezeptBearbeiten(unittest.TestCase):
    def test_bearbeiten(self):
        import essen, json as js, threading, urllib.request
        db.neu_verbinden(":memory:")
        rid = db.rezept_speichern({"titel": "Tagliatele", "zutaten": ["1 Ei"], "schritte": ["Kochen."], "status": "vorschau"})
        srv = essen.ThreadingHTTPServer(("127.0.0.1", 0), essen.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = "http://127.0.0.1:%d/api/rezept/%d/bearbeiten" % (srv.server_address[1], rid)

        def post(d):
            if d.get("wer"):                    # als bestätigtes Gerät dieser Person
                d = dict(d, schluessel=geraet(d["wer"]))
            req = urllib.request.Request(url, js.dumps(d).encode(), {"Content-Type": "application/json"})
            try:
                return js.loads(urllib.request.urlopen(req).read())
            except urllib.error.HTTPError as e:
                return {"code": e.code}
        r = post({"wer": B, "titel": "Tagliatelle", "portionen": "2", "zutaten": ["250 g Tagliatelle", " ", "1 Ei"], "schritte": ["Kochen.", "Essen."]})
        self.assertEqual((r["titel"], r["portionen"], r["zutaten"], r["schritte"], r["status"]),
                         ("Tagliatelle", 2, ["250 g Tagliatelle", "1 Ei"], ["Kochen.", "Essen."], "vorschau"))
        self.assertEqual(post({"wer": B, "titel": " "}), {"code": 400})
        self.assertEqual(post({"wer": "Kiosk", "titel": "x"}), {"code": 400})
        srv.shutdown()


class SammelImport(unittest.TestCase):
    def test_sammel_import_und_meldung(self):
        import essen
        db.neu_verbinden(":memory:")
        db.rezept_speichern({"titel": "Schon da", "quelle": "https://x.de/a", "zutaten": ["1 Ei"], "schritte": ["x"]})
        with mock.patch("essen._importe") as q:
            erg = essen.sammel_import(["https://x.de/a", "https://x.de/b", "kein-link"], B)
        self.assertEqual((erg["importe"], erg["schon_da"], len(erg["fehler"])), (1, ["Schon da"], 1))
        jid = q.put.call_args[0][0]
        rid = db.rezept_speichern({"titel": "Neu B", "quelle": "https://x.de/b", "zutaten": ["1 Ei"], "schritte": ["x"]})
        db.tu("UPDATE importe SET status='fertig', rezept_id=? WHERE id=?", rid, jid)
        with mock.patch("ha.verfuegbar", return_value=True), mock.patch("ha.dienst") as d:
            essen._sammel_pruefen(jid)
        daten = d.call_args[0][2]
        self.assertEqual(daten["title"], "Fooodie: 1 Rezepte importiert, 1 Fehler")
        self.assertIn("- Neu B", daten["message"])
        self.assertIn("Schon vorhanden", daten["message"])
        with self.assertRaises(plan.Fehler):
            essen.sammel_import(["https://x.de/c"], "Kiosk")


class Einordnung(unittest.TestCase):
    def test_titel_zaehlt_nur_ohne_zutaten(self):
        self.assertEqual(plan.einordnung({"titel": "Pfannkuchen-Spaghetti", "zutaten": ["200 g Mehl", "2 Eier"]})["beilage"], None)
        self.assertEqual(plan.einordnung({"titel": "Spaghetti Bolognese", "zutaten": []})["beilage"], "nudeln")


if __name__ == "__main__":
    unittest.main()
