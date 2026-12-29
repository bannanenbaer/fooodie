# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Embedded PDF images without poppler (read._pdf_images_pure) – with the real pypdf, skipped when it is missing."""
import contextlib
import importlib.util
import io
import os
import shutil
import tempfile
import time
import unittest
import zlib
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

    def _packed_pdf(self, dictionary: bytes, data: bytes, shown: bytes, times: int = 1) -> str:
        """A PDF with one page of text; it refers to `times` objects of this kind, each with this data, packed."""
        text, packed = b"BT /F0 9 Tf 5 5 Td (" + b"200 g flour and one egg. " * 20 + b") Tj ET", zlib.compress(data, 9)
        many = b" ".join(b"/F%d %d 0 R" % (i, 5 + 2 * i) for i in range(times))
        objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
                b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 9 9] /Contents 4 0 R /Resources << %s << %s >> >> >>"
                % (shown, many), b"<< /Length %d >>\nstream\n%s\nendstream" % (len(text), text)]
        for i in range(times):
            stream = b"/Filter /FlateDecode /Length %d >>\nstream\n%s\nendstream" % (len(packed), packed)
            objs += [b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /ToUnicode %d 0 R >>" % (6 + 2 * i),
                     b"<< " + stream] if shown == b"/Font" else [dictionary + stream, b"null"]
        out, places = b"%PDF-1.4\n", []
        for n, body in enumerate(objs, 1):
            places.append(len(out))
            out += b"%d 0 obj\n%s\nendobj\n" % (n, body)
        rows = b"".join(b"%010d 00000 n \n" % p for p in places)
        return self._write(out + b"xref\n0 %d\n0000000000 65535 f \n%strailer\n<< /Size %d /Root 1 0 R >>\n"
                           b"startxref\n%d\n%%%%EOF\n" % (len(objs) + 1, rows, len(objs) + 1, len(out)))

    def test_what_a_pdf_unpacks_to_is_limited_as_a_whole(self):
        from pypdf import PdfReader

        @read._pypdf_limited
        def unpacked(path):
            got, fonts = 0, PdfReader(path).pages[0]["/Resources"]["/Font"]
            with contextlib.suppress(read._pypdf_errors()[0]):
                for name in fonts:
                    got += len(fonts[name]["/ToUnicode"].get_data())
            return got
        for times, parts in ((2, 2), (30, 4)):                       # each font alone is far below every limit
            pdf = self._packed_pdf(b"", b"beginbfchar\n" + b" " * 1_000_000, b"/Font", times)
            with self.subTest(times), mock.patch.object(read, "PDF_UNPACKED", 5_000_000):
                self.assertEqual(unpacked(pdf), parts * 1_000_012)

    def test_damaged_data_unpacked_again_and_again_ends(self):
        from pypdf import PdfReader
        clock = iter(range(1000))
        pdf = self._packed_pdf(b"", b"beginbfchar\n", b"/Font", 40)

        @read._pypdf_limited
        def tried(path):
            fonts, count = PdfReader(path).pages[0]["/Resources"]["/Font"], 0
            with contextlib.suppress(read._pypdf_errors()[0]):
                for name in fonts:
                    fonts[name]["/ToUnicode"].get_data()
                    count += 1
            return count
        with mock.patch.object(read.time, "monotonic", side_effect=lambda: next(clock)):
            self.assertEqual(tried(pdf), read.UNPACK_SECONDS)         # each took a second

    def test_a_large_picture_is_taken_although_it_unpacks_to_more_than_the_limit_for_the_rest(self):
        picture = (b"<< /Type /XObject /Subtype /Image /Width 1200 /Height 900 "
                   b"/ColorSpace /DeviceRGB /BitsPerComponent 8 ")
        pdf = self._packed_pdf(picture, b"\x40\x80\xc0" * 1200 * 900, b"/XObject")
        with mock.patch.object(read, "PDF_UNPACKED", 1_000_000), \
                mock.patch.object(read, "ocr_available", return_value=False):
            best = read.pdf_image(pdf)
        self.addCleanup(os.remove, best)
        self.assertEqual(self._size(best), (1200, 900))

    def test_a_photo_that_was_not_taken_is_noticed_without_decoding_it(self):
        tiny = _jpeg(20, 20, "red")                             # what is stated counts, the data is not looked at
        for sizes, photo in (([(120, 120), (1200, 150)], False), ([(120, 120), (9000, 8000)], True)):
            with self.subTest(sizes=sizes), mock.patch.object(read, "ocr_available", return_value=False):
                pdf = self._write(build_pdf([(w, h, tiny) for w, h in sizes], [[], [("A", 0), ("B", 1)]]))
                self.assertIs(read.pdf_photo_left(pdf), photo)
        with mock.patch.object(read, "ocr_available", return_value=False):
            self.assertIs(read.pdf_photo_left(self._write(b"no PDF")), False)

    def _inline_pdf(self, picture: bytes, form: bool = False) -> str:
        """A page with this picture in its own content, or in that of a form shown twice."""
        content = b"q BI " + picture + b" ID abc EI Q"
        stream = b" /Length %d >>\nstream\n%s\nendstream" % (len(content), content)
        pdf = build_pdf([], [[]]).replace(b"<< /Length 0 >>\nstream\n\nendstream",
                                          b"<< /Type /XObject /Subtype /Form /BBox [0 0 9 9]" + stream)
        if form:
            pdf = pdf.replace(b"/XObject <<  >>", b"/XObject << /A 4 0 R /B 4 0 R >>").replace(b"/Contents 4 0 R", b"")
        return self._write(pdf)

    def test_a_photo_in_the_content_of_a_page_is_noticed(self):
        rgb = b"/CS /RGB /BPC 8"
        for picture, photo in ((b"/W 800 /H 600 " + rgb, True), (b"/Width 800 /Height 600 " + rgb, True),
                               (b"/W 80 /H 60 " + rgb, False), (b"/W 800 /H 600 /IM true", False),
                               (b"/W 800 /H 600 /IM false " + rgb, True), (b"/W 800 /H 600 /CS /G /BPC 1", False),
                               (b"/W 800 /H 600 /F /CCF", False),
                               (b"/L (/W 800 /H 600) /W 80 /H 60 " + rgb, False), (b"/W (", False)):
            for form in (False, True):
                with self.subTest(picture=picture, form=form), \
                        mock.patch.object(read, "ocr_available", return_value=False):
                    self.assertIs(read.pdf_photo_left(self._inline_pdf(picture, form)), photo)
        with mock.patch.object(read, "ocr_available", return_value=False), mock.patch.object(read, "INLINE_SECONDS", 0):
            self.assertIs(read.pdf_photo_left(self._inline_pdf(b"/W 800 /H 600 " + rgb)), False)

    def test_a_picture_that_says_it_is_no_mask_is_a_photo(self):
        pdf = build_pdf([(800, 600, _jpeg(20, 20, "red"))], [[("A", 0)]])
        for said, photo in ((b"false", True), (b"true", False)):
            with self.subTest(said), mock.patch.object(read, "ocr_available", return_value=False):
                path = self._write(pdf.replace(b"/BitsPerComponent 8", b"/ImageMask " + said))
                self.assertIs(read.pdf_photo_left(path), photo)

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
