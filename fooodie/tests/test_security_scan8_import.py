# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-24, import: pictures, PDFs, pages and pasted texts from outside must not cost gigabytes of
memory or hours of time, and nothing of an import stays behind."""
import base64
import contextlib
import http.client
import io
import json
import os
import pathlib
import runpy
import shutil
import socket
import sys
import tempfile
import threading
import time
import tracemalloc
import types
import unittest
from unittest import mock

import api
import db as db
import ingredients
import net
import plan
import read
import recipe_import
import recipe_search
import recipe_text
from PIL import Image
from tests import test_recipe_import_browser as browser
from tests.test_recipe_import_browser import Base, FakePage, fake_playwright

A = "Alex Example"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASK = "/SMask"


def picture(size=(400, 300), kind="JPEG", **kw):
    b = io.BytesIO()
    Image.new("RGB", size, "red").save(b, kind, **kw)
    return b.getvalue()


def scans(data, more):
    """A progressive JPEG with its last scan repeated."""
    return data[:-2] + data[data.rindex(b"\xff\xda"):-2] * more + b"\xff\xd9"


class Folder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_s8_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def file(self, name, data):
        path = os.path.join(self.tmp, name)
        with open(path, "wb") as f:
            f.write(data)
        return path


class Pictures(Folder):
    """F12, F13, F15, F37, F46, F78"""

    def refused(self, data):
        path = self.file("p.jpg", data)
        self.assertRaisesRegex(ValueError, "too large", recipe_import.image_small, data, 1600)
        self.assertRaisesRegex(ValueError, "too large", read.jpeg_b64, path)
        self.assertRaisesRegex(ValueError, "too large", read._prepare, path, os.path.join(self.tmp, "o.png"))

    def test_thousands_of_scans_are_refused_at_once(self):
        start = time.thread_time()
        self.refused(scans(picture(progressive=True), 100_000))
        self.assertLess(time.thread_time() - start, 5)

    def test_an_ordinary_progressive_picture_is_read(self):
        for data in (picture(progressive=True), scans(picture(progressive=True), 20), picture((4000, 3000), progressive=True)):
            self.assertEqual(max(recipe_import.image_small(data, 400).size), 400)

    def test_a_large_progressive_picture_is_refused_for_its_coefficients(self):
        with mock.patch.object(read, "JPEG_COEFFICIENTS", 1_000_000):
            self.refused(picture((1000, 1000), progressive=True, subsampling=0))        # 6 MB of coefficients
            self.assertTrue(recipe_import.image_small(picture((1000, 1000), subsampling=0), 400))          # baseline: none
            self.assertTrue(recipe_import.image_small(picture((700, 400), progressive=True), 400))         # 0.84 MB (4:2:0)

    def test_large_progressive_photos_of_cameras_pass(self):
        def frame(width, height, sampling):                # only the header of a progressive picture, 4:4:4 or 4:2:0
            return b"\xff\xd8\xff\xc2\x00\x11\x08" + height.to_bytes(2, "big") + width.to_bytes(2, "big") \
                + bytes([3, 1, sampling, 0, 2, 0x11, 1, 3, 0x11, 1]) + b"\xff\xda\x00\x0c\x03" + bytes(40)
        read.jpeg_check(frame(6000, 4000, 0x11))           # 24 MP in full colour and 48 MP: 144 MB each
        read.jpeg_check(frame(8000, 6000, 0x22))
        self.assertRaises(ValueError, read.jpeg_check, frame(6400, 4000, 0x11))
        self.assertRaises(ValueError, read.jpeg_check, frame(8400, 6000, 0x22))

    def test_a_scan_with_only_some_colours_counts_like_progressive(self):
        data = bytearray(picture((1000, 1000), subsampling=0))
        at = data.index(b"\xff\xda") + 4
        self.assertEqual(data[at], 3)
        data[at] = 1                                       # not progressive, but one scan for each colour
        with mock.patch.object(read, "JPEG_COEFFICIENTS", 1_000_000):
            self.assertRaises(ValueError, read.jpeg_check, bytes(data))

    def test_a_phone_photo_of_50_megapixels_with_a_video_behind_it_is_read(self):
        data = picture((8160, 6144)) + b"\xff\xda\x00\x02" * 200_000
        self.assertEqual(recipe_import.image_small(data, 1600).size, (1600, 1205))
        self.assertTrue(read.jpeg_b64(self.file("phone.jpg", data)))

    def test_a_phone_photo_with_a_second_picture_is_as_large_as_a_jpeg_may_be(self):
        b = io.BytesIO()
        Image.new("RGB", (400, 300), "red").save(b, "MPO", save_all=True, append_images=[Image.new("RGB", (40, 30))])
        with mock.patch.object(read, "FULL_DECODE_PIXELS", 100_000):
            self.assertEqual(recipe_import.image_open(b.getvalue(), 200).format, "MPO")

    def test_the_marker_walk_is_quick_on_odd_data(self):
        start = time.thread_time()
        read.jpeg_check(b"\xff\xd8" + b"\xff" * 5_000_000 + b"\0")
        self.assertRaises(ValueError, read.jpeg_check, b"\xff\xd8" + b"\xff\x01" * 5_000_000)
        self.assertRaises(ValueError, read.jpeg_check, b"\xff\xd8" + b"\xff\xfe\x00\x02" * 5_000_000)
        read.jpeg_check(b"\xff\xd8\xff\xc0\x00")                     # cut off: the picture library says so
        read.jpeg_check(b"no picture")
        self.assertLess(time.thread_time() - start, 5)

    def test_only_the_usual_formats_are_opened(self):
        for kind in ("PNG", "WEBP", "GIF", "BMP"):
            with self.subTest(kind):
                self.assertTrue(recipe_import.image_small(picture(kind=kind), 400))
        for kind in ("TIFF", "ICO", "PPM", "TGA"):
            with self.subTest(kind):
                data = picture((200, 200), kind)
                self.assertRaises(OSError, recipe_import.image_small, data, 400)
                self.assertRaises(OSError, read.jpeg_b64, self.file("x", data))

    def test_what_the_picture_library_calls_a_bomb_is_too_large(self):
        with mock.patch.object(Image, "MAX_IMAGE_PIXELS", 1000):
            self.assertRaisesRegex(ValueError, "too large", read.open_picture, picture())

    def test_the_person_is_told(self):
        bad = self.file("bad.jpg", scans(picture(progressive=True), 200))
        with mock.patch.object(recipe_import, "report"):
            with mock.patch.object(read, "ocr_available", return_value=True):
                self.assertRaisesRegex(RuntimeError, "JPEG", recipe_import.off_files, [bad])
            with mock.patch.object(read, "ocr_available", return_value=False):
                self.assertRaisesRegex(RuntimeError, "JPEG", recipe_import.off_files, [bad])
            with mock.patch.object(read, "ocr_available", return_value=True), \
                    mock.patch.object(read, "ocr_image", side_effect=OSError(28, "no space left")):
                self.assertRaisesRegex(OSError, "no space", recipe_import.off_files, [bad])           # not the picture's fault

    def test_a_damaged_picture_is_unreadable_whatever_the_library_calls_it(self):
        # AVIF: RuntimeError or SyntaxError, when it is opened or only when it is decoded
        path, target = self.file("p.jpg", picture()), os.path.join(self.tmp, "o.png")
        for error in (RuntimeError("Failed to decode frame 0"), SyntaxError("BMFF parsing failed")):
            for where in ("PIL.Image.open", "PIL.JpegImagePlugin.JpegImageFile.load"):
                with self.subTest(error=error, where=where), mock.patch(where, side_effect=error):
                    self.assertRaisesRegex(OSError, "damaged", read.jpeg_b64, path)
                    self.assertRaisesRegex(OSError, "damaged", read._prepare, path, target)
        answer = {"recipe_found": True, "title": "Dal", "ingredients": ["200 g Linsen", "1 Zwiebel"], "steps": ["Kochen."]}
        good, decode, left = self.file("good.jpg", picture()), read.jpeg_b64, []

        def damaged(p):
            with mock.patch("PIL.Image.open", side_effect=RuntimeError("frame 0")) if p == path else contextlib.nullcontext():
                return decode(p)
        with mock.patch.object(recipe_import, "report"), mock.patch.object(read, "jpeg_b64", side_effect=damaged), \
                mock.patch.object(recipe_import.ai, "question_json", return_value=(answer, "x")):
            self.assertEqual(recipe_import.off_images_with_ai([good, path], left)[0]["title"], "Dal")
        self.assertEqual(left, [path])                                 # the good one is read, the other one named

    def test_broken_exif_data_costs_no_picture(self):
        from PIL import Image
        exif = Image.Exif()
        exif[0x0112], exif[0x010e] = 6, "text"
        good = exif.tobytes()
        for form in ("PNG", "WEBP", "JPEG"):
            for data, size in ((good, (300, 400)), (b"Exif\0\0XXXXXXXXXXXX", (400, 300)), (good[:12], (400, 300))):
                out = io.BytesIO()
                Image.new("RGB", (400, 300), "red").save(out, form, exif=data)
                path, target = self.file("p", out.getvalue()), os.path.join(self.tmp, "o.png")
                with self.subTest(form=form, data=data):
                    self.assertEqual(recipe_import.image_small(out.getvalue(), 1600).size, size)
                    with Image.open(io.BytesIO(base64.b64decode(read.jpeg_b64(path)))) as im:
                        self.assertEqual(im.size, size)
                    read._prepare(path, target)
                    with Image.open(target) as im:
                        self.assertEqual(im.width > im.height, size[0] > size[1])

    def test_every_orientation_is_turned_as_pillow_does(self):
        from PIL import Image, ImageOps
        im = Image.new("RGB", (4, 3), "white")
        im.putpixel((0, 0), (255, 0, 0))
        im.putpixel((1, 0), (0, 0, 255))
        for n in range(10):
            im.getexif()[0x0112] = n
            with self.subTest(orientation=n):
                turned = read.upright(im)
                self.assertEqual((turned.size, turned.tobytes()), (ImageOps.exif_transpose(im).size, ImageOps.exif_transpose(im).tobytes()))

    def test_a_damaged_picture_is_an_oserror_when_it_is_made_smaller(self):
        for size in (100, 1600):                                       # made smaller, and small enough as it is
            for where in ("PIL.Image.open", "PIL.JpegImagePlugin.JpegImageFile.load"):
                with self.subTest(size=size, where=where), mock.patch(where, side_effect=RuntimeError("YUV")):
                    self.assertRaisesRegex(OSError, "damaged", recipe_import.image_small, picture(), size)

    def test_a_picture_left_out_is_named_in_the_hint(self):
        good, bad = self.file("good.jpg", picture()), self.file("bad.jpg", scans(picture(progressive=True), 200))
        answer = {"recipe_found": True, "title": "Dal", "ingredients": ["200 g Linsen", "1 Zwiebel"], "steps": ["Kochen."]}
        hints = []
        for files in ([good, bad], [good]):
            with mock.patch.object(recipe_import, "report"), mock.patch.object(read, "ocr_available", return_value=False), \
                    mock.patch.object(recipe_import.ai, "question_json", return_value=(answer, "x")):
                hints.append(recipe_import.off_files(files)["hint"])
        self.assertTrue(hints[0].endswith(hints[1]) and len(hints[0]) > len(hints[1]))
        with mock.patch.object(recipe_import, "report"), mock.patch.object(recipe_import.ai, "question_json", return_value=(answer, "x")):
            self.assertEqual(recipe_import.off_images_with_ai([good, bad])[0]["title"], "Dal")


class Stream(dict):
    """A picture object of pypdf: its dictionary, and its data with the PDF's own filters undone (kept, as pypdf does)."""
    def __init__(self, size, raw=b"", **more):
        super().__init__({"/Width": size[0], "/Height": size[1], **{"/" + k: v for k, v in more.items()}})
        self.raw, self.decoded_self = raw, None

    def get_data(self):
        self.decoded_self = self.raw
        return self.raw


