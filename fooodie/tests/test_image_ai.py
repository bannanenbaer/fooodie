# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""AI picture on request: description, order of the ways, switching off, daily limit."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import image_ai  # noqa: E402


class ImageAi(unittest.TestCase):
    def setUp(self):
        image_ai._counter.update(day="", n=0)

    def test_description(self):
        t = image_ai.description({"title": "Linsensuppe", "ingredients": ["## Suppe", "250 g Linsen", "1 Zwiebel, gewürfelt", "Salz", "2 EL Öl"]})
        self.assertIn('"Linsensuppe"', t)
        self.assertIn("Linsen, Zwiebel", t)
        self.assertNotIn("Salz", t)
        self.assertNotIn("##", t)

    def test_auto_falls_back(self):
        with mock.patch.dict(os.environ, {"AI_IMAGES": "auto"}), \
                mock.patch.object(image_ai, "_about_ha", side_effect=image_ai.Error("Kontingent erschöpft")), \
                mock.patch.object(image_ai, "_pollinations", return_value=b"image"):
            self.assertEqual(image_ai.generate({"title": "X"}), (b"image", "pollinations"))

    def test_only_ha_reports_reason(self):
        with mock.patch.dict(os.environ, {"AI_IMAGES": "home_assistant"}), \
                mock.patch.object(image_ai, "_about_ha", side_effect=image_ai.Error("Kontingent erschöpft")), \
                mock.patch.object(image_ai, "_pollinations") as p:
            with self.assertRaises(image_ai.Error) as e:
                image_ai.generate({"title": "X"})
            self.assertIn("Kontingent", str(e.exception))
            p.assert_not_called()

    def test_off_and_limit(self):
        with mock.patch.dict(os.environ, {"AI_IMAGES": "off"}):
            with self.assertRaises(image_ai.Error):
                image_ai.generate({"title": "X"})
        with mock.patch.dict(os.environ, {"AI_IMAGES": "pollinations"}), mock.patch.object(image_ai, "_pollinations", return_value=b"b"):
            for _ in range(image_ai.PRO_DAY):
                image_ai.generate({"title": "X"})
            with self.assertRaises(image_ai.Error):
                image_ai.generate({"title": "X"})


if __name__ == "__main__":
    unittest.main()
