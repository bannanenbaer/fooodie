# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Pictures on the NAS if needed (1.12.0): where to write by mode, searching both places, no old version at the other place."""
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts

import recipe_import as ri  # noqa: E402

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None


def jpeg():
    b = io.BytesIO()
    Image.new("RGB", (640, 480), (200, 120, 40)).save(b, "JPEG")
    return b.getvalue()


@unittest.skipIf(Image is None, "Pillow fehlt")
class Nas(unittest.TestCase):
    def setUp(self):
        self.vm, self.nas = tempfile.mkdtemp(), tempfile.mkdtemp()
        self.p = mock.patch.object(ri, "IMAGES", os.path.join(self.vm, "images"))
        self.p.start()
        os.makedirs(ri.IMAGES)

    def tearDown(self):
        self.p.stop()

    def env(self, mode, since="1024"):
        return mock.patch.dict(os.environ, {"FOOODIE_NAS": self.nas, "FOOODIE_NAS_MODE": mode, "FOOODIE_NAS_FROM_MB": since})

    def test_always_onto_nas_and_again_back(self):
        with self.env("always"):
            ri.image_save(7, jpeg())
            self.assertTrue(os.path.exists(os.path.join(self.nas, "images", "7.jpg")))
            self.assertEqual(ri.image_find("7_small.jpg"), os.path.join(self.nas, "images", "7_small.jpg"))
        with self.env("never"):
            ri.image_save(7, jpeg())                      # new version on the VM, the old one on the NAS gone
            self.assertEqual(ri.image_find("7.jpg"), os.path.join(ri.IMAGES, "7.jpg"))
            self.assertFalse(os.path.exists(os.path.join(self.nas, "images", "7.jpg")))

    def test_if_full(self):
        with self.env("if_full"), mock.patch.object(ri, "free_mb", return_value=50):
            self.assertTrue(ri.nas_needed())
            ri.step_images_save(9, [jpeg(), None])
            self.assertTrue(os.path.exists(os.path.join(self.nas, "images", "9_s0.jpg")))
        with self.env("if_full"), mock.patch.object(ri, "free_mb", return_value=50000):
            self.assertFalse(ri.nas_needed())

    def test_without_nas(self):
        with mock.patch.dict(os.environ, {"FOOODIE_NAS": "", "FOOODIE_NAS_MODE": "always"}):
            self.assertFalse(ri.nas_needed())
            ri.image_save(3, jpeg())
            self.assertTrue(os.path.exists(os.path.join(ri.IMAGES, "3.jpg")))


if __name__ == "__main__":
    unittest.main()