class Reference:
    def __init__(self, target):
        self.target = target

    def get_object(self):
        return self.target


class PdfPage(dict):
    def __init__(self, pictures, opened):
        super().__init__({"/Resources": {"/XObject": pictures}})
        page = self

        class Images:
            def keys(self):
                return list(pictures)

            def __getitem__(self, name):
                opened.append(name)
                return types.SimpleNamespace(data=page["/Resources"]["/XObject"][name].raw)
        self.images = Images()

    def get_contents(self):
        """Draws every picture it has."""
        drawn = b" ".join(b"q %s Do Q" % name.encode() for name in self["/Resources"]["/XObject"])
        return types.SimpleNamespace(get_data=lambda: drawn)


class PdfPictures(Folder):
    """F14, F21, F77"""

    def read(self, *pages, best_only=False):
        opened = []
        with mock.patch.dict(sys.modules, {"pypdf": types.SimpleNamespace(PdfReader=mock.Mock)}):
            found = read._pdf_images_pure(mock.Mock(pages=[PdfPage(p, opened) for p in pages]), self.tmp, Image, best_only)
        return found, opened

    def test_the_same_picture_is_decoded_once(self):
        same = Stream((400, 300), picture())
        found, opened = self.read(*[{"/I%d" % i: same for i in range(20)}] * 6)
        self.assertEqual((len(found), len(opened)), (1, 1))
        self.assertIsNone(same.decoded_self)                          # pypdf does not keep it either

    def test_a_picture_smaller_than_another_still_is_the_picture_of_its_own_page(self):
        large, small = Stream((800, 600), picture((800, 600))), Stream((400, 300), picture())
        found, opened = self.read({"/A": large, "/B": small}, {"/B": small})
        self.assertEqual((len(found), opened), (2, ["/A", "/B", "/B"]))
        best, _opened = self.read({"/A": large, "/B": small}, {"/B": small}, best_only=True)
        with Image.open(best) as im:
            self.assertEqual(im.size, (800, 600))

    def test_all_pictures_together_have_a_limit(self):
        with mock.patch.object(read, "PDF_PIXELS", 3 * 400 * 300):
            _found, opened = self.read({"/I%d" % i: Stream((400, 300), picture()) for i in range(9)})
        self.assertEqual(len(opened), 3)
        self.assertEqual(read.PDF_PIXELS, 6 * read.PDF_PIXEL)            # a full-page scan on every page still fits

    def test_a_picture_on_every_page_counts_once(self):
        shared, scan = Stream((400, 300), picture()), picture((800, 600))
        pages = [{"/Scan%d" % i: Stream((800, 600), scan), "/Logo": shared} for i in range(5)]
        with mock.patch.object(read, "PDF_PIXELS", 5 * 800 * 600 + 400 * 300):
            found, opened = self.read(*pages, {"/Logo": shared})         # on the last page it is the largest
        self.assertEqual((len(found), opened.count("/Logo")), (6, 2))

    def test_what_is_not_taken_is_not_kept_either(self):
        """pypdf holds what the check unpacked as long as the PDF is open: refused, past the budget or broken – all of it is let go."""
        tiff, late = Stream((400, 300), b"II*\0" + b"x" * 100), Stream((400, 300), picture())
        with mock.patch.object(read, "PDF_PIXELS", 0):
            self.assertEqual(self.read({"/A": tiff, "/B": late})[1], [])
        broken, mask = Stream((400, 300), picture()), Stream((400, 300))
        mask.get_data = mock.Mock(side_effect=ValueError("broken"))
        broken["/SMask"] = mask
        self.assertEqual(self.read({"/A": broken})[1], [])
        self.assertEqual([x.decoded_self for x in (tiff, late, broken)], [None] * 3)

    def test_soft_masks_count_and_have_none_of_their_own(self):
        gray = Stream((400, 300), b"\0" * 120_000)
        self.assertEqual(read._pdf_picture_cost(Stream((400, 300), SMask=Reference(gray))), 240_000)
        found, opened = self.read({"/A": Stream((400, 300), picture(), SMask=Reference(gray))})
        self.assertEqual((len(found), len(opened), gray.decoded_self), (1, 1, None))
        chain = Stream((400, 300), SMask=Stream((400, 300), SMask=gray))
        huge = Stream((400, 300), SMask=Stream((8000, 8000)))
        unknown = Stream((400, 300), SMask={})
        for x in (chain, huge, unknown, Stream((8000, 8000)), {}):
            self.assertIsNone(read._pdf_picture_cost(x))
        self.assertEqual(self.read({"/A": chain, "/B": huge}), ([], []))

    def test_the_data_is_looked_at_before_pypdf_decodes_it(self):
        bad = scans(picture(progressive=True), 200)
        with mock.patch("runtime.traceback.print_exc") as printed:
            self.assertEqual(self.read({"/A": Stream((400, 300), bad)}), ([], []))
        printed.assert_not_called()                                    # an expected refusal
        self.assertIsNone(read._pdf_picture_cost(Stream((400, 300), SMask=Stream((400, 300), bad))))
        tiff = picture(kind="TIFF")
        self.assertIsNone(read._pdf_picture_cost(Stream((400, 300), tiff, Filter="/LZWDecode")))
        self.assertEqual(read._pdf_picture_cost(Stream((400, 300), tiff, Filter=["/CCITTFaxDecode"])), 120_000)     # a fax page
        self.assertEqual(read._pdf_picture_cost(Stream((10, 10), b"\0" * 8_000_000)), 2_000_000)         # more than it says


