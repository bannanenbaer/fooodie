"""Bewertungen, Allergien/„mag nicht“ (verschlüsselt) und doppelte Rezepte (1.14.0)."""
import datetime as dt
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["WAEHLER"] = "Alex Example,Sam Example,Kim Example"

import plan  # noqa: E402
import speicher as db  # noqa: E402
import vorlieben  # noqa: E402

try:
    import cryptography  # noqa: F401
    KRYPTO = True
except ImportError:
    KRYPTO = False

B, S, W = "Alex Example", "Sam Example", "Kim Example"


def rezept(titel, zut, quelle=None):
    return db.rezept_speichern({"titel": titel, "zutaten": zut, "schritte": ["Kochen."], "quelle": quelle})


class Bewertung(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")

    def test_sterne(self):
        r = rezept("Gulasch", ["1 kg Rind"])
        vorlieben.bewerten(r, B, "2026-11-18", 5)
        vorlieben.bewerten(r, S, "2026-11-18", 3)
        self.assertEqual(vorlieben.bewertung(r), {"schnitt": 4.0, "anzahl": 2})
        vorlieben.bewerten(r, B, "2026-11-18", 0)                 # zurücknehmen
        self.assertEqual(vorlieben.schnitte(), {r: 3.0})
        with self.assertRaises(ValueError):
            vorlieben.bewerten(r, B, "2026-11-18", 7)

    def test_doppelte_und_zusammenfuehren(self):
        a = rezept("Omas Gulasch", ["1 kg Rind"], "https://x.de/gulasch")
        b = rezept("Gulasch – schnell und einfach", ["1 kg Rind"], "https://x.de/gulasch")
        c = rezept("Linsensuppe", ["Linsen"])
        p = vorlieben.doppelte()
        self.assertEqual([(x["a"]["id"], x["b"]["id"], x["grund"]) for x in p], [(a, b, "gleiche Quelle")])
        d = (plan.heute() + dt.timedelta(days=2)).isoformat()
        plan.vorschlagen(d, b, B)
        vorlieben.bewerten(b, S, "2026-11-01", 4)
        vorlieben.zusammenfuehren(a, b)
        self.assertEqual(plan.gewinner_rezept(d), a)
        self.assertEqual(vorlieben.schnitte(), {a: 4.0})
        self.assertIsNone(db.eins("SELECT 1 FROM rezepte WHERE id=?", b))
        self.assertTrue(db.eins("SELECT 1 FROM rezepte WHERE id=?", c))


@unittest.skipUnless(KRYPTO, "cryptography fehlt")
class Vorlieben(unittest.TestCase):
    def setUp(self):
        db.neu_verbinden(":memory:")
        self.k = mock.patch.object(vorlieben, "SCHLUESSEL", os.path.join(tempfile.mkdtemp(), "v.key"))
        self.k.start()

    def tearDown(self):
        self.k.stop()

    def test_verschluesselt_und_nur_eigene(self):
        vorlieben.eintragen(S, "allergie", "Haselnüsse")
        vorlieben.eintragen(W, "mag_nicht", "Koriander")
        roh = db.alle("SELECT wert FROM vorlieben")
        self.assertFalse(any("nüsse" in r["wert"].lower() or "korian" in r["wert"].lower() for r in roh))
        self.assertEqual([e["wert"] for e in vorlieben.eigene(S)], ["Haselnüsse"])
        self.assertEqual(vorlieben.eigene(B), [])
        with self.assertRaises(ValueError):
            vorlieben.eintragen(S, "allergie", "x")

    def test_treffer(self):
        vorlieben.eintragen(S, "allergie", "Nüsse")
        t = vorlieben.trifft({"zutaten": ["100 g gehackte Walnüsse", "1 Apfel"]})
        self.assertEqual(t["allergie"], {S})
        self.assertEqual(vorlieben.trifft({"zutaten": ["1 Apfel"]})["allergie"], set())

    def test_ki_plan_laesst_allergie_weg(self):
        nuss = rezept("Nusskuchen", ["200 g Haselnüsse", "3 Eier"])
        rezept("Linsensuppe", ["250 g Linsen", "1 Zwiebel"])
        rezept("Kartoffelsuppe", ["1 kg Kartoffeln", "1 Zwiebel"])
        vorlieben.eintragen(W, "allergie", "Haselnuss")
        start = (plan.heute() + dt.timedelta(days=30)).isoformat()
        info = plan.ki_plan(B, start, 2)
        self.assertNotIn(nuss, [t["rezept_id"] for t in info["tage"]])
        u = plan.uebersicht(start, 2)
        self.assertTrue(all(not v.get("passt_nicht") for t in u["tage"] for v in t["vorschlaege"]))


if __name__ == "__main__":
    unittest.main()
