# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-12, import limits: one deadline for a whole import (F11, F12), uploads that leave nothing
behind (F10), PDF pictures checked before decoding (F7), smaller pictures decoded in full (F31), short ingredient lines
for the catalogue (F38) and a bounded step mapping (F39)."""
import base64
import io
import os
import shutil
import ssl
import tempfile
import time
import unittest
from unittest import mock

import api
import ingredients
import net
import plan
import read
import recipe_import


class Deadlines(unittest.TestCase):
    def test_one_deadline_for_all_redirect_hops(self):
        hops = []

        def request(url, header, timeout, max_bytes, until=None):
            hops.append(until)
            return (302, [("Location", url + "x")], b"")
        with mock.patch.object(net, "request", side_effect=request), self.assertRaises(net.urllib.error.HTTPError):
            net.fetch("https://a.example/", timeout=20)
        self.assertEqual(len(hops), 6)
        self.assertEqual(len(set(hops)), 1)                                     # one end for all hops, never reset
        self.assertLessEqual(hops[0] - time.monotonic(), 60)

    def test_nothing_is_fetched_after_the_end_of_the_import(self):
        with mock.patch.object(net, "request") as req, self.assertRaises(TimeoutError):
            net.fetch("https://a.example/", until=time.monotonic() - 1)
        req.assert_not_called()
        with mock.patch.object(net, "request", return_value=(200, [], b"ok")) as req:
            net.fetch("https://a.example/", timeout=20, until=time.monotonic() + 5)
        self.assertLessEqual(req.call_args[1]["until"] - time.monotonic(), 5)
        self.assertLessEqual(req.call_args[0][2], 5)                          # the connection too, not 20 s
        with mock.patch.object(net, "resolve", return_value=["93.184.215.14"]), mock.patch.object(net, "_FixedHTTPS") as c, \
                self.assertRaises(TimeoutError):
            net.request("https://a.example/", until=time.monotonic() - 1)      # the name lookup used up the time
        c.assert_not_called()

    def test_the_next_checked_address_is_tried_when_one_does_not_answer(self):
        """A name with IPv6 and IPv4 on a system without IPv6: the IPv4 address is tried next (as the browser did)."""
        tried = []

        def connect(address, timeout):
            tried.append(address[0])
            if address[0].startswith("2001:"):
                raise OSError("network unreachable")
            return "sock"
        with mock.patch("socket.create_connection", side_effect=connect):
            self.assertEqual(net._open(["2001:db8::1", "93.184.215.14"], 443, 5), "sock")
            self.assertEqual(tried, ["2001:db8::1", "93.184.215.14"])
            self.assertEqual(net._open("93.184.215.14", 443, 5, time.monotonic() + 5), "sock")      # one address
            tried.clear()
            self.assertRaises(OSError, net._open, ["2001:db8::%d" % i for i in range(9)], 443, 5)
            self.assertEqual(len(tried), net.TRY_ADDRESSES)                     # not every address of a long list
            self.assertRaises(TimeoutError, net._open, ["2001:db8::1", "93.184.215.14"], 443, 5, time.monotonic() - 1)
        with mock.patch.object(net, "resolve", return_value=["2001:db8::1", "93.184.215.14"]), \
                mock.patch.object(net, "_FixedHTTPS") as c, mock.patch.object(net.threading, "Timer"):
            c.return_value.getresponse.return_value.read1.return_value = b""
            c.return_value.getresponse.return_value.status = 200
            net.request("https://a.example/")
        self.assertEqual(c.call_args[0][1], ["2001:db8::1", "93.184.215.14"])   # every checked address goes along

    def test_a_connection_that_came_about_after_the_deadline_is_not_used(self):
        late = net._FixedHTTP("a.example", ["93.184.215.14"], end=time.monotonic() - 1, port=80, timeout=5)
        with mock.patch.object(net, "_open", return_value=mock.Mock()), self.assertRaises(TimeoutError):
            late.connect()
        tls = net._FixedHTTPS("a.example", ["93.184.215.14"], end=time.monotonic() + 5, port=443, timeout=5)
        with mock.patch.object(net, "_open", return_value="raw"), mock.patch.object(tls, "_context") as ctx, \
                mock.patch("time.monotonic", side_effect=[0, 10 ** 9]), self.assertRaises(TimeoutError):
            tls._end = 5
            tls.connect()                                                     # the handshake ended after the deadline
        ctx.wrap_socket.return_value.do_handshake.assert_called_once_with()

    def test_the_watchdog_can_break_off_a_stalled_tls_handshake(self):
        c = net._FixedHTTPS("a.example", ["93.184.215.14"], end=time.monotonic() + 5, port=443, timeout=5)
        tls = mock.Mock()

        def handshake():
            self.assertIs(c.sock, tls)              # the watchdog sees the TLS socket while the handshake runs
            net._cut(c)
            raise ssl.SSLError("handshake broken off")
        tls.do_handshake.side_effect = handshake
        with mock.patch.object(net, "_open", return_value="raw"), mock.patch.object(c, "_context") as ctx:
            ctx.wrap_socket.return_value = tls
            self.assertRaises(ssl.SSLError, c.connect)
        self.assertEqual(ctx.wrap_socket.call_args[1], {"server_hostname": "a.example", "do_handshake_on_connect": False})
        tls.shutdown.assert_called_once()
        late = net._FixedHTTPS("a.example", ["93.184.215.14"], end=time.monotonic() - 1, port=443, timeout=5)
        with mock.patch.object(net, "_open", return_value="raw"), mock.patch.object(late, "_context") as ctx, \
                self.assertRaises(TimeoutError):
            late.connect()                          # no handshake once the time is up
        ctx.wrap_socket.return_value.do_handshake.assert_not_called()

    def test_a_gzip_answer_of_several_members_is_unpacked_whole(self):
        import gzip
        two = gzip.compress(b"<html>") + gzip.compress(b"<body>recipe</body></html>")
        self.assertEqual(recipe_import._plain_body([("Content-Encoding", "gzip")], two), b"<html><body>recipe</body></html>")
        big = gzip.compress(b"x") + gzip.compress(b"0" * 1000)
        self.assertRaises(ValueError, recipe_import._plain_body, [("Content-Encoding", "gzip")], big, limit=500)
        self.assertRaises(ValueError, recipe_import._plain_body, [("Content-Encoding", "gzip")], gzip.compress(b"x") + b"junk!")

    def test_gzip_zero_padding_is_allowed_and_many_members_are_not(self):
        import gzip
        g = [("Content-Encoding", "gzip")]
        padded = gzip.compress(b"<html>") + b"\0\0" + gzip.compress(b"</html>") + b"\0" * 3
        self.assertEqual(recipe_import._plain_body(g, padded), b"<html></html>")              # as gzip.decompress does
        self.assertRaises(ValueError, recipe_import._plain_body, g, b"\0\0" + gzip.compress(b"x"))     # padding first: broken
        self.assertEqual(recipe_import._plain_body(g, b""), b"")
        self.assertEqual(recipe_import._plain_body(g, gzip.compress(b"<html>" * 50)[:-8]), b"<html>" * 50)    # trailer cut off
        empty = gzip.compress(b"")
        self.assertEqual(recipe_import._plain_body(g, empty * recipe_import.GZIP_MEMBERS), b"")
        import zlib
        self.assertRaises(ValueError, recipe_import._plain_body, [("Content-Encoding", "deflate")],
                          zlib.compress(b"0" * 300_000), limit=1000)                         # deflate: limited too
        many = empty * 50_000                                       # small, but thousands of members: refused at once
        started = time.monotonic()
        self.assertRaises(ValueError, recipe_import._plain_body, g, many)
        self.assertLess(time.monotonic() - started, 1)
        big = gzip.compress(os.urandom(200_000))                    # spans several pieces of input
        self.assertEqual(len(recipe_import._plain_body(g, big)), 200_000)
        self.assertRaises(ValueError, recipe_import._plain_body, g, gzip.compress(b"0" * 300_000), limit=1000)

    def test_the_import_hands_its_end_to_every_fetch(self):
        page = ('<script type="application/ld+json">{"@type": "Recipe", "name": "Dal", "image": "https://a.example/p.jpg", '
                '"recipeIngredient": ["200 g Linsen", "1 Zwiebel"], "recipeInstructions": [{"@type": "HowToStep", '
                '"text": "Kochen.", "image": "https://a.example/s1.jpg"}]}</script>')
        ends = []

        def fetch(url, header=None, timeout=20, max_bytes=0, until=None):
            ends.append(until)
            return (page.encode(), "text/html", url) if url.endswith("/dal") else (b"x" * 2000, "image/jpeg", url)
        with mock.patch("net.fetch", side_effect=fetch), mock.patch("net.internal", return_value=False), \
                mock.patch.object(recipe_import, "report"):
            recipe_import.page_load_plain("https://a.example/dal")
        self.assertGreaterEqual(len(ends), 3)                                  # page, step picture, picture
        self.assertEqual(len(set(ends)), 1)                                    # all under the same end (F11)
        self.assertLessEqual(ends[0] - time.monotonic(), recipe_import.IMPORT_TIME)
        ends.clear()
        text = ('{"@type": "Recipe", "name": "Dal", "image": "https://a.example/p.jpg", "recipeIngredient": ["200 g Linsen", '
                '"1 Zwiebel"], "recipeInstructions": [{"@type": "HowToStep", "text": "Kochen.", "image": "https://a.example/s1.jpg"}]}')
        with mock.patch("net.fetch", side_effect=fetch), mock.patch.object(recipe_import, "report"):
            recipe_import.off_pasted(text, "https://a.example/dal")
        self.assertEqual(len(ends), 2)
        self.assertEqual(len(set(ends)), 1)                                    # the bookmarklet's pictures too (F12)


class Uploads(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fooodie_up_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        p = mock.patch.object(api, "UPLOADS", self.tmp)
        p.start()
        self.addCleanup(p.stop)

    def test_a_rejected_upload_leaves_no_files(self):
        good = {"data": base64.b64encode(b"%PDF-1.4 x").decode()}
        for bad in ({"data": ""}, {"data": "abc"}, "not a dict", {"data": base64.b64encode(b"x" * (api.MAX_FILE + 1)).decode()}):
            with self.subTest(str(bad)[:20]), self.assertRaises(plan.Error):
                api.files_save([good, good, bad])
        self.assertEqual(os.listdir(self.tmp), [])                             # nothing written for them (F10)
        with mock.patch("pathlib.Path.write_bytes", side_effect=[None, OSError("disk full")]), self.assertRaises(OSError):
            api.files_save([good, good])
        self.assertEqual(os.listdir(self.tmp), [])                             # a write that fails takes its folder along
        with mock.patch("time.time", return_value=1000.0):
            [kept] = api.files_save([good])
            with mock.patch("pathlib.Path.write_bytes", side_effect=OSError("disk full")), self.assertRaises(OSError):
                api.files_save([good])                                         # same second, same thread
        self.assertTrue(os.path.isfile(kept))                                  # the earlier upload stays


class Pictures(unittest.TestCase):
    def test_a_pdf_picture_too_large_by_its_dictionary_is_not_decoded(self):
        opened = []

        class Images(dict):
            def __getitem__(self, k):
                opened.append(k)
                raise AssertionError("decoded")

        class Page:
            images = Images({"/Im1": None})

            def __getitem__(self, k):
                return {"/XObject": {"/Im1": {"/Width": 10000, "/Height": 5000}}}

            def get_contents(self):
                return None
        self.assertEqual(read._xobject_pixels(Page(), "/Im1"), 50_000_000)
        self.assertIsNone(read._xobject_pixels(Page(), "/Fm1/Im2"))           # not stated: never decoded
        form = {"/Resources": {"/XObject": {"/Fm1": {"/Resources": {"/XObject": {"/Im2": {"/Width": 7000, "/Height": 7000}}}}}}}
        self.assertEqual(read._xobject_pixels(form, ("/Fm1", "/Im2")), 49_000_000)       # a picture inside a form
        self.assertEqual(read._xobject_pixels(form, "/Fm1/Im2"), 49_000_000)
        slash = {"/Resources": {"/XObject": {"/Photo/Main": {"/Width": 800, "/Height": 600}}}}
        self.assertEqual(read._xobject_pixels(slash, "/Photo/Main"), 480_000)           # one name with a slash (/Photo#2FMain)
        reader = mock.Mock(pages=[Page()])
        with mock.patch.dict("sys.modules", {"pypdf": mock.Mock(PdfReader=mock.Mock)}):
            self.assertEqual(read._pdf_images_pure(reader, tempfile.gettempdir(), None), [])    # skipped, never decoded
            # a stated size that cannot be read (pypdf: PdfReadError) skips that picture only, not the whole PDF
            with mock.patch.object(read, "_xobject_pixels", side_effect=[RuntimeError("broken /Width"), None]) as sized, \
                    mock.patch("sys.stderr"):
                self.assertEqual(read._pdf_images_pure(mock.Mock(pages=[Page(), Page()]), tempfile.gettempdir(), None), [])
            self.assertEqual(sized.call_count, 2)                                   # the next page was still looked at
        self.assertEqual(opened, [])                                           # no picture was ever opened (caught or not)

    def test_a_page_whose_own_pictures_state_too_many_pixels_is_skipped_before_pypdf_builds_them(self):
        def page(data):
            p = mock.Mock(get_contents=mock.Mock(return_value=mock.Mock(get_data=mock.Mock(return_value=data))))
            p.images = mock.Mock()
            return p
        self.assertEqual(read._inline_pixels(page(b"q BI /W 10 /H 20 /BPC 8 ID x EI Q BI /Height 5 /Width 4 ID y EI")), 220)
        self.assertEqual(read._inline_pixels(page(b"BI /W 10 ID x EI")), float("inf"))         # no height: unlimited
        self.assertEqual(read._inline_pixels(page(b"BI /W 1 /H 1 /Width 5000 /H 5000 ID x EI")), float("inf"))   # twice
        self.assertEqual(read._inline_pixels(page(b"BI /W 1 /H 1 /#57 9000 ID x EI")), float("inf"))           # escaped name
        self.assertEqual(read._inline_pixels(page(b"BI /W 1 /H 1 /X%c\n ID x EI")), float("inf"))             # a comment
        self.assertEqual(read._inline_pixels(page(b"BI /W 10 /H 10")), float("inf"))           # no ID: no dictionary
        self.assertEqual(read._inline_pixels(page(b"BI /W 1 /H 1 ID x EI " * 30), 20), 21)      # stops after stop + 1
        self.assertEqual(read._inline_pixels(mock.Mock(get_contents=mock.Mock(return_value=None))), 0)
        big = page(b"BI /W 8000 /H 8000 /BPC 8 /CS /G ID x EI")                                # 64 MP in one picture
        with mock.patch.dict("sys.modules", {"pypdf": mock.Mock(PdfReader=mock.Mock)}):
            self.assertEqual(read._pdf_images_pure(mock.Mock(pages=[big]), tempfile.gettempdir(), None), [])
        big.images.keys.assert_not_called()

    def test_a_one_bit_scan_keeps_its_thin_lines_when_shrunk(self):
        from PIL import Image
        path = os.path.join(tempfile.mkdtemp(), "scan.png")
        self.addCleanup(shutil.rmtree, os.path.dirname(path), True)
        im = Image.new("1", (3200, 1600), 1)
        for x in range(3200):
            im.putpixel((x, 800), 0)                                          # one black row, one pixel high
        im.save(path)
        with Image.open(io.BytesIO(base64.b64decode(read.jpeg_b64(path)))) as out:
            self.assertLess(out.convert("L").getextrema()[0], 230)            # still visible as a gray line

    def test_a_picture_too_large_for_the_model_is_skipped_not_the_whole_import(self):
        with mock.patch.object(read, "jpeg_b64", side_effect=[ValueError("image too large"), "b64"]), \
                mock.patch.object(recipe_import.ai, "question_json", return_value=({"recipe_found": False}, "x")) as q, \
                mock.patch.object(recipe_import, "report"), self.assertRaises(RuntimeError):
            recipe_import.off_images_with_ai(["big.png", "small.jpg"])
        self.assertEqual(q.call_args[1]["images"], ["b64"])                   # the other picture was still read
        with mock.patch.object(read, "jpeg_b64", side_effect=OSError("unreadable")), \
                mock.patch.object(recipe_import.ai, "question_json") as q, mock.patch.object(recipe_import, "report"), \
                self.assertRaises(RuntimeError):
            recipe_import.off_images_with_ai(["broken.png"])
        q.assert_not_called()                                                 # nothing left to ask about

    def test_a_page_with_many_inline_pictures_is_skipped_before_pypdf_builds_them(self):
        class Page:
            def __init__(self, n):
                self.n = n
                self.images = mock.Mock()

            def get_contents(self):
                return mock.Mock(get_data=mock.Mock(return_value=b"q BI /W 1 /H 1 ID x EI Q\n" * self.n + b"/BIG Do"))
        self.assertEqual(read._inline_pictures(Page(3)), 3)                    # “/BIG” is no picture
        self.assertEqual(read._inline_pictures(Page(500), 20), 21)            # counting stops once the answer is clear
        many = Page(21)
        with mock.patch.dict("sys.modules", {"pypdf": mock.Mock(PdfReader=mock.Mock)}):
            self.assertEqual(read._pdf_images_pure(mock.Mock(pages=[many]), tempfile.gettempdir(), None), [])
        many.images.keys.assert_not_called()                                   # pypdf never built the pictures

    def test_every_bi_operator_counts_so_the_count_cannot_be_led_astray(self):
        def page(data):
            return mock.Mock(get_contents=mock.Mock(return_value=mock.Mock(get_data=mock.Mock(return_value=data))))
        # a fake end of picture data followed by a comment once hid the real pictures from a careful scanner
        tricky = b"BI /W 1 /H 1 /BPC 8 /CS /G ID \xff EI \xff\x01% x EI Q " + b"BI /W 1 ID x EI Q " * 21
        self.assertEqual(read._inline_pictures(page(tricky), 20), 21)
        self.assertEqual(read._inline_pictures(page(b"% BI\n(BI)<</BI 1>>[BI]")), 4)     # comment, string, name, array: all counted
        self.assertEqual(read._inline_pictures(page(b"/BIG BIX xBI")), 0)                    # part of a word: no operator
        self.assertEqual(read._inline_pictures(mock.Mock(get_contents=mock.Mock(return_value=None))), 0)
        self.assertEqual(read._inline_pictures(object()), 0)                                   # no content stream at all

    def test_a_picture_inside_the_page_content_is_still_read(self):
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (800, 600), "red").save(buf, "PNG")

        class Page(dict):                              # pypdf's inline picture: no /XObject entry
            images = {"~0~": mock.Mock(data=buf.getvalue())}
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        with mock.patch.dict("sys.modules", {"pypdf": mock.Mock(PdfReader=mock.Mock)}):
            self.assertEqual(len(read._pdf_images_pure(mock.Mock(pages=[Page()]), d, Image)), 1)

    def test_a_large_png_is_refused_before_it_is_decoded(self):
        from PIL import Image
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, "big.png")
        Image.new("1", (5000, 4500)).save(p)                                   # 22.5 MP, a few KB as a file
        with self.assertRaises(ValueError):
            read.jpeg_b64(p)                                                    # F31: PNG decodes in full
        q = os.path.join(d, "ok.png")
        Image.new("RGB", (2000, 1000), "red").save(q)
        self.assertTrue(base64.b64decode(read.jpeg_b64(q)).startswith(b"\xff\xd8"))


class Ingredients(unittest.TestCase):
    def test_long_lines_are_cut_before_the_catalogue(self):
        start = time.monotonic()
        lines = ["1 " + "a" * 199_990 + "e", "x Ab"] * 5
        out = ingredients.lines_join(lines)
        self.assertLess(time.monotonic() - start, 5)                          # F38: was minutes
        self.assertTrue(all(len(z) <= ingredients.LINE_MAX for z in out))     # a cut line is joined to nothing
        self.assertEqual(ingredients.lines_join(["1 " + "a" * 297 + "eb", "frische Tomaten"])[1], "frische Tomaten")
        self.assertEqual(ingredients.lines_join(["3 EL rote", "vegane Thai-Curry -Paste"]), ["3 EL rote vegane Thai-Curry-Paste"])
        heading = "für die Soße (" + "a" * 290 + "):"                                # its colon lies past the cut
        self.assertEqual(len(ingredients.lines_join(["3 EL rote", heading, "200 ml Sahne"])), 3)   # a heading joins nothing
        with mock.patch.object(ingredients, "_catalog_hits", return_value=None) as hits:
            ingredients.catalog_hits("b" * 10_000)
        self.assertEqual(len(hits.call_args[0][0]), 400)

    def test_step_mapping_work_is_bounded(self):
        import itertools
        words = ["aaaa" + "".join(t) for t in itertools.product("bcdefghij", repeat=3)][:200]
        lines = [" ".join(words[i:i + 40]) for i in range(0, 200, 40)]
        steps = [" ".join("aaaa" + "".join(t) for t in itertools.product("klmnopqrst", repeat=4))[:20000]] * 3
        start = time.monotonic()
        ingredients.step_mapping(lines, steps)
        self.assertLess(time.monotonic() - start, 5)                          # F39: was many seconds per view
        self.assertEqual(ingredients.step_mapping(["200 g Linsen", "1 Zwiebel"], ["Zwiebel würfeln.", "Linsen kochen."]),
                         [[1], [0]])                                           # real recipes map as before


if __name__ == "__main__":
    unittest.main()
