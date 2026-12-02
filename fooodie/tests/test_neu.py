"""Tests für Foto/PDF-Import (ohne Tesseract – alles nachgebildet)."""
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
import rezeptimport  # noqa: E402
import speicher as db  # noqa: E402

OCR = ("Gulasch Zutaten 500 g Rindergulasch 2 Zwiebeln 1 EL Paprikapulver 800 g Kartoffeln "
       "Zubereitung Fleisch anbraten, Zwiebeln dazu, schmoren lassen. Mit Kartoffeln servieren.")
ECHT = {"rezept_gefunden": True, "titel": "Gulasch", "portionen": 4,
        "zutaten": ["500 g Rindergulasch", "2 Zwiebeln", "1 EL Paprikapulver", "800 g Kartoffeln"],
        "schritte": ["Fleisch anbraten.", "Zwiebeln dazu und schmoren.", "Mit Kartoffeln servieren."]}


class FotoImport(unittest.TestCase):
    def setUp(self):
        self.ordner = tempfile.mkdtemp()
        self.foto = os.path.join(self.ordner, "00.jpg")
        open(self.foto, "wb").write(b"\xff\xd8\xff\xe0FOTO")

    def test_texterkennung_und_ki(self):
        with mock.patch("lesen.ocr_bild", return_value=OCR), mock.patch("lesen.ist_pdf", return_value=False), \
                mock.patch("ki.frage_json", return_value=(ECHT, "ollama")):
            r = rezeptimport.aus_dateien([self.foto])
        self.assertEqual((r["titel"], len(r["zutaten"])), ("Gulasch", 4))
        self.assertIn("Texterkennung", r["hinweis"])
        self.assertTrue(r["bild"].startswith(b"\xff\xd8"))

    def test_bildmodell_wenn_texterkennung_nicht_reicht(self):
        antworten = [({"rezept_gefunden": False}, "ollama"), (ECHT, "ollama")]
        with mock.patch("lesen.ocr_bild", return_value="unleserlich " * 30), mock.patch("lesen.ist_pdf", return_value=False), \
                mock.patch("lesen.jpeg_b64", return_value="QUJD"), mock.patch("ki.frage_json", side_effect=antworten) as k:
            r = rezeptimport.aus_dateien([self.foto])
        self.assertIn("Bildmodell", r["hinweis"])
        self.assertEqual(k.call_args_list[1].kwargs["bilder"], ["QUJD"])

    def test_kein_rezept(self):
        with mock.patch("lesen.ocr_bild", return_value="Einkaufszettel " * 20), mock.patch("lesen.ist_pdf", return_value=False), \
                mock.patch("lesen.jpeg_b64", return_value="QUJD"), \
                mock.patch("ki.frage_json", return_value=({"rezept_gefunden": False}, "ollama")):
            with self.assertRaises(RuntimeError):
                rezeptimport.aus_dateien([self.foto])


if __name__ == "__main__":
    unittest.main()
