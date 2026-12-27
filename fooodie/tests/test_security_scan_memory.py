# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-19, memory: drawn print pages have a limit (F1, F38), pictures are decoded only as large
as the limits allow (F16, F19, F26), pypdf gets tighter limits (F12), JSON bodies cannot make millions of objects (F7)
and request headers are capped in bytes (F30)."""
import base64
import http.client
import http.server
import io
import os
import shutil
import socket
import sys
import tempfile
import types
import unittest
from unittest import mock

from PIL import Image

import read
import recipe_import
import recipe_print
from tests.test_http_api import LOCAL, A, Base


def _jpeg(size, mode="RGB"):
    b = io.BytesIO()
    Image.new(mode, size, "white" if mode != "CMYK" else (0, 0, 0, 0)).save(b, "JPEG")
    return b.getvalue()


def _png(size, mode="RGB"):
    b = io.BytesIO()
    Image.new(mode, size, "red" if mode == "RGB" else 1).save(b, "PNG")
    return b.getvalue()


class PrintPages(unittest.TestCase):
    """scan 2026-12-19 F1, F38: a text of thousands of line breaks drew thousands of A4 pages of 6.5 MB each."""

    def sheet(self, steps, ingredients=None, title="T"):
        return {"title": title, "meta": "4 servings", "ingredients": ingredients or [("item", "1 Ei")], "steps": steps,
                "source": "", "image": None,
                "marked": {"ingredients": [], "steps": [], "info": []}, "allergy_notes": []}

    def test_a_recipe_of_line_breaks_stops_at_the_page_limit(self):
        steps = ["a" + "\n x" * 20000 + "b"] * 3
        pages = recipe_print.pages(self.sheet(steps, [("item", "y\n z" * 5000)]), 40)
        self.assertEqual(len(pages), recipe_print.MAX_PAGES)
        self.assertEqual(len(recipe_print.pages(self.sheet(["a" + "\n x" * 20000]), 600)), 4)   # fewer at more dpi
        self.assertEqual(recipe_print._Pages(300).most, 11)                  # 4 bytes a pixel: 35 MB a page

    def test_the_pages_stay_in_their_memory_budget(self):
        for dpi in (150, 200, 300, 360):
            p = recipe_print._Pages(dpi)
            self.assertLessEqual(p.most * p.size[0] * p.size[1] * 4, recipe_print.PAGE_MEMORY)   # as Pillow keeps RGB
        self.assertEqual(recipe_print._Pages(150).most, recipe_print.MAX_PAGES)

    def test_a_title_past_the_limit_leaves_no_room_for_the_rest(self):
        s = self.sheet(["Kochen."], title="T" + "\n x" * 20000)
        s["image"] = _jpeg((800, 600))
        with mock.patch("runtime.traceback.print_exc") as printed:
            self.assertEqual(len(recipe_print.pages(s, 40)), recipe_print.MAX_PAGES)
        printed.assert_not_called()                                            # the picture left out is no error

    def test_a_real_recipe_is_not_cut(self):
        p = recipe_print._Pages(150)
        recipe_print._column(p, (0, p.top), p.left, 500, [("Schritt", 11, False, "#111111", 0, 0, 2, None)] * 20)
        self.assertFalse(p.cut)
        # long, not cut: the page count depends on the fonts of the system (7 on Windows, 9 on Linux), the cut flag does not
        images, cut = recipe_print._Pages.images, []
        with mock.patch.object(recipe_print._Pages, "images", autospec=True,
                               side_effect=lambda pages: cut.append(pages.cut) or images(pages)):
            n = len(recipe_print.pages(self.sheet(["Kochen und rühren. " * 30] * 30), 150))
        self.assertEqual(cut, [False])
        self.assertTrue(1 < n < recipe_print.MAX_PAGES)

    def test_empty_lines_count_once(self):
        p = recipe_print._Pages(50)
        font = recipe_print._font(10)
        self.assertEqual(p.wrap("a\n\n \n\t\n\nb", font, 500), ["a", "", "b"])
        self.assertEqual(p.wrap("a\n\nb\nc", font, 500), ["a", "", "b", "c"])

    def test_a_shopping_entry_is_one_short_paragraph(self):
        many = [("Milch\n" * 5000, "Notiz\n" * 5000)]
        self.assertEqual(len(recipe_print.list_pages("Einkauf", many, "01.01.2027", 50)), 1)
        items = [("x%d" % i, None) for i in range(5000)]
        self.assertEqual(len(recipe_print.list_pages("Einkauf", items, "", 40)), recipe_print.MAX_PAGES)


class StoredPictures(unittest.TestCase):
    """scan 2026-12-19 F26, F51: a picture file on the share was decoded at full size for the drawn sheet."""

    def test_print_pictures_go_through_the_import_limits(self):
        s = {"title": "T", "meta": "", "ingredients": [("item", "1 Ei")], "steps": ["Kochen."], "source": "",
             "image": _png((600, 600)), "step_images": [_png((600, 600))],
             "marked": {"ingredients": [], "steps": [], "info": []}, "allergy_notes": []}
        with mock.patch.object(read, "FULL_DECODE_PIXELS", 100_000):            # 360000 pixels: too many now
            pages = recipe_print.pages(s, 50)
        self.assertEqual(len(pages), 1)                                        # the sheet without its pictures
        with mock.patch.object(recipe_import, "image_small", wraps=recipe_import.image_small) as small:
            recipe_print.pages(s, 50)
        self.assertEqual(small.call_count, 2)                                  # main and step picture


class Pictures(unittest.TestCase):
    """scan 2026-12-19 F16, F19: draft() does not make a thin JPEG smaller; a PNG for OCR was decoded at 60 MP."""

    def test_a_thin_jpeg_is_refused(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        files = {}
        for name, size in (("thin", (30000, 120)), ("square", (3200, 3200)), ("wide", (12000, 300))):
            files[name] = os.path.join(d, name + ".jpg")
            with open(files[name], "wb") as f:
                f.write(_jpeg(size))
        with mock.patch.object(read, "FULL_DECODE_PIXELS", 20_000):          # 30000 x 120 / 8: still 56250 pixels
            self.assertRaisesRegex(ValueError, "too large", recipe_import.image_open, _jpeg((30000, 120)), 1600)
            self.assertRaisesRegex(ValueError, "too large", read.jpeg_b64, files["thin"])
        with mock.patch.object(read, "FULL_DECODE_PIXELS", 3_000_000):
            self.assertEqual(recipe_import.image_open(_jpeg((3200, 3200)), 1600).size, (1600, 1600))   # draft halves it
            self.assertTrue(read.jpeg_b64(files["square"]))

    def test_a_wide_photo_is_made_smaller_too(self):
        # review of #183: draft((size, size)) kept a 12000 x 300 panorama (3.6 MP) whole – now a quarter of each side
        with mock.patch.object(read, "FULL_DECODE_PIXELS", 3_000_000):
            self.assertEqual(recipe_import.image_open(_jpeg((12000, 300)), 1600).size, (3000, 75))
            d = tempfile.mkdtemp()
            self.addCleanup(shutil.rmtree, d, True)
            wide = os.path.join(d, "w.jpg")
            with open(wide, "wb") as f:
                f.write(_jpeg((12000, 300)))
            with Image.open(io.BytesIO(base64.b64decode(read.jpeg_b64(wide)))) as im:
                self.assertEqual(im.size, (1600, 40))
        # the shorter side is judged as sent: draft() does not shrink it below min_side
        self.assertIsNotNone(recipe_import.image_small(_jpeg((16000, 200)), 1600, min_side=120))
        self.assertIsNone(recipe_import.image_small(_jpeg((16000, 100)), 1600, min_side=120))
        self.assertEqual(read.draft_size(Image.new("L", (100, 50)), 1600, 120), (1600, 800))

    def test_ocr_decodes_only_gray_jpeg_large(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        out = os.path.join(d, "out.png")
        files = {}
        for name, data in (("p.png", _png((1000, 1000))), ("c.jpg", _jpeg((1000, 1000), "CMYK")),
                           ("g.jpg", _jpeg((1000, 1000)))):
            files[name] = os.path.join(d, name)
            with open(files[name], "wb") as f:
                f.write(data)
        with mock.patch.object(read, "FULL_DECODE_PIXELS", 500_000):
            self.assertRaisesRegex(ValueError, "too large", read._prepare, files["p.png"], out)
            self.assertRaisesRegex(ValueError, "too large", read._prepare, files["c.jpg"], out)
            read._prepare(files["g.jpg"], out)                                 # read as gray: one byte a pixel
        with Image.open(out) as im:
            self.assertEqual((im.mode, im.size), ("L", (1800, 1800)))

    def test_ocr_takes_large_scans_of_one_byte_a_pixel(self):
        # review of #183: a 1-bit scan (and a palette picture) is one byte a pixel as gray is – the gray limit holds
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        out = os.path.join(d, "out.png")
        for mode in ("1", "P"):
            src = os.path.join(d, mode + ".png")
            with open(src, "wb") as f:
                f.write(_png((1000, 1000), mode))
            with mock.patch.object(read, "FULL_DECODE_PIXELS", 500_000):
                read._prepare(src, out)
            with Image.open(out) as im:
                self.assertEqual((im.mode, im.size), ("L", (1800, 1800)))

    def test_ocr_still_turns_the_photo(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        src, out = os.path.join(d, "r.jpg"), os.path.join(d, "out.png")
        exif = Image.Exif()
        exif[0x0112] = 6                                                       # taken turned: shown upright
        Image.new("RGB", (1800, 900), "white").save(src, "JPEG", exif=exif)
        read._prepare(src, out)
        with Image.open(out) as im:
            self.assertEqual(im.size, (900, 1800))


class PypdfLimits(unittest.TestCase):
    """scan 2026-12-19 F12: pypdf runs inside Home Assistant with tighter limits than its own."""

    def test_the_pure_pdf_path_runs_under_the_limits(self):
        seen = []

        class Config:
            stream_parsing_work_maximum_count = 2_000_000
            page_tree_maximum_entries = 100_000

        class Apply:
            def __init__(self, **kw):
                seen.append(kw)

            def __enter__(self):
                seen.append("in")

            def __exit__(self, *a):
                seen.append("out")

        def reader(path):
            seen.append("read")
            return types.SimpleNamespace(pages=[types.SimpleNamespace(extract_text=lambda **_kw: "Zutaten " * 30)])
        pypdf = types.ModuleType("pypdf")
        pypdf.PdfReader = reader
        pypdf.apply_configuration = Apply
        pypdf.get_configuration = Config
        with mock.patch.dict(sys.modules, {"pypdf": pypdf}):
            text, images = read._pdf_text_pure("x.pdf")
        self.assertTrue(text.startswith("Zutaten") and images == [])
        # only the limits this pypdf knows, and the reading inside them
        self.assertEqual(seen, [{"stream_parsing_work_maximum_count": 500_000, "page_tree_maximum_entries": 5_000},
                                "in", "read", "out"])


class PypdfPages(unittest.TestCase):
    """review of #183: one page past the limits leaves out that page, not the whole PDF."""

    def test_a_page_past_the_limits_is_skipped(self):
        class LimitReachedError(Exception):
            pass

        def heavy(**_kw):
            raise LimitReachedError("stream_parsing_work_maximum_count")

        pages = [types.SimpleNamespace(extract_text=lambda **_kw: "Zutaten " * 30),
                 types.SimpleNamespace(extract_text=heavy),
                 types.SimpleNamespace(extract_text=lambda **_kw: None, get_contents=lambda: None)]
        pypdf = types.ModuleType("pypdf")
        pypdf.__path__ = []                                                    # a package: pypdf.errors can be imported
        pypdf.PdfReader = lambda path: types.SimpleNamespace(pages=pages)
        errors = types.ModuleType("pypdf.errors")
        errors.LimitReachedError = LimitReachedError
        with mock.patch.dict(sys.modules, {"pypdf": pypdf, "pypdf.errors": errors}), \
                mock.patch("runtime.traceback.print_exc") as printed:
            text, images = read._pdf_text_pure("x.pdf")
        self.assertEqual((text.strip(), images), (("Zutaten " * 30).strip(), []))
        printed.assert_not_called()
        other = types.SimpleNamespace(extract_text=lambda **_kw: (_ for _ in ()).throw(KeyError("broken")))
        with mock.patch.dict(sys.modules, {"pypdf": pypdf, "pypdf.errors": errors}):
            self.assertRaises(KeyError, read._page_text, other)               # other errors: as before


