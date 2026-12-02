"""Bilder notfalls aufs NAS (1.12.0): Schreibort nach Modus, Suchen an beiden Orten, keine alte Fassung am anderen Ort."""
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts

import rezeptimport as ri  # noqa: E402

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
        self.p = mock.patch.object(ri, "BILDER", os.path.join(self.vm, "bilder"))
        self.p.start()
        os.makedirs(ri.BILDER)

    def tearDown(self):
        self.p.stop()

    def umgebung(self, modus, ab="1024"):
        return mock.patch.dict(os.environ, {"ESSEN_NAS": self.nas, "ESSEN_NAS_MODUS": modus, "ESSEN_NAS_AB_MB": ab})

    def test_immer_aufs_nas_und_wieder_zurueck(self):
        with self.umgebung("immer"):
            ri.bild_speichern(7, jpeg())
            self.assertTrue(os.path.exists(os.path.join(self.nas, "bilder", "7.jpg")))
            self.assertEqual(ri.bild_finden("7_klein.jpg"), os.path.join(self.nas, "bilder", "7_klein.jpg"))
        with self.umgebung("nie"):
            ri.bild_speichern(7, jpeg())                      # neue Fassung auf der VM, alte auf dem NAS weg
            self.assertEqual(ri.bild_finden("7.jpg"), os.path.join(ri.BILDER, "7.jpg"))
            self.assertFalse(os.path.exists(os.path.join(self.nas, "bilder", "7.jpg")))

    def test_wenn_voll(self):
        with self.umgebung("wenn_voll"), mock.patch.object(ri, "frei_mb", return_value=50):
            self.assertTrue(ri.nas_noetig())
            ri.schritt_bilder_speichern(9, [jpeg(), None])
            self.assertTrue(os.path.exists(os.path.join(self.nas, "bilder", "9_s0.jpg")))
        with self.umgebung("wenn_voll"), mock.patch.object(ri, "frei_mb", return_value=50000):
            self.assertFalse(ri.nas_noetig())

    def test_ohne_nas(self):
        with mock.patch.dict(os.environ, {"ESSEN_NAS": "", "ESSEN_NAS_MODUS": "immer"}):
            self.assertFalse(ri.nas_noetig())
            ri.bild_speichern(3, jpeg())
            self.assertTrue(os.path.exists(os.path.join(ri.BILDER, "3.jpg")))


if __name__ == "__main__":
    unittest.main()
