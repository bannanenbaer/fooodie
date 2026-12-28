# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Embedded PDF images without poppler (read._pdf_images_pure) – with the real pypdf, skipped when it is missing."""
import importlib.util
import io
import os
import shutil
import tempfile
import time
import unittest
from unittest import mock

import read

HAVE_PYPDF = importlib.util.find_spec("pypdf") is not None
try:
    from PIL import Image
except ImportError:          # Pillow missing: these tests are skipped
    Image = None


def _jpeg(w, h, colour):
    b = io.BytesIO()
    Image.new("RGB", (w, h), colour).save(b, "JPEG", quality=60)
    return b.getvalue()


def build_pdf(images, pages):
    """Minimal PDF. images: list of (w, h, JPEG bytes); pages: list per page of [(name, image index), ...]."""
    objs = {}
    n_img = len(images)
    first_img = 3
    first_page = first_img + n_img
    for i, (w, h, data) in enumerate(images):
        objs[first_img + i] = (b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB "
                               b"/BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n" % (w, h, len(data))
                               + data + b"\nendstream")
    kids = []
    for p, names in enumerate(pages):
        num = first_page + 2 * p
        content = b"q 100 0 0 100 0 0 cm /%s Do Q" % names[0][0].encode() if names else b""
        xo = b" ".join(b"/%s %d 0 R" % (nm.encode(), first_img + k) for nm, k in names)
        objs[num] = (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /XObject << %s >> >> "
                     b"/Contents %d 0 R >>" % (xo, num + 1))
        objs[num + 1] = b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream"
        kids.append(b"%d 0 R" % num)
    objs[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objs[2] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(kids), len(kids))
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = {}
    for k in sorted(objs):
        offsets[k] = out.tell()
        out.write(b"%d 0 obj\n" % k + objs[k] + b"\nendobj\n")
    xref = out.tell()
    size = max(objs) + 1
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % size)
    for k in range(1, size):
        out.write(b"%010d 00000 n \n" % offsets[k])
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (size, xref))
    return out.getvalue()


class _CountingImage:
    """Stand-in for PIL.Image that counts how many images are decoded."""

    def __init__(self):
        self.opened = 0

    def open(self, *a, **kw):
        self.opened += 1
        return Image.open(*a, **kw)


@unittest.skipUnless(HAVE_PYPDF and Image is not None, "pypdf and Pillow needed")
class PdfImagesPure(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="pdftest_")
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def _write(self, data):
        p = os.path.join(self.dir, "r.pdf")
        with open(p, "wb") as f:
            f.write(data)
        return p

    def _size(self, path):
        with Image.open(path) as im:
            return im.size

    def test_recipe_photo_is_found_after_logo_and_strip(self):
        images = [(120, 120, _jpeg(120, 120, "red")),          # logo: too small
                  (1200, 150, _jpeg(1200, 150, "blue")),        # narrow strip
                  (1200, 900, _jpeg(1200, 900, "green")),       # the recipe photo, only third on page 1
                  (400, 300, _jpeg(400, 300, "gray")),          # page 2: small photo
                  (800, 600, _jpeg(800, 600, "yellow"))]        # page 2: second photo, larger
        pdf = self._write(build_pdf(images, [[("Logo", 0), ("Strip", 1), ("Photo", 2)],
                                             [("Small", 3), ("Second", 4)]]))
        out = os.path.join(self.dir, "out")
        os.mkdir(out)
        best = read._pdf_images_pure(pdf, out, Image, best_only=True)
        self.assertIsNotNone(best)
        self.assertEqual(self._size(best), (1200, 900))
        per_page = read._pdf_images_pure(pdf, out, Image)
        self.assertEqual([self._size(p) for p in per_page], [(1200, 900), (800, 600)])

    def test_a_photo_that_was_not_taken_is_noticed_without_decoding_it(self):
        tiny = _jpeg(20, 20, "red")                             # what is stated counts, the data is not looked at
        for sizes, photo in (([(120, 120), (1200, 150)], False), ([(120, 120), (9000, 8000)], True)):
            with self.subTest(sizes=sizes), mock.patch.object(read, "ocr_available", return_value=False):
                pdf = self._write(build_pdf([(w, h, tiny) for w, h in sizes], [[], [("A", 0), ("B", 1)]]))
                self.assertIs(read.pdf_photo_left(pdf), photo)
        with mock.patch.object(read, "ocr_available", return_value=False):
            self.assertIs(read.pdf_photo_left(self._write(b"no PDF")), False)

    def test_crafted_pdf_with_3001_names_decodes_at_most_20(self):
        images = [(400, 300, _jpeg(400, 300, "green"))]
        names = [("I%d" % k, 0) for k in range(3001)]          # 3001 names, all pointing to the same picture
        pdf = self._write(build_pdf(images, [names]))
        out = os.path.join(self.dir, "out")
        os.mkdir(out)
        counting = _CountingImage()
        t = time.monotonic()
        res = read._pdf_images_pure(pdf, out, counting)
        self.assertLess(time.monotonic() - t, 5)
        self.assertLessEqual(counting.opened, 20)
        self.assertGreater(counting.opened, 0)
        self.assertEqual(len(res), 1)             # one page -> its largest image


if __name__ == "__main__":
    unittest.main()