class JsonBodies(Base):
    """scan 2026-12-19 F7: "[{},{},...]" turned a 4 MB body into about 100 MB of objects before any check."""

    def test_a_body_of_millions_of_values_is_not_built(self):
        many = b'{"name": "view", "value": "list", "x": [' + b"{}," * (self.server.JSON_ITEMS + 1) + b"{}]}"
        code, res = self.ingress(A, "/api/remember", raw=many)
        self.assertEqual(code, 400, res)                                       # valid JSON, but never parsed
        self.assertEqual(self.server.json_items(b'{"a": [1, 2], "b": {}}'), 5)
        self.assertEqual(self.ingress(A, "/api/remember", {"name": "view", "value": "list"})[0], 200)

    def test_json_sent_as_text_is_counted_after_its_escapes(self):
        # "\u007b" and "\u002c" only turn into braces and commas inside the text: counted before the second parse
        inner = '{"name": "view", "value": "list", "x": [' + "{}," * (self.server.JSON_ITEMS + 1) + "{}]}"
        hidden = inner.replace("{", "\\u007b").replace("}", "\\u007d").replace(",", "\\u002c").replace('"', '\\"')
        raw = ('"' + hidden + '"').encode()
        self.assertLess(self.server.json_items(raw), 10)                         # nothing to see from outside
        self.assertEqual(self.ingress(A, "/api/remember", raw=raw)[0], 400)
        small = ('"' + '{"name": "view", "value": "list"}'.replace('"', '\\"') + '"').encode()
        self.assertEqual(self.ingress(A, "/api/remember", raw=small)[0], 200)   # text-wrapped JSON: as before

    def test_json_nested_too_deep_is_invalid(self):
        # review of #183: few values but nested deeper than the parser goes – 400, not a dropped connection
        deep = "[" * 100_000 + "]" * 100_000
        self.assertEqual(self.ingress(A, "/api/remember", raw=deep.encode())[0], 400)
        self.assertEqual(self.ingress(A, "/api/remember", raw=('"' + deep + '"').encode())[0], 400)


