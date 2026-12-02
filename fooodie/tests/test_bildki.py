"""KI-Bild per Klick: Beschreibung, Reihenfolge der Wege, Abschalten, Tagesgrenze."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import bildki  # noqa: E402


class BildKI(unittest.TestCase):
    def setUp(self):
        bildki._zaehler.update(tag="", n=0)

    def test_beschreibung(self):
        t = bildki.beschreibung({"titel": "Linsensuppe", "zutaten": ["## Suppe", "250 g Linsen", "1 Zwiebel, gewürfelt", "Salz", "2 EL Öl"]})
        self.assertIn('"Linsensuppe"', t)
        self.assertIn("Linsen, Zwiebel", t)
        self.assertNotIn("Salz", t)
        self.assertNotIn("##", t)

    def test_auto_faellt_zurueck(self):
        with mock.patch.dict(os.environ, {"KI_BILDER": "auto"}), \
                mock.patch.object(bildki, "_ueber_ha", side_effect=bildki.Fehler("Kontingent erschöpft")), \
                mock.patch.object(bildki, "_pollinations", return_value=b"bild"):
            self.assertEqual(bildki.erzeugen({"titel": "X"}), (b"bild", "pollinations"))

    def test_nur_ha_meldet_grund(self):
        with mock.patch.dict(os.environ, {"KI_BILDER": "home_assistant"}), \
                mock.patch.object(bildki, "_ueber_ha", side_effect=bildki.Fehler("Kontingent erschöpft")), \
                mock.patch.object(bildki, "_pollinations") as p:
            with self.assertRaises(bildki.Fehler) as e:
                bildki.erzeugen({"titel": "X"})
            self.assertIn("Kontingent", str(e.exception))
            p.assert_not_called()

    def test_aus_und_grenze(self):
        with mock.patch.dict(os.environ, {"KI_BILDER": "aus"}):
            with self.assertRaises(bildki.Fehler):
                bildki.erzeugen({"titel": "X"})
        with mock.patch.dict(os.environ, {"KI_BILDER": "pollinations"}), mock.patch.object(bildki, "_pollinations", return_value=b"b"):
            for _ in range(bildki.PRO_TAG):
                bildki.erzeugen({"titel": "X"})
            with self.assertRaises(bildki.Fehler):
                bildki.erzeugen({"titel": "X"})


if __name__ == "__main__":
    unittest.main()
