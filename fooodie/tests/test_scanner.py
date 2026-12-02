"""Strichcode-Scanner am Wand-Tablet (1.15.0): Zuordnung, unbekannter Code, doppelter Scan, Vorrat, Liste."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"

import essen  # noqa: E402
import scanner  # noqa: E402
import speicher as db  # noqa: E402
import vorrat  # noqa: E402

MILCH, KEKS, NIX = "4008452011003", "4000000000017", "4000000000024"


def off(antworten):
    """Ersatz für Open Food Facts: zählt die Abrufe."""
    abrufe = []

    def suche(ean):
        abrufe.append(ean)
        name = antworten.get(ean, "")
        return {"ean": ean, "name": name, "marke": "", "zutat": vorrat._zutat_von(name) if name else "",
                "menge": 1, "einheit": "stk", "haltbar_tage": None}
    return suche, abrufe


class Scanner(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS vorrat (name TEXT PRIMARY KEY, ist_vorrat INTEGER, alle INTEGER DEFAULT 0);")
        vorrat.einrichten()
        scanner._zuletzt.clear()

    def test_zuordnung_wird_gemerkt(self):
        suche, abrufe = off({MILCH: "Weihenstephan H-Milch 3,5 %"})
        a = scanner.erkennen(MILCH, suche)
        self.assertEqual(a["text"], "Milch")          # Zutat aus dem Katalog statt Markenname
        self.assertTrue(a["bekannt"])
        b = scanner.erkennen(MILCH, suche)            # zweites Mal: aus der eigenen Datenbank, ohne Internet
        self.assertEqual(b["text"], "Milch")
        self.assertEqual(abrufe, [MILCH])

    def test_produktname_wenn_keine_zutat(self):
        suche, _ = off({KEKS: "Leibniz Butterkeks"})
        self.assertIn("Butterkeks", scanner.erkennen(KEKS, suche)["text"])

    def test_unbekannter_code_und_nachbenennen(self):
        suche, _ = off({})
        a = scanner.erkennen(NIX, suche)
        self.assertFalse(a["bekannt"])
        self.assertEqual(a["text"], "Unbekannter Artikel (EAN %s)" % NIX)
        self.assertEqual([u["ean"] for u in scanner.unbekannte()], [NIX])
        t = scanner.benennen(NIX, "Spülmaschinentabs")
        self.assertEqual(t["alt"], a["text"])
        self.assertEqual(scanner.unbekannte(), [])
        self.assertTrue(scanner.erkennen(NIX, suche)["bekannt"])

    def test_unbekannter_artikel_bleibt_auf_der_liste_lesbar(self):
        t = "Unbekannter Artikel (EAN %s)" % NIX
        self.assertIn(t, scanner.neue_liste(["Brot"], t)["liste"])

    def test_ungueltiger_code(self):
        with self.assertRaises(ValueError):
            scanner._code("12345")

    def test_doppelter_scan_zaehlt_einmal(self):
        self.assertFalse(scanner.doppelt(MILCH, 1000.0))
        self.assertTrue(scanner.doppelt(MILCH, 1004.0))
        self.assertFalse(scanner.doppelt(KEKS, 1004.0))
        self.assertFalse(scanner.doppelt(MILCH, 1000.0 + scanner.SPERRE_S + 1))

    def test_nicht_doppelt_auf_die_liste(self):
        self.assertTrue(scanner.neue_liste(["2 l Milch", "Brot"], "Milch")["schon_drauf"])
        n = scanner.neue_liste(["Brot"], "Milch")
        self.assertFalse(n["schon_drauf"])
        self.assertEqual(sorted(n["liste"]), ["Brot", "Milch"])

    def test_vorrat_eine_packung_raus(self):
        vorrat.einbuchen({"ean": MILCH, "name": "H-Milch", "zutat": "milch", "menge": 1000, "einheit": "ml", "anzahl": 2}, "Alex Example")
        self.assertEqual(scanner.aus_vorrat(MILCH, "milch"), "H-Milch")
        self.assertEqual(db.eins("SELECT COUNT(*) n FROM bestand")["n"], 1)
        self.assertIsNone(scanner.aus_vorrat(KEKS, "keks"))

    def test_scan_ganz_ohne_ha_und_doppelt(self):
        suche, _ = off({MILCH: "H-Milch"})
        with mock.patch.object(vorrat, "produkt", suche), mock.patch.object(essen.ha, "verfuegbar", return_value=False):
            r = essen.barcode_scan(MILCH, "kueche")
            self.assertEqual(r["text"], "Milch")
            self.assertIn("Milch", r["meldung"])
            self.assertTrue(essen.barcode_scan(MILCH, "kueche")["doppelt"])


if __name__ == "__main__":
    unittest.main()