class HeaderBytes(Base):
    """scan 2026-12-19 F30: 100 header lines of 64 KB each stayed in memory per connection for 45 s."""

    def test_headers_past_the_byte_limit_are_refused(self):
        head = b"GET /api/status HTTP/1.1\r\nHost: 127.0.0.1\r\n"
        many = b"".join(b"X-%d: %s\r\n" % (i, b"a" * 8000) for i in range(10))
        with socket.create_connection((LOCAL, self.srv.server_address[1]), timeout=10) as s:
            s.sendall(head + many + b"\r\n")
            answer = s.recv(100)
        self.assertTrue(answer.startswith(b"HTTP/1.1 431"), answer[:80])
        with socket.create_connection((LOCAL, self.srv.server_address[1]), timeout=10) as s:    # a normal one still works
            s.sendall(head + b"X-A: " + b"a" * 8000 + b"\r\nConnection: close\r\n\r\n")
            got = s.recv(100)
        self.assertTrue(got.startswith(b"HTTP/1.1 200"), got)

    def send(self, data):
        # an answer is read until the server closes; a reset after it (bytes left unread there) ends the read
        got = b""
        with socket.create_connection((LOCAL, self.srv.server_address[1]), timeout=10) as s:
            s.sendall(data)
            try:
                while chunk := s.recv(4096):
                    got += chunk
            except ConnectionResetError:
                pass
        return got

    def test_http_0_9_is_refused(self):
        # review of #183: no version in the request line – nothing of it is run, the answer has a status line
        self.assertTrue(self.send(b"GET /api/status\r\n\r\n").startswith(b"HTTP/1.1 400"))

    def test_a_request_line_cut_at_the_limit_gets_431_with_a_status_line(self):
        # review of #183: Python 3.12 reads headers after an HTTP/0.9 line and answers the limit itself – it too has
        # a status line now. Exactly the limit is sent: all of it is read, so no reset can drop the answer (Windows)
        line = b"GET /api/status".ljust(self.server.HEADER_BYTES)
        self.assertTrue(self.send(line).startswith(b"HTTP/1.1 431"))

    def test_a_long_http_0_9_line_gets_431_on_every_python(self):
        # review of #183: Python 3.13+ returns an HTTP/0.9 line before any header read (headers = {}), so the limit's
        # own 431 never comes. That parser is simulated here (3.12 reads the headers and answers 431 itself)
        def early(handler):
            handler.command, handler.path, handler.request_version = "GET", "/api/status", "HTTP/0.9"
            handler.headers, handler.requestline = {}, "GET /api/status"
            handler.close_connection = True
            return True
        line = b"GET /api/status".ljust(self.server.HEADER_BYTES)              # all of it is read: no reset
        with mock.patch.object(http.server.BaseHTTPRequestHandler, "parse_request", early):
            self.assertTrue(self.send(line).startswith(b"HTTP/1.1 431"))
            self.assertTrue(self.send(b"GET /api/status\r\n").startswith(b"HTTP/1.1 400"))   # short: not too long

    def test_a_request_line_alone_cannot_pass_the_limit(self):
        reader = self.server._HeaderReader(io.BytesIO(b"a" * 100 + b"\r\n"), 10)
        self.assertEqual(reader.readline(), b"a" * 10)
        self.assertRaises(http.client.LineTooLong, reader.readline, 5)


if __name__ == "__main__":
    unittest.main()
