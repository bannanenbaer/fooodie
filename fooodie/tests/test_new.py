# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Tests for the photo/PDF import (without Tesseract – everything simulated)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["FOOODIE_VOTERS"] = "Alex Example,Sam Example,Kim Example"

import recipe_import  # noqa: E402
import db as db  # noqa: E402

OCR = ("Gulasch Zutaten 500 g Rindergulasch 2 Zwiebeln 1 EL Paprikapulver 800 g Kartoffeln "
       "Zubereitung Fleisch anbraten, Zwiebeln dazu, schmoren lassen. Mit Kartoffeln servieren.")
REAL = {"recipe_found": True, "title": "Gulasch", "servings": 4,
        "ingredients": ["500 g Rindergulasch", "2 Zwiebeln", "1 EL Paprikapulver", "800 g Kartoffeln"],
        "steps": ["Fleisch anbraten.", "Zwiebeln dazu und schmoren.", "Mit Kartoffeln servieren."]}


class PhotoImport(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.photo = os.path.join(self.folder, "00.jpg")
        open(self.photo, "wb").write(b"\xff\xd8\xff\xe0FOTO")

    def test_ocr_and_ai(self):
        with mock.patch("read.ocr_image", return_value=OCR), mock.patch("read.is_pdf", return_value=False), \
                mock.patch("ai.question_json", return_value=(REAL, "ollama")):
            r = recipe_import.off_files([self.photo])
        self.assertEqual((r["title"], len(r["ingredients"])), ("Gulasch", 4))
        self.assertIn("Texterkennung", r["hint"])
        self.assertTrue(r["image"].startswith(b"\xff\xd8"))

    def test_image_model_if_ocr_not_enough(self):
        answer = [({"recipe_found": False}, "ollama"), (REAL, "ollama")]
        with mock.patch("read.ocr_image", return_value="unleserlich " * 30), mock.patch("read.is_pdf", return_value=False), \
                mock.patch("read.jpeg_b64", return_value="QUJD"), mock.patch("ai.question_json", side_effect=answer) as k:
            r = recipe_import.off_files([self.photo])
        self.assertIn("Bildmodell", r["hint"])
        self.assertEqual(k.call_args_list[1].kwargs["images"], ["QUJD"])

    def test_none_recipe(self):
        with mock.patch("read.ocr_image", return_value="Einkaufszettel " * 20), mock.patch("read.is_pdf", return_value=False), \
                mock.patch("read.jpeg_b64", return_value="QUJD"), \
                mock.patch("ai.question_json", return_value=({"recipe_found": False}, "ollama")):
            with self.assertRaises(RuntimeError):
                recipe_import.off_files([self.photo])


if __name__ == "__main__":
    unittest.main()
