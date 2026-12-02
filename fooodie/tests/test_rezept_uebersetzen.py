"""Rezept auf Wunsch übersetzen: Mengen bleiben, Zeilenzahl bleibt, sonst einmal nachfragen und dann Fehler."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "en")

import rezept_uebersetzen as RU  # noqa: E402

REZEPT = {"titel": "Chicken curry", "zutaten": ["## For the sauce", "500 g chicken", "1.5 tbsp curry powder", "salt"],
          "schritte": ["Fry the chicken for 5 minutes.", "Add curry and simmer at 180 °C for 20 minutes."]}
GUT = {"titel": "Curry de pollo", "zutaten": ["## Para la salsa", "500 g de pollo", "1,5 cucharadas de curry en polvo", "sal"],
       "schritte": ["Fríe el pollo 5 minutos.", "Añade el curry y cuece a 180 °C durante 20 minutos."]}


class Uebersetzen(unittest.TestCase):
    def test_gute_antwort(self):
        fragen = []
        x = RU.uebersetzen(REZEPT, "es", frage=lambda p: fragen.append(p) or GUT)
        self.assertEqual(x["titel"], "Curry de pollo")
        self.assertEqual(x["zutaten"][2], "1,5 cucharadas de curry en polvo")
        self.assertEqual(len(fragen), 1)
        self.assertIn("Spanish", fragen[0])

    def test_falsche_menge_wird_nachgefragt(self):
        schlecht = dict(GUT, zutaten=["## Para la salsa", "0,5 kg de pollo", "1,5 cucharadas de curry", "sal"])
        antworten = [schlecht, GUT]
        fragen = []
        x = RU.uebersetzen(REZEPT, "es", frage=lambda p: fragen.append(p) or antworten.pop(0))
        self.assertEqual(x["zutaten"][1], "500 g de pollo")
        self.assertIn("previous answer", fragen[1])

    def test_zweimal_falsch_gibt_fehler(self):
        kurz = dict(GUT, schritte=["Fríe y cuece."])
        with self.assertRaises(RU.Fehler):
            RU.uebersetzen(REZEPT, "es", frage=lambda p: kurz)

    def test_zwischenueberschrift_bleibt(self):
        ohne = dict(GUT, zutaten=["Para la salsa"] + GUT["zutaten"][1:])
        self.assertTrue(RU.pruefe(REZEPT, ohne))

    def test_unbekannte_sprache(self):
        with self.assertRaises(RU.Fehler):
            RU.uebersetzen(REZEPT, "xx", frage=lambda p: GUT)

    def test_ki_fehler(self):
        def kaputt(p):
            raise RuntimeError("offline")
        with self.assertRaises(RU.Fehler):
            RU.uebersetzen(REZEPT, "de", frage=kaputt)


if __name__ == "__main__":
    unittest.main()