class PdfText(Folder):
    """F22, F82"""

    def test_the_text_of_a_page_has_a_limit(self):
        def page(shown, text="Zutaten " * 30, in_a_form=False):
            def extract_text(visitor_operand_before):
                visitor_operand_before(b"q", None, None, None)
                visitor_operand_before(b"Tf", ["/F1", 12], None, None)
                with contextlib.suppress(RuntimeError) if in_a_form else contextlib.nullcontext():
                    visitor_operand_before(b"TJ", [[b"a" * shown, -20, "b"]], None, None)
                return text
            return types.SimpleNamespace(extract_text=extract_text)
        self.assertTrue(read._page_text(page(20_000)).startswith("Zutaten"))
        for bad in (page(200_000), page(200_000, in_a_form=True), page(10, "x" * (recipe_text.TEXT_LIMIT + 1))):
            self.assertRaisesRegex(RuntimeError, "200000", read._page_text, bad)

    def test_the_helper_programs_print_two_megabytes_at_most(self):
        run = [sys.executable, "-c", "print('x' * 3000000)"]
        with mock.patch("shutil.which", return_value=None):
            self.assertRaises(read.OutputTooLarge, read._run, run)
        with mock.patch.object(read, "ocr_available", return_value=True), \
                mock.patch.object(read, "_run", side_effect=read.OutputTooLarge("pdftotext")):
            self.assertRaisesRegex(RuntimeError, "200000", read.pdf_text, "x.pdf")

    def test_a_pdf_with_more_text_than_a_recipe_has_is_refused_not_cut(self):
        long, wide = "Zutaten " * 30_000, "Zutaten" + " " * 300_000 + "Zubereitung " * 20         # (only wide: its columns are far apart)
        with mock.patch.object(read, "ocr_available", return_value=True):
            with mock.patch.object(read, "_run", return_value=long.encode()):
                self.assertRaisesRegex(RuntimeError, "200000", read.pdf_text, "x.pdf")
            with mock.patch.object(read, "_run", return_value=wide.encode()):
                self.assertEqual(read.pdf_text("x.pdf"), (wide, []))
            made = []

            def run(command):                                  # a scan: pages without text, read as pictures
                if command[0] == "pdftoppm":
                    made.append(os.path.dirname(command[-1]))
                    with open(command[-1] + "-1.png", "wb"):
                        pass
                return b""
            with mock.patch.object(read, "_run", side_effect=run), mock.patch.object(read, "ocr_image", return_value=long):
                self.assertRaisesRegex(RuntimeError, "200000", read.pdf_text, "x.pdf")
            self.assertFalse(os.path.exists(made[0]))
        reader = types.SimpleNamespace(PdfReader=lambda _path: types.SimpleNamespace(pages=[None] * 6))       # no page has too much, all have
        with mock.patch.object(read, "ocr_available", return_value=False), mock.patch.dict(sys.modules, {"pypdf": reader}), \
                mock.patch.object(read, "_page_text", return_value="Zutaten " * 10_000):
            self.assertRaisesRegex(RuntimeError, "200000", read.pdf_text, "x.pdf")

    def test_a_page_that_is_only_a_picture_among_pages_with_text(self):
        """Its words were not read: said, but not for a blank page."""
        table = "page num type\n----\n   2 0 image 400 300\n"
        for name, printed, listed, whole in (
                ("picture", "%s\f \f", table, False), ("blank", "%s\f\f", "page num type\n----\n", True),
                ("a page number beside it", "%s\fSeite 2\f", table, False),
                ("picture elsewhere", "%s\f \f" + "x" * 120 + "\f", table.replace("2 0", "3 0"), True),
                ("text only", "%s\f", table, True),
                ("cannot be listed", "%s\f \f", RuntimeError("no list"), False)):
            answers = [(printed % ("Zutaten " * 30)).encode(), listed if isinstance(listed, Exception) else listed.encode()]
            with self.subTest(name), mock.patch.object(read, "ocr_available", return_value=True), \
                    mock.patch.object(read, "_run", side_effect=answers):
                self.assertIs(read.pdf_text("x.pdf")[0].whole, whole)

    def test_a_scanned_page_without_a_word(self):
        """Said, but not for the empty back of a sheet."""
        sheet = Image.new("L", (1700, 2400), 250)
        sheet.paste(60, (0, 0, 40, 2400))                          # the shadow at its edge
        words = sheet.copy()
        for i in range(6):
            words.paste(40, (600 + 60 * i, 1000, 610 + 60 * i, 1040))
        drawn = [sheet]

        def run(command):
            for n in (1, 2) if command[0] == "pdftoppm" else ():
                drawn[0].save("%s-%d.png" % (command[-1], n))
            return b""
        for second, drawn[0], whole in (("Kochen", words, True), (" ", words, False), (" ", sheet, True)):
            with mock.patch.object(read, "ocr_available", return_value=True), mock.patch.object(read, "_run", side_effect=run), \
                    mock.patch.object(read, "ocr_image", side_effect=["Zutaten", second]):
                text, pages = read.pdf_text("x.pdf")
            shutil.rmtree(os.path.dirname(pages[0]))
            self.assertIs(text.whole, whole)

    def pure(self, *pages):
        """Read without poppler. pages: (text, pictures) -> (whole, how many page pictures)"""
        made = [PdfPage(pictures, []) for _text, pictures in pages]
        reader = types.SimpleNamespace(PdfReader=lambda _path: types.SimpleNamespace(pages=made))
        with mock.patch.object(read, "ocr_available", return_value=False), mock.patch.dict(sys.modules, {"pypdf": reader}), \
                mock.patch.object(read, "_page_text", side_effect=[text for text, _pictures in pages]), \
                mock.patch.object(tempfile, "tempdir", self.tmp):
            text, images = read.pdf_text("x.pdf")
        return text.whole, len(images)

    def test_pages_not_read_in_home_assistant(self):
        good, text = {"/A": Stream((400, 300), picture())}, "Zutaten " * 30
        bad, scan = {"/A": Stream((400, 300), b"II*\0" + b"x" * 100)}, {"/A": Stream((800, 600), picture((800, 600)))}
        for name, pages, expected in (
                ("scan", [("", good), ("", {"/A": Stream((400, 300), picture())})], (True, 2)),
                ("a refused picture", [("", good), ("", bad)], (False, 1)),
                ("the same picture again", [("", good), ("", good)], (True, 1)),
                ("a blank page", [("", good), ("", {})], (True, 1)),
                ("a few words nobody gets", [("", good), ("Mit Nuss", {})], (False, 1)),
                ("a picture among text", [(text, {}), ("", good)], (False, 0)),
                ("a picture with a page number", [(text, {}), ("Seite 2", good)], (False, 0)),
                ("words beside the picture", [("50 g Nüsse", good)], (False, 1)),
                ("a refused scan and a logo", [("", {**good, "/B": Stream((9000, 9000))})], (False, 1)),
                ("a scan and a logo", [("", {**scan, "/L": Stream((400, 300), picture())})], (True, 1)),
                ("a scan in two halves", [("", {**scan, "/B": Stream((800, 590), picture((800, 590)))})], (False, 1)),
                ("a picture that does not say its size", [("", {**good, "/B": {}})], (False, 1)),
                ("more pictures than are looked at", [("", {"/%d" % i: good["/A"] for i in range(21)})], (False, 1)),
                ("a photo beside the text", [(text, good), ("", {})], (True, 0))):
            with self.subTest(name):
                self.assertEqual(self.pure(*pages), expected)

    def test_may_a_page_show_a_picture(self):
        def page(content):
            return types.SimpleNamespace(images={"/Logo": 1}, get_contents=lambda: content and types.SimpleNamespace(
                get_data=lambda: content))
        for content, shown in ((None, False), (b"BT (Do it) Tj ET", True), (b"q /Logo Do Q", True), (b"BI /W 1 ID x EI", True),
                               (b"BT (Dose) Tj ET", False)):                     # (in doubt yes)
            self.assertIs(read._has_picture(page(content)), shown, content)
        broken = types.SimpleNamespace(get_contents=mock.Mock(side_effect=RecursionError))
        with mock.patch("runtime.traceback.print_exc"), mock.patch.object(read, "_xobject", side_effect=RecursionError):
            self.assertTrue(read._has_picture(broken))
            self.assertFalse(read._wholly_given(broken, ["/A"], "/A"))

    def test_a_scanned_pdf_beside_one_with_text(self):
        """In Home Assistant nobody reads the scan when the text is enough: said."""
        scan, hints = os.path.join(self.tmp, "p.png"), []
        pathlib.Path(scan).write_bytes(picture(kind="PNG"))
        for ocr in (False, True):
            with mock.patch.object(read, "is_pdf", return_value=True), mock.patch.object(read, "pdf_image", return_value=None), \
                    mock.patch.object(read, "pdf_text", side_effect=[(read.PdfText("Dal"), []), (read.PdfText(""), [scan])]), \
                    mock.patch.object(read, "ocr_available", return_value=ocr), \
                    mock.patch.object(recipe_import, "_off_source", return_value=({"ingredients": []}, "")):
                hints.append("Teil des Rezepts" in recipe_import._off_files(["a.pdf", "b.pdf"], None, [])["hint"])
        self.assertEqual(hints, [True, False])

    def test_the_text_of_a_pdf_that_the_image_model_does_not_get(self):
        """A short PDF and a photo: only the photo goes to the image model, which is said."""
        photo = os.path.join(self.tmp, "photo.jpg")
        pathlib.Path(photo).write_bytes(picture())
        said = {}
        for name, answer in (("text", (read.PdfText("100 g Nüsse"), [])), ("scan", (read.PdfText(""), [photo]))):
            with mock.patch.object(read, "is_pdf", side_effect=lambda p: p == "x.pdf"), \
                    mock.patch.object(read, "pdf_text", return_value=answer), mock.patch.object(read, "pdf_image", return_value=None), \
                    mock.patch.object(read, "ocr_available", return_value=False), \
                    mock.patch.object(recipe_import, "_off_source", side_effect=RuntimeError("too short")), \
                    mock.patch.object(recipe_import, "off_images_with_ai", return_value=({"ingredients": []}, "AI")):
                said[name] = "PDF" in recipe_import._off_files(["x.pdf", photo], None, [])["hint"]
        self.assertEqual(said, {"text": True, "scan": False})

    def test_the_daily_limit_of_the_ai_is_no_error_in_the_log(self):
        db.reconnect(":memory:")
        jid = db.run("INSERT INTO imports (text,status) VALUES ('x','waiting')")
        with mock.patch.object(api, "_import_job", side_effect=recipe_import.AiEnough("enough for today")), \
                mock.patch("traceback.print_exc") as trace, mock.patch("builtins.print"):
            api._import_run(jid)
        trace.assert_not_called()
        self.assertEqual(db.one("SELECT error FROM imports WHERE id=?", jid)["error"], "enough for today")


class Drip:
    """A web server of one connection: it sends `first`, then `again` over and over until the other side hangs up."""
    def __init__(self, test, first, again=b"", times=10 ** 9, pause=0.0):
        srv = socket.create_server(("127.0.0.1", 0))
        test.addCleanup(srv.close)

        def serve():
            with contextlib.suppress(OSError):
                c, _addr = srv.accept()
                with c:
                    c.recv(65536)
                    c.sendall(first)
                    for _i in range(times):
                        c.sendall(again)
                        if pause:
                            time.sleep(pause)
        self.url = "http://recipe.example:%d/" % srv.getsockname()[1]
        self.thread = threading.Thread(target=serve, daemon=True)
        self.thread.start()


class Network(unittest.TestCase):
    """F23, F28, F38"""

    def test_a_dripping_chunk_size_ends_at_the_deadline(self):
        drip = Drip(self, b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n1;", b"x", pause=0.1)
        start = time.monotonic()
        with mock.patch.object(net, "resolve", return_value=["127.0.0.1"]), \
                self.assertRaises((OSError, http.client.HTTPException)):
            net.request(drip.url, deadline=1)
        self.assertLess(time.monotonic() - start, 20)
        drip.thread.join(20)
        self.assertFalse(drip.thread.is_alive())

    def test_the_deadline_also_counts_between_two_reads(self):
        clock = [0.0]

        def read1(_most):
            clock[0] += 1000
            return b"x"
        with mock.patch.object(net, "resolve", return_value=["192.0.2.1"]), mock.patch.object(net, "_FixedHTTP") as c, \
                mock.patch.object(net.threading, "Timer"), \
                mock.patch.object(net, "time", types.SimpleNamespace(monotonic=lambda: clock[0])):
            c.return_value.getresponse.return_value.length = None
            c.return_value.getresponse.return_value.read1.side_effect = read1
            self.assertRaisesRegex(TimeoutError, "too long", net.request, "http://a.example/")
        self.assertEqual(clock, [1000])                                # not read a second time

    def test_tiny_chunks_take_no_more_memory_than_their_content(self):
        n = 100_000
        drip = Drip(self, b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n" + b"2\r\nab\r\n" * n + b"0\r\n\r\n",
                    times=0)
        tracemalloc.start()
        self.addCleanup(tracemalloc.stop)
        with mock.patch.object(net, "resolve", return_value=["127.0.0.1"]):
            content = net.request(drip.url)[2]
            peak = tracemalloc.get_traced_memory()[1]
        self.assertEqual(content, b"ab" * n)
        self.assertLess(peak, 14 * 2 * n)              # the server's own copy (7 bytes a chunk) included; a list took 56 more

    def test_https_keeps_its_socket_for_the_watchdog(self):
        tls = mock.Mock()
        c = net._FixedHTTPS("a.example", "192.0.2.1")
        with mock.patch.object(net, "_open"), mock.patch.object(c._context, "wrap_socket", return_value=tls):
            c.connect()
        c.sock = None                                  # as http.client does once the headers are read
        net._cut(c)
        tls.shutdown.assert_called_once_with(socket.SHUT_RDWR)

    def test_the_end_address_has_its_scheme_in_small_letters(self):
        answers = [(301, [("Location", "HTTPS://b.example/Dal")], b""), (200, [], b"x")]
        with mock.patch.object(net, "request", side_effect=answers) as asked:
            self.assertEqual(net.fetch("http://a.example/")[2], "https://b.example/Dal")
        self.assertEqual(asked.call_args[0][0], "https://b.example/Dal")

    def test_an_address_that_cannot_be_read_is_internal(self):
        self.assertTrue(net.internal("http://a\u2100b/"))              # urlsplit raises ValueError, with all of it in its text

    def test_a_refused_address_ends_only_its_own_day(self):
        hits = [{"url": u, "title": "T", "stars": 5, "votes": 9} for u in ("bad", "good")]
        importer = mock.Mock(side_effect=[plan.Error("no link"), 7])
        with mock.patch.object(recipe_search, "best_for", side_effect=[*hits, None]), \
                mock.patch.object(recipe_search, "import_recipe", importer), mock.patch.object(recipe_search, "_wait", return_value=[]) as wait, \
                mock.patch.object(recipe_search.plan, "ai_plan") as planned, mock.patch.object(recipe_search.classify, "trigger"), \
                mock.patch("filters.trigger"), mock.patch.object(recipe_search, "report", None), mock.patch("runtime.traceback.print_exc"):
            recipe_search._expiry(A, "2026-12-24", 3, [{"date": "2026-12-2%d" % i} for i in (4, 5, 6)])
        self.assertEqual(wait.call_args[0][0], [7])
        planned.assert_called_once()


class Browser(Base):
    """F39: what the import browser prints is read in pieces."""

    def test_a_line_without_end_is_not_kept(self):
        patch, p = browser.SeparateProcess.popen(self, "")
        p.stdout, p.stderr = io.StringIO(json.dumps({"other": 1})), io.StringIO("x" * 1_000_000 + "\nlast words\n##5 no\n")
        with patch, mock.patch.object(recipe_import, "separated", return_value=True), mock.patch.object(recipe_import, "report"), \
                mock.patch("runtime.integration", return_value=False), mock.patch("builtins.print") as said, self.assertRaises(RuntimeError):
            recipe_import.page_load("https://www.example.org/dal")
        text = said.call_args[0][0]
        self.assertTrue(text.endswith("x\nlast words"))
        self.assertLess(len(text), 2 * recipe_import.LINE_READ)

    def test_a_value_error_is_one_short_answer(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(recipe_import, "page_load_direct", side_effect=ValueError("x" * 1_000_000)), \
                fake_playwright(FakePage())[0], mock.patch("sys.stdin", io.StringIO(json.dumps({"url": "u"}))), \
                mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
            runpy.run_path(os.path.join(HERE, "browser_run.py"))
        self.assertEqual(json.loads(out.getvalue()), {"error": "x" * 1000})
        self.assertEqual(err.getvalue(), "")


class Page(Base):
    """F39, F40, F47: a page's scripts can replace what limits its texts inside the page."""

    def test_an_address_resolved_by_the_page_is_checked(self):
        for step in ("http://" + "a" * 1_000_000, {"href": "x"}, None):
            page = mock.Mock(url="https://a.example/r")
            page.evaluate.return_value = step
            with self.subTest(str(step)[:20]), self.assertRaises(RuntimeError):
                recipe_import._settle(page, {"https://a.example/r": "/x"}, None)
            page.goto.assert_not_called()

    def test_the_limits_are_applied_again_outside_the_page(self):
        good = json.dumps({"@type": "Recipe", "name": "Dal", "recipeIngredient": ["1 g x"] * 5000,
                           "recipeInstructions": ["Kochen."] * 5000})
        page = FakePage(text="Rezept " * 200_000, blocks=[5, "[" + "1," * 2_000_000 + "1]", good])
        with fake_playwright(page)[0], mock.patch.object(net, "internal", return_value=False), \
                mock.patch.object(net, "fetch", side_effect=OSError), mock.patch.object(recipe_import, "report"):
            r = recipe_import.page_load_direct("https://www.example.org/dal")
        self.assertEqual(len(r["text"]), recipe_import.TEXTS_MAX)
        self.assertEqual([len(r["recipe"][k]) for k in ("ingredients", "steps", "step_image_urls")], [recipe_import.LINES_READ] * 3)
        self.assertGreaterEqual(recipe_import.TEXTS_MAX, 1_000_000)               # cut without a word: no real page is
        self.assertNotIn("document.body", recipe_import.PAGE_TEXT_JS)             # <img name="body"> would take its place
        self.assertEqual(recipe_import._texts("abc", 5, 5), [])
        self.assertEqual(recipe_import._texts(["abc", 1, "d", "e"], 3, 2), ["ab", "d"])


class Pasted(unittest.TestCase):
    """F2, F59, F64, F65, F68"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_s8_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        db.reconnect(":memory:")
        for p in (mock.patch.object(api, "UPLOADS", self.tmp), mock.patch.dict(os.environ, {"FOOODIE_VOTERS": A}),
                  mock.patch.object(api, "import_queue")):
            p.start()
            self.addCleanup(p.stop)

    def stored(self, jid):
        return db.one("SELECT * FROM imports WHERE id=?", jid)

    def test_a_text_too_long_is_refused_and_said(self):
        for text in ("a" * (recipe_text.TEXT_LIMIT + 1), '{"a": "' + "a" * recipe_text.DATA_LIMIT + '"}'):
            self.assertRaisesRegex(plan.Error, "Zeichen|characters", api.import_trigger, None, A, text=text)
        self.assertEqual(db.rows("SELECT id FROM imports"), [])
        self.assertTrue(api.import_trigger(None, A, text="a" * recipe_text.TEXT_LIMIT))
        self.assertTrue(api.import_trigger(None, A, text='{"a": "' + "a" * recipe_text.TEXT_LIMIT + '"}'))

    def test_half_an_emoji_does_not_stop_the_import(self):
        self.assertEqual(self.stored(api.import_trigger(None, A, text="Lecker \ud83d Dal"))["text"], "Lecker  Dal")
        self.assertRaises(plan.Error, api.import_trigger, None, A, text="@@DRAFT@@{}")

    def test_half_an_emoji_hides_no_marker(self):
        for text in ("\ud800@@FILES@@[]", " \udfff @@draft@@nojson", "@@\ud800FILES@@[]"):
            self.assertRaises(plan.Error, api.import_trigger, None, A, text=text)
        self.assertRaises(plan.Error, api.import_trigger, None, A, text="\ud800")
        self.assertEqual(db.rows("SELECT id FROM imports"), [])
        self.assertTrue(api.import_trigger(None, A, text="\ud800" + "a" * recipe_text.TEXT_LIMIT))

    def test_an_unreadable_draft_does_not_hide_the_import(self):
        jid = api.import_trigger(None, A, text="Kochen")
        db.run("UPDATE imports SET status='error', text=?", api.DRAFT + "nojson")
        answer = api.handle(api.Caller(safe_who=A), "GET", "/import/%d" % jid, {}, {})[1]
        self.assertEqual((answer["status"], "draft" in answer), ("error", False))

    def test_the_draft_keeps_all_of_a_long_text(self):
        lines = ["Zeile %d mit Haselnüssen" % i for i in range(7000)]
        lists = ["Dal", "Zutaten", "200 g Linsen", "Zubereitung"]
        for text, steps in ((lines, lines), (lists + lines, lines), (["a" * 150_000], ["a" * 60_000, "a" * 60_000, "a" * 30_000])):
            whole = "\n".join(text)
            self.assertGreater(len(whole), 2 * recipe_text.TEXT_MAX)
            jid = api.import_trigger(None, A, text=whole)
            db.run("UPDATE imports SET status='error'")
            for _again in range(2):                        # made, then kept
                kept = api._import_draft(jid)["steps"]
                self.assertLessEqual(len(kept), 150)                  # as many as a recipe stores
                self.assertEqual("".join(kept).replace(" / ", ""), "".join(steps))
        self.assertEqual(recipe_text.draft("\n".join(lists + lines))["ingredients"], ["200 g Linsen"])

    def test_no_files_stay_behind_without_an_import(self):
        files = [{"data": base64.b64encode(b"%PDF-1.4 x").decode()}]
        jid = api.import_trigger("https://a.example/\ud800", A, files=files)      # such an address is left out
        self.assertIsNone(self.stored(jid)["url"])
        kept = os.listdir(self.tmp)
        with mock.patch.object(api.db, "run", side_effect=OSError("disk full")):
            self.assertRaises(OSError, api.import_trigger, None, A, files=files)
            self.assertRaises(OSError, api.import_trigger, None, A, text="Dal")
        self.assertEqual(os.listdir(self.tmp), kept)

    def test_folders_no_import_knows_go(self):
        files = [{"data": base64.b64encode(b"%PDF-1.4 x").decode()}]
        api.import_trigger(None, A, files=files)
        [named] = os.listdir(self.tmp)
        for name in ("orphan", "fresh"):
            os.mkdir(os.path.join(self.tmp, name))
        for name in ("orphan", named):
            os.utime(os.path.join(self.tmp, name), (1000, 1000))
        api._uploads_cleanup()
        self.assertEqual(sorted(os.listdir(self.tmp)), sorted([named, "fresh"]))
        shutil.rmtree(self.tmp)
        api._orphans_remove()                                          # no uploads yet: nothing to do

    def test_the_text_goes_when_nobody_needs_it_any_more(self):
        ids = {}
        for name, status, ts in (("done", "done", time.time()), ("failed", "error", time.time()), ("old", "error", 1000),
                                 ("waiting", "waiting", 1000)):
            ids[name] = api.import_trigger(None, A, text="Dal")
            db.run("UPDATE imports SET status=?, ts=? WHERE id=?", status, ts, ids[name])
        api._uploads_cleanup()
        self.assertEqual({k: self.stored(i)["text"] for k, i in ids.items()},
                         {"done": None, "failed": "Dal", "old": None, "waiting": "Dal"})

    def test_the_draft_of_a_failed_text_is_made_once(self):
        def ask(jid):
            return api.handle(api.Caller(safe_who=A), "GET", "/import/%d" % jid, {}, {})[1]
        failed, data = api.import_trigger(None, A, text="Oma sagt:\nKochen"), api.import_trigger(None, A, text='{"a": 1}')
        self.assertNotIn("draft", ask(failed))
        db.run("UPDATE imports SET status='error'")
        with mock.patch.object(recipe_text, "draft", wraps=recipe_text.draft) as made:
            first = ask(failed)
            self.assertEqual(first["draft"]["steps"], ["Oma sagt:", "Kochen"])
            self.assertEqual(ask(failed), first)
        self.assertEqual(made.call_count, 1)
        self.assertNotIn("text", first)
        self.assertNotIn("draft", ask(data))

    def test_an_address_with_a_line_break_is_no_link(self):
        for bad in ("https://a.example/\nScan (kitchen): x", "https://a.example/\x1b[2J", "https://a.example/\u2028x", "https://a.example/" + "a" * 9000):
            self.assertRaises(plan.Error, api.import_trigger, bad, A)
        r = api.batch_import(["https://a.example/\nx", "https://a.example/dal"], A, report=False)
        self.assertEqual((r["imports"], r["error_count"]), (1, 1))
        self.assertTrue(api.import_trigger("https://a.example/Käse spätzle?x=1#y", A))

    def test_an_odd_picture_address_does_not_cost_the_recipe(self):
        url = "https://a.example/1.jpg"
        for image, expected in (({"url": True}, None), ({"url": {"@id": url}}, None), ({"url": [url]}, url), ({"url": {"url": url}}, url),
                                ({"url": 7, "contentUrl": url}, url), ([{"url": url}], url)):
            text = json.dumps({"@type": "Recipe", "name": "Dal", "recipeIngredient": ["200 g Linsen", "1 Zwiebel"], "image": image,
                               "recipeInstructions": [{"@type": "HowToStep", "text": "Kochen.", "image": image}]})
            with self.subTest(image=image), mock.patch.object(net, "fetch", return_value=(b"x" * 2000, "image/jpeg", "u")), \
                    mock.patch.object(recipe_import, "report"):
                self.assertEqual(recipe_import._image_url(image), expected)
                self.assertEqual(recipe_import.off_pasted(text, "https://a.example/dal")["title"], "Dal")

    def test_a_page_with_an_address_that_is_none_keeps_its_recipe(self):
        recipe = {"@type": "Recipe", "name": "Dal", "recipeIngredient": ["200 g Linsen", "1 Zwiebel"], "recipeInstructions": ["Kochen."]}
        for address in ("https://[bad/1.jpg", "//["):
            data = json.dumps(dict(recipe, image=address))
            for page in ('<script type="application/ld+json">%s</script>' % data,
                         '<meta property="og:image" content="%s"><script type="application/ld+json">%s</script>' % (address, json.dumps(recipe))):
                with self.subTest(page=page), mock.patch.object(net, "internal", return_value=False), \
                        mock.patch.object(net, "fetch", return_value=(page.encode(), "text/html", "https://a.example/dal")) as fetch, \
                        mock.patch.object(recipe_import, "report"):
                    r = recipe_import.page_load_plain("https://a.example/dal")
                    self.assertEqual((r["recipe"]["title"], r["image"], fetch.call_count), ("Dal", None, 1))

    def test_step_pictures_of_pasted_data_share_one_limit(self):
        text = json.dumps({"@type": "Recipe", "name": "Dal", "recipeIngredient": ["200 g Linsen", "1 Zwiebel"], "recipeInstructions": [
            {"@type": "HowToStep", "text": "Schritt %d kochen." % i, "image": "https://a.example/%d.jpg" % i} for i in range(20)]})
        with mock.patch.object(net, "fetch", return_value=(b"x" * 8_000_000, "image/jpeg", "u")) as fetch, \
                mock.patch.object(recipe_import, "report"):
            r = recipe_import.off_pasted(text, "https://a.example/dal")
        self.assertEqual(fetch.call_count, 4)                          # 32 MB, not 160
        self.assertEqual((len(r["step_images"]), sum(1 for x in r["step_images"] if x)), (20, 4))

    def test_the_address_of_the_page_goes_along_as_a_header_can_carry_it(self):
        for url, sent in (("https://a.example/Käse 日本?x=%C3%A4&y=1#teil", "https://a.example/K%C3%A4se%20%E6%97%A5%E6%9C%AC?x=%C3%A4&y=1"),
                          ("https://a.example/\ud800\r\nX: 1", "https://a.example/?%0D%0AX:%201"), ("https://a.example/dal", "https://a.example/dal")):
            self.assertEqual(recipe_import._referer(url), {"Referer": sent})
        self.assertEqual((recipe_import._referer(""), recipe_import._referer(None)), ({}, {}))
        with mock.patch.object(net, "fetch", return_value=(b"x" * 2000, "image/jpeg", "u")) as fetch:
            self.assertEqual(recipe_import._step_images_load(None, ["https://a.example/1.jpg"], "https://a.example/日本"), [b"x" * 2000])
        self.assertEqual(fetch.call_args[0][1], {"Referer": "https://a.example/%E6%97%A5%E6%9C%AC"})

    def test_a_photo_counts_once_for_the_day(self):
        photo = os.path.join(self.tmp, "a.jpg")
        with open(photo, "wb") as f:
            f.write(picture())
        with mock.patch.object(recipe_import, "AI_PER_DAY", 2), mock.patch.dict(recipe_import._ai_read, clear=True), \
                mock.patch.object(recipe_import, "report"), mock.patch.object(read, "ocr_available", return_value=True), \
                mock.patch.object(read, "ocr_image", side_effect=["x" * 200, "x", "x" * 200]), \
                mock.patch.object(recipe_import.ai, "question_json", side_effect=RuntimeError("no answer")) as asked:
            for calls in (2, 3):             # text and picture; too little text: only the picture
                self.assertRaisesRegex(RuntimeError, "no answer", recipe_import.off_files, [photo])
                self.assertEqual(asked.call_count, calls)
                self.assertEqual(list(recipe_import._ai_read.values()), [calls - 1])
            self.assertRaises(recipe_import.AiEnough, recipe_import.off_files, [photo])        # nor past it with the picture
        self.assertEqual(asked.call_count, 3)

    def test_without_an_answer_nothing_counts(self):
        gone = recipe_import.ai.NoAnswer("none reachable")
        with mock.patch.dict(recipe_import._ai_read, clear=True), mock.patch.object(recipe_import, "report"), \
                mock.patch.object(read, "jpeg_b64", return_value="x"), mock.patch.object(recipe_import.ai, "question_json", side_effect=gone) as asked:
            self.assertRaises(recipe_import.ai.NoAnswer, recipe_import.off_text_with_ai, "x" * 200)
            self.assertEqual(list(recipe_import._ai_read.values()), [0])
            asked.side_effect = lambda *a, **k: recipe_import._ai_read.clear() or (_ for _ in ()).throw(gone)      # midnight in between
            self.assertRaises(recipe_import.ai.NoAnswer, recipe_import.off_text_with_ai, "x" * 200)
            self.assertFalse(recipe_import._ai_read)
            # the text got no answer, the picture does: counted once
            photo = os.path.join(self.tmp, "a.jpg")
            with open(photo, "wb") as f:
                f.write(picture())
            asked.side_effect = [gone, ({"recipe_found": True, "title": "Dal", "ingredients": ["1 Zwiebel", "2 Eier", "Salz"], "steps": ["Kochen."]}, "x")]
            with mock.patch.object(read, "ocr_available", return_value=True), mock.patch.object(read, "ocr_image", return_value="x" * 200):
                self.assertEqual(recipe_import.off_files([photo])["title"], "Dal")
            self.assertEqual(list(recipe_import._ai_read.values()), [1])

    def test_the_hint_says_what_was_not_read(self):
        answer = {"recipe_found": True, "title": "Dal", "ingredients": ["1 Zwiebel", "2 Eier", "Salz"], "steps": ["Kochen."]}
        photo, pdf, part = os.path.join(self.tmp, "a.jpg"), os.path.join(self.tmp, "a.pdf"), "part of the recipe may be missing"
        with open(photo, "wb") as f:
            f.write(picture())
        with mock.patch.object(recipe_import, "report"), mock.patch.object(recipe_import.ai, "question_json", return_value=(answer, "x")), \
                mock.patch.object(recipe_import, "_usable"), mock.patch.object(recipe_import, "_", lambda t: t), \
                mock.patch.object(read, "ocr_available", return_value=False) as ocr, mock.patch.object(read, "pdf_image", return_value=None), \
                mock.patch.object(read, "is_pdf", side_effect=lambda p: p == pdf), mock.patch.object(read, "pdf_text") as text:
            text.return_value = ("wort " * 100, [])
            self.assertNotIn(part, recipe_import.off_files([pdf])["hint"])
            self.assertIn(part, recipe_import.off_files([pdf, photo])["hint"])                   # the photo was read by nobody
            text.return_value = ("wort " * 3000, [])
            self.assertIn("a part of the long text", recipe_import.off_files([pdf])["hint"])
            self.assertIn("a part of the long text", recipe_import.off_pasted("wort " * 3000)["hint"])
            self.assertNotIn(part, recipe_import._off_source(None, "wort " * 3000, None)[1])     # a page: its comments
            self.assertNotIn(part, recipe_import.off_files([photo] * 4)["hint"])
            self.assertIn(part, recipe_import.off_files([photo] * 5)["hint"])                    # four pictures go to the model
            self.assertTrue(ocr.called)

    def test_the_hint_says_what_was_left_out(self):
        """A long text laid out clearly, pages of a PDF after the sixth, a photo with nothing to read beside one that has the recipe."""
        answer = {"recipe_found": True, "title": "Dal", "ingredients": ["1 Zwiebel", "2 Eier", "Salz"], "steps": ["Kochen."]}
        pictures, pages = "Not all pictures", "Not all pages"
        photo, pdf = os.path.join(self.tmp, "a.jpg"), os.path.join(self.tmp, "a.pdf")
        for path, data in ((photo, picture()), (pdf, b"%PDF-")):
            with open(path, "wb") as f:
                f.write(data)
        clear = "Dal\nZutaten\n200 g Linsen\n1 Zwiebel\n2 Eier\nZubereitung\n" + "".join("%d. Schritt %s.\n" % (i, "gut kochen " * 60) for i in range(1, 99))
        self.assertGreater(len(clear), recipe_text.TEXT_MAX)
        self.assertTrue(recipe_text.read(clear))
        with mock.patch.object(recipe_import, "report"), mock.patch.object(recipe_import, "_usable"), mock.patch.object(recipe_import, "_", lambda t: t), \
                mock.patch.object(recipe_import.ai, "question_json", return_value=(answer, "x")) as asked, \
                mock.patch.object(read, "pdf_image", return_value=None), mock.patch.object(read, "ocr_available", return_value=True), \
                mock.patch.object(read, "ocr_image") as ocr, mock.patch.object(read, "_run") as run:
            self.assertIn("a part of the long text", recipe_import.off_pasted(clear)["hint"])
            self.assertIn("without AI", recipe_import.off_pasted(clear[:5000])["hint"])
            for n, left_out in ((6, False), (7, True)):
                run.return_value = ("Zutaten Linsen Zwiebel Eier Salz\f" * n).encode()
                self.assertEqual(pages in recipe_import.off_files([pdf])["hint"], left_out)
            self.assertNotIn("Erdnuss", read.pdf_text(pdf)[0])

            def scan(command, **_kw):                                # a scan of seven pages, and no text read from it
                if command[0] == "pdftoppm":
                    with open(command[-1] + "1.png", "wb") as f:
                        f.write(picture(kind="PNG"))
                return b"\f" * 7
            run.side_effect = scan
            ocr.return_value = ""
            self.assertIn(pages, recipe_import.off_files([pdf])["hint"])
            for words, left_out in (("Erdnuss dazu und alles gut mischen", False), (" \n", True)):
                ocr.side_effect = ["wort " * 100, words]
                self.assertEqual(pictures in recipe_import.off_files([photo, photo])["hint"], left_out)
            asked.side_effect = recipe_import.ai.Unusable("no recipe")
            self.assertRaisesRegex(RuntimeError, "No AI could read", recipe_import.off_pasted, clear)              # a draft keeps all of it

    def test_a_draft_is_saved_whole(self):
        lines = ["Schritt %d" % i for i in range(300)] + ["wort " * 9000, "x" * 30_000, "Erdnuesse"]
        steps = recipe_text.draft("\n".join(lines))["steps"]
        self.assertLessEqual(len(steps), 150)
        self.assertEqual(steps[:3], lines[:3])
        kept = " ".join(db.text_list(steps, 150, ingredients.STEP_MAX)).replace(" / ", " ")
        self.assertEqual(kept.replace(" ", ""), "".join(lines).replace(" ", ""))
        text = "Dal\nZutaten\n" + "\n".join(["200 g Linsen", "3 Eier " + "sehr " * 80, "1 Zwiebel"]) + "\nZubereitung\nKochen."
        d = recipe_text.draft(text)
        self.assertEqual((d["ingredients"], d["steps"][1:]), (["200 g Linsen", "1 Zwiebel"], ["Kochen."]))
        self.assertTrue(d["steps"][0].startswith("3 Eier sehr"))

    def test_the_ai_reads_so_many_recipes_a_day(self):
        with mock.patch.object(recipe_import, "AI_PER_DAY", 2), mock.patch.dict(recipe_import._ai_read, {"2026-01-01": 2}, clear=True), \
                mock.patch.object(recipe_import, "report"), mock.patch.object(read, "jpeg_b64", return_value="x"), \
                mock.patch.object(recipe_import.ai, "question_json", side_effect=RuntimeError("no answer")) as asked:
            for _i in range(2):
                self.assertRaisesRegex(RuntimeError, "no answer", recipe_import.off_text_with_ai, "x" * 200)
            self.assertRaisesRegex(RuntimeError, "2", recipe_import.off_text_with_ai, "x" * 200)
            self.assertRaisesRegex(RuntimeError, "2", recipe_import.off_images_with_ai, ["a.jpg"])
        self.assertEqual(asked.call_count, 2)


if __name__ == "__main__":
    unittest.main()
