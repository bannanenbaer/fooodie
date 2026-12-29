# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Print sheets and printers: the remaining paths of recipe_print.py, printer.py and print_run.py."""
import contextlib
import io
import json
import os
import runpy
import struct
import signal
import sys
import tempfile
import types
import unittest
from unittest import mock

import printer
import recipe_print
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@contextlib.contextmanager
def only_for(module, name, attr, *a, **kw):
    """Patch a function of a standard module only as `module` sees it (a copy of the module there). Patching
    time.monotonic or socket.create_connection itself would change them for every thread of the test run."""
    copy = types.SimpleNamespace(**vars(getattr(module, name)))
    with mock.patch.object(module, name, copy), mock.patch.object(copy, attr, *a, **kw) as patched:
        yield patched


class LenFont:
    """A font where every character is one unit wide."""

    def getlength(self, text):
        return len(text)


# ---------------------------------------------------------------- recipe_print: servings
class Scale(unittest.TestCase):
    def test_amount_forms(self):
        self.assertEqual(recipe_print.scale("1.000 g Mehl", 2), "2000 g Mehl")           # thousands point
        for line, f, scaled in (("1.250 kg Mehl", 2, "2½ kg Mehl"), ("0.125 l Milch", 4, "½ l Milch"),
                                ("0,1 g Safran", 0.5, "0,05 g Safran"), ("0,01 g Safran", 0.5, "0,005 g Safran"),
                                ("0.125 g Safran", 2, "¼ g Safran"), ("45 g Butter", 0.5, "23 g Butter"),
                                ("125 g Mehl", 0.5, "63 g Mehl"), ("0,5 l Milch", 0.25, "0,13 l Milch"),
                                ("0,0001 g Safran", 0.5, "0,00005 g Safran"), ("2 or 4 eggs", 2, "4 or 8 eggs"),
                                ("2 to 4 eggs", 2, "4–8 eggs")):
            self.assertEqual(recipe_print.scale(line, f), scaled)
        self.assertEqual(recipe_print.scale("1½ EL Öl", 2), "3 EL Öl")                     # number with fraction sign
        self.assertEqual(recipe_print.scale("1 1/2 Tassen Milch", 2), "3 Tassen Milch")    # mixed number
        self.assertEqual(recipe_print.scale("½ TL Salz", 2), "1 TL Salz")                  # only a fraction sign

    def test_thirds_and_tenths(self):
        self.assertEqual(recipe_print.scale("1 Zwiebel", 1 / 3), "⅓ Zwiebel")
        self.assertEqual(recipe_print.scale("2 Eier", 1 / 3), "⅔ Eier")
        self.assertEqual(recipe_print.scale("4 Eier", 1 / 3), "1⅓ Eier")
        self.assertEqual(recipe_print.scale("1 Apfel", 1.1), "1,1 Apfel")                  # neither quarter nor third

    def test_range(self):
        self.assertEqual(recipe_print.scale("2-3 EL Zucker", 2), "4–6 EL Zucker")
        self.assertEqual(recipe_print.scale("1 bis 2 Äpfel", 1.5), "1½–3 Äpfel")


# ---------------------------------------------------------------- recipe_print: Chromium (mocked)
class PlaywrightError(Exception):
    """Stands in for playwright.sync_api.Error (Playwright is not installed in the CI)."""


def playwright_module(sync=None):
    """Playwright as a stand-in module: the CI has no Playwright installed (only the app image has it)."""
    api = types.ModuleType("playwright.sync_api")
    api.Error = PlaywrightError
    if sync is not None:
        api.sync_playwright = sync
    package = types.ModuleType("playwright")
    package.sync_api = api
    return mock.patch.dict(sys.modules, {"playwright": package, "playwright.sync_api": api})


class RenderPdf(unittest.TestCase):
    def fake_playwright(self, set_content=None):
        browser = mock.MagicMock()
        ctx = browser.new_context.return_value
        page = ctx.new_page.return_value
        page.pdf.return_value = b"%PDF-fake"
        if set_content:
            page.set_content.side_effect = set_content
        pw = mock.MagicMock()
        pw.chromium.launch.return_value = browser
        manager = mock.MagicMock()
        manager.__enter__.return_value = pw
        return mock.MagicMock(return_value=manager), pw, browser, ctx, page

    def test_pdf_without_secrets_and_without_network(self):
        sync, pw, browser, ctx, page = self.fake_playwright()
        env = {"PATH": "/bin", "SUPERVISOR_TOKEN": "x", "GEMINI_KEY": "y", "CLAUDE_KEY": "z"}
        with playwright_module(sync), mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(recipe_print.render_pdf("<p>Hallo</p>"), b"%PDF-fake")
        launched_env = pw.chromium.launch.call_args.kwargs["env"]
        self.assertEqual(launched_env, {"PATH": "/bin"})
        self.assertEqual(browser.new_context.call_args.kwargs,
                         {"java_script_enabled": False, "service_workers": "block", "accept_downloads": False})
        page.set_content.assert_called_once_with("<p>Hallo</p>", wait_until="load", timeout=30000)
        page.pdf.assert_called_once_with(format="A4", print_background=True, prefer_css_page_size=True)
        browser.close.assert_called_once_with()
        # the route lets only data: URLs through
        pattern, handler = ctx.route.call_args.args
        self.assertEqual(pattern, "**/*")
        for url, allowed in (("data:image/jpeg;base64,AAAA", True), ("https://example.com/x.png", False)):
            with self.subTest(url):
                route = mock.MagicMock()
                route.request.url = url
                handler(route)
                self.assertEqual(route.continue_.called, allowed, url)
                self.assertEqual(route.abort.called, not allowed, url)

    def test_browser_closed_on_error(self):
        sync, _pw, browser, _ctx, _page = self.fake_playwright(set_content=RuntimeError("kaputt"))
        with playwright_module(sync), self.assertRaises(RuntimeError):
            recipe_print.render_pdf("<p>x</p>")
        browser.close.assert_called_once_with()

    def test_playwright_error_only_when_installed(self):
        with playwright_module():
            self.assertEqual(recipe_print._playwright_error(), (PlaywrightError,))
        with mock.patch.dict(sys.modules, {"playwright": None, "playwright.sync_api": None}):
            self.assertEqual(recipe_print._playwright_error(), ())       # without Playwright: the drawn pages, no crash


# ---------------------------------------------------------------- recipe_print: fonts
class Fonts(unittest.TestCase):
    def test_no_font_found(self):
        with tempfile.TemporaryDirectory() as empty, \
             mock.patch.object(recipe_print, "_FONT_DIRS", [empty, os.path.join(empty, "fehlt")]), \
             mock.patch.dict(recipe_print._font_paths, clear=True):
            self.assertIsNone(recipe_print._font_path(False))
            self.assertIsNone(recipe_print._font_paths[False])

    def test_font_found_in_first_folder(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "sub"))
            target = os.path.join(d, "sub", "DejaVuSans-Bold.ttf")
            open(target, "wb").close()
            with mock.patch.object(recipe_print, "_FONT_DIRS", [d, "/gibt/es/nicht"]), \
                 mock.patch.dict(recipe_print._font_paths, clear=True):
                self.assertEqual(recipe_print._font_path(True), target)

    def test_broken_font_file_falls_back(self):
        from PIL import ImageFont
        with tempfile.TemporaryDirectory() as d:
            broken = os.path.join(d, "kaputt.ttf")
            with open(broken, "wb") as f:
                f.write(b"keine Schrift")
            with mock.patch.object(recipe_print, "_font_path", return_value=broken), \
                 mock.patch.object(ImageFont, "load_default", return_value="standard") as default:
                self.assertEqual(recipe_print._font(24), "standard")
            default.assert_called_once_with(24)

    def test_without_font_file_pillows_own_font(self):
        from PIL import ImageFont
        with mock.patch.object(recipe_print, "_font_path", return_value=None), \
             mock.patch.object(ImageFont, "truetype") as truetype, \
             mock.patch.object(ImageFont, "load_default", return_value="standard") as default:
            self.assertEqual(recipe_print._font(18, bold=True), "standard")
        truetype.assert_not_called()
        default.assert_called_once_with(18)


# ---------------------------------------------------------------- recipe_print: layout
class Layout(unittest.TestCase):
    def test_long_word_is_cut(self):
        p = recipe_print._Pages(10)
        self.assertEqual(p.wrap("abcdefghij", LenFont(), 4), ["abcd", "efgh", "ij"])
        self.assertEqual(p.wrap("ab cd\nefghi", LenFont(), 4), ["ab", "cd", "efgh", "i"])

    def test_text_continues_on_next_page(self):
        p = recipe_print._Pages(150)
        many = "\n".join(["Zeile"] * 60)          # more lines than fit on one A4 page
        page, y = recipe_print._column(p, (0, p.top), p.left, p.right - p.left,
                                       [(many, 11, False, "#111111", 0, 0, 0, None)])
        self.assertEqual(page, 1)
        self.assertEqual(len(p.list), 2)
        self.assertGreater(y, p.top)
        self.assertLessEqual(y, p.bottom)

    def columns(self, n):
        calls = []
        real = recipe_print._column

        def spy(*a, **k):
            calls.append(a[4])
            return real(*a, **k)
        s = {"title": "T", "meta": "M", "ingredients": [("item", "x")] * n, "steps": [], "source": "", "image": None,
             "marked": {"ingredients": [], "steps": [], "info": []}, "allergy_notes": []}
        with mock.patch.object(recipe_print, "_column", side_effect=spy):
            out = recipe_print.pages(s, 150)
        return calls, out

    def test_no_extra_room_for_the_source_line(self):
        calls, out = self.columns(30)
        self.assertEqual(len(calls), 4)
        self.assertEqual(calls[-1][0][0], "Fooodie")
        calls, out = self.columns(36)             # the list ends right at the bottom of the page
        self.assertEqual(len(calls), 3)
        self.assertEqual(len(out), 1)
        self.assertNotIn("Fooodie", [b[0] for blocks in calls for b in blocks])

    def test_list_entry_without_note(self):
        calls = []
        real = recipe_print._column

        def spy(*a, **k):
            calls.append(a[4])
            return real(*a, **k)
        with mock.patch.object(recipe_print, "_column", side_effect=spy):
            out = recipe_print.list_pages("Einkauf", [("Milch", ""), ("Brot", "Vollkorn")], "01.01.2027", 50)
        self.assertEqual(len(out), 1)
        blocks = calls[-1]
        self.assertEqual([(b[0], b[6], b[7]) for b in blocks],
                         [("Milch", 6, "box"), ("Brot", 0, "box"), ("Vollkorn", 6, None)])


# ---------------------------------------------------------------- print_run.py (the pwuser process, run here in-process)
class PrintRun(unittest.TestCase):
    def run_script(self, stdin, render):
        out = io.StringIO()
        with mock.patch.object(recipe_print, "render_pdf", render), mock.patch.object(sys, "path", list(sys.path)), \
             mock.patch.object(sys, "stdin", io.StringIO(stdin)), mock.patch.object(sys, "stdout", out), \
             playwright_module(), mock.patch("signal.signal") as sig:            # not in this test process
            runpy.run_path(os.path.join(HERE, "print_run.py"))
        self.assertEqual(sig.call_args[0][0], signal.SIGTERM)          # what the time limit sends
        self.assertRaises(SystemExit, sig.call_args[0][1], 15, None)       # took too long: ends like an error, browser closed
        return json.loads(out.getvalue())

    def test_pdf_as_base64(self):
        render = mock.MagicMock(return_value=b"%PDF-1.4 x")
        self.assertEqual(self.run_script(json.dumps({"html": "<p>a</p>"}), render), {"pdf": "JVBERi0xLjQgeA=="})
        render.assert_called_once_with("<p>a</p>")

    def test_error_is_reported(self):
        answer = self.run_script(json.dumps({"html": "<p>a</p>"}), mock.MagicMock(side_effect=PlaywrightError("x" * 2000)))
        self.assertEqual(answer, {"error": "x" * 1000})

    def test_empty_input(self):
        render = mock.MagicMock()
        self.assertEqual(self.run_script("", render), {"error": "'html'"})
        render.assert_not_called()


# ---------------------------------------------------------------- printer: documents and IPP
class PrinterDocuments(unittest.TestCase):
    def test_empty_list_has_no_boxes(self):
        data = printer.pdf("Leer", [], "01.01.2027")
        self.assertTrue(data.startswith(b"%PDF-1.4"))
        self.assertIn(b"(Leer) Tj", data)
        self.assertNotIn(b"re S", data)

    def test_parse_without_end_tag_and_other_value_tags(self):
        body = struct.pack(">BBHI", 1, 1, 0x0001, 1) + b"\x04"
        body += printer._attr(0x41, "printer-name", "Küchendrucker")
        body += struct.pack(">BH", 0x21, 13) + b"queued-job-co" + struct.pack(">H", 4) + struct.pack(">i", 3)
        status, attrs = printer._ipp_parse(body)                        # no 0x03 at the end
        self.assertEqual(status, 1)
        self.assertEqual(attrs, {"printer-name": ["Küchendrucker"]})

    def test_no_redirect(self):
        self.assertIsNone(printer._NoRedirect().redirect_request(None, None, 301, "Moved", {}, "http://x/"))


class Answer:
    def __init__(self, parts):
        self.parts = list(parts)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read1(self, n):
        return self.parts.pop(0) if self.parts else b""


class Ipp(unittest.TestCase):
    def ok_body(self):
        return struct.pack(">BBHI", 1, 1, 0, 1) + b"\x04" + printer._attr(0x41, "printer-name", "P") + b"\x03"

    def test_answer_read_in_parts(self):
        body = self.ok_body()
        with mock.patch.object(printer._OPENER, "open", return_value=Answer([body[:5], body[5:]])) as op:
            self.assertEqual(printer._ipp("192.168.1.20", 631, "/ipp/print", b"req"), (0, {"printer-name": ["P"]}))
        req = op.call_args.args[0]
        self.assertEqual(req.full_url, "http://192.168.1.20:631/ipp/print")
        self.assertEqual(req.get_method(), "POST")
        self.assertEqual(req.data, b"req")
        self.assertEqual(op.call_args.kwargs, {"timeout": 20})

    def test_ipv6_address_in_brackets(self):
        with mock.patch.object(printer._OPENER, "open", return_value=Answer([self.ok_body()])) as op:
            printer._ipp("fe80::1", 631, "/", b"")
        self.assertEqual(op.call_args.args[0].full_url, "http://[fe80::1]:631/")

    def test_answer_too_long(self):
        big = Answer([b"\x00" * 16384] * (printer.MAX_ANSWER // 16384 + 2))
        with mock.patch.object(printer._OPENER, "open", return_value=big), self.assertRaises(printer.Error):
            printer._ipp("192.168.1.20", 631, "/", b"")

    def test_answer_too_slow(self):
        with mock.patch.object(printer._OPENER, "open", return_value=Answer([b"x"] * 5)), \
             only_for(printer, "time", "monotonic", side_effect=[0, 1, 100]), self.assertRaises(printer.Error):
            printer._ipp("192.168.1.20", 631, "/", b"", timeout=10)

    def test_a_printer_that_drips_its_headers_is_cut_off(self):
        import socket
        import threading
        import time
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        self.addCleanup(server.close)

        def drip():
            c, _ = server.accept()
            with c:
                try:
                    c.recv(65536)
                    for b in b"HTTP/1.1 200 OK\r\nContent-Type: application/ipp\r\n":
                        c.sendall(bytes([b]))         # each byte in time for the per-read timeout, never finished
                        time.sleep(0.05)
                except OSError:
                    pass
        threading.Thread(target=drip, daemon=True).start()
        start = time.monotonic()
        with self.assertRaisesRegex(printer.Error, "too slow"):
            printer._ipp("127.0.0.1", server.getsockname()[1], "/", b"x", timeout=0.3)
        self.assertLess(time.monotonic() - start, 2)                  # F27: one deadline, the headers included

    def test_other_connection_errors_stay_what_they_are(self):
        with mock.patch.object(printer._OPENER, "open", side_effect=ConnectionRefusedError()), \
                self.assertRaises(ConnectionRefusedError):
            printer._ipp("192.168.1.20", 631, "/", b"")
        holder = {"sock": mock.Mock(shutdown=mock.Mock(side_effect=OSError()))}
        printer._cut(holder)                                           # already closed: nothing to break off
        self.assertTrue(holder["cut"])
        printer._cut({})                                               # not connected yet: nothing to break off

    def server(self, answer, head=b""):
        """A local "printer" that sends head at once, then answer byte by byte, each in time for the per-read timeout,
        never finished."""
        import socket
        import threading
        import time
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        self.addCleanup(server.close)

        def drip():
            c, _ = server.accept()
            with c:
                try:
                    c.recv(65536)
                    c.sendall(head)
                    for b in answer:
                        c.sendall(bytes([b]))
                        time.sleep(0.05)
                except OSError:
                    pass
        threading.Thread(target=drip, daemon=True).start()
        return server.getsockname()[1]

    def test_a_printer_that_drips_its_body_is_cut_off(self):
        import time
        # headers at once, then a chunk size that never ends: the cut comes while the body is read
        port = self.server(b"0" * 200, head=b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n")
        start = time.monotonic()
        with self.assertRaisesRegex(printer.Error, "too slow"):
            printer._ipp("127.0.0.1", port, "/", b"x", timeout=1)
        self.assertLess(time.monotonic() - start, 4)                  # cut at 2 s, not when the printer stops

    def test_an_empty_read_after_the_cut_is_no_answer(self):
        """Linux: a cut socket ends read1 with nothing. A success header before the stall must not count as success."""
        class Answer:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read1(self, n):
                printer._watched.holder["cut"] = True
                return b""
        with mock.patch.object(printer._OPENER, "open", return_value=Answer()), \
                self.assertRaisesRegex(printer.Error, "too slow"):
            printer._ipp("127.0.0.1", 9, "/", b"x", timeout=1)

    def test_a_read_broken_by_the_watchdog_is_too_slow_other_errors_stay(self):
        """How a cut socket ends a read differs: an error (Windows) or an empty read (Linux). Both mean “too slow”."""
        def cut_then_fail(req, timeout=None):
            printer._watched.holder["cut"] = True
            raise OSError("connection reset")
        with mock.patch.object(printer._OPENER, "open", side_effect=cut_then_fail), \
                self.assertRaisesRegex(printer.Error, "too slow"):
            printer._ipp("127.0.0.1", 9, "/", b"x", timeout=1)
        with mock.patch.object(printer._OPENER, "open", side_effect=OSError("refused")), \
                self.assertRaisesRegex(OSError, "refused"):
            printer._ipp("127.0.0.1", 9, "/", b"x", timeout=1)

    def test_a_deadline_passed_while_connecting_cuts_at_once(self):
        port = self.server(b"HTTP/1.1 200 OK\r\n")
        printer._watched.holder = {"cut": True}
        self.addCleanup(setattr, printer._watched, "holder", None)
        c = printer._WatchedConnection("127.0.0.1", port, timeout=1)
        with self.assertRaises(TimeoutError):                          # nothing goes out any more
            c.connect()
        self.assertIsNone(printer._watched.holder.get("sock"))         # so it counts as not reached
        c.close()
        printer._watched.holder = None
        c = printer._WatchedConnection("127.0.0.1", port, timeout=1)   # outside _ipp: no watchdog
        c.connect()
        c.close()

    def test_info_tries_next_path_after_error_status(self):
        seen = []

        def ipp(host, port, path, data, timeout, addrs=None):
            seen.append(path)
            return (0x0400, {}) if path == "/ipp/print" else (0, {"printer-name": ["Drucker"]})
        with mock.patch.object(printer, "_ipp", ipp):
            info = printer.ipp_info("192.168.1.20")
        self.assertEqual(seen, ["/ipp/print", "/ipp"])
        self.assertEqual((info["name"], info["path"], info["sheet_back"]), ("Drucker", "/ipp", "normal"))

    def test_a_document_with_printer_commands_is_not_sent_raw(self):
        with only_for(printer, "socket", "create_connection") as cc, self.assertRaises(printer.Error) as e:
            printer._send_raw("192.168.1.20", 9100, b"%PDF-1.4 ... \xff\xfe\x1b%-12345X@PJL SET PASSWORD=1\r\n")
        cc.assert_not_called()                                         # F8: nothing reaches the printer
        self.assertEqual(e.exception.kind, "format")

    def test_resolution_is_limited(self):
        self.assertEqual(printer._dpi(["50000x50000", "300x300"]), 300)
        self.assertEqual(printer._dpi(["1200x1200", "400x400"]), 400)
        with self.assertRaises(printer.Error):
            printer._dpi(["50000x50000"])                               # F5: no terapixel page
        with self.assertRaises(ValueError):
            recipe_print._Pages(50000)

    def test_send_raw(self):
        conn = mock.MagicMock()
        # fixed clock readings: the deadline is set at 1000.0, the connection starts at 1001.5 -> 3.5 s are left
        with only_for(printer, "socket", "create_connection", return_value=conn) as cc, \
                only_for(printer, "time", "monotonic", side_effect=[1000.0, 1001.5]):
            printer._send_raw(["192.168.1.20"], 9100, b"%!PS", timeout=5)
        cc.assert_called_once_with(("192.168.1.20", 9100), 3.5)
        conn.__enter__.return_value.sendall.assert_called_once_with(b"%!PS")
        conn.__exit__.assert_called_once()


# ---------------------------------------------------------------- printer: raster
class Raster(unittest.TestCase):
    def test_single_pixel_before_run(self):
        self.assertEqual(printer._runs(b"\x01\x02\x02", 1), b"\x00\x01\x01\x02")

    def test_pixels_of_right_size_are_not_resized(self):
        im = Image.new("L", (83, 117), 200)            # A4 at 10 dpi
        with mock.patch.object(Image.Image, "resize") as resize:
            raw, w, h = printer._pixels(im, False, 10)
        resize.assert_not_called()
        self.assertEqual((w, h, len(raw)), (83, 117, 83 * 117))
        self.assertEqual(set(raw), {200})


class PrintList(unittest.TestCase):
    def test_pictures_for_raster_printers(self):
        with mock.patch.object(printer, "send", return_value="ipp-pwg") as send:
            self.assertEqual(printer.print_list("192.168.1.20", "Einkauf", [("Milch", "")], "01.01.2027"), "ipp-pwg")
        address, doc = send.call_args.args
        self.assertEqual(address, "192.168.1.20")
        pictures = doc.pages(20)
        self.assertEqual(len(pictures), 1)
        self.assertEqual(pictures[0].size, recipe_print._Pages(20).size)
        self.assertTrue(doc.pdf().startswith(b"%PDF"))
        self.assertTrue(doc.ps().startswith(b"%!PS"))


# ---------------------------------------------------------------- printer: find in the home network
class FakeSocket:
    def __init__(self, own=None, error=None):
        self.own, self.error, self.connected = own, error, None

    def __call__(self, *a):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def connect(self, addr):
        if self.error:
            raise self.error
        self.connected = addr

    def getsockname(self):
        return (self.own, 50000)


class Networks(unittest.TestCase):
    def test_own_address_of_this_machine(self):
        fake = FakeSocket("192.168.5.7")
        with only_for(printer, "socket", "socket", fake):
            self.assertEqual([str(n) for n in printer._networks()], ["192.168.5.0/24"])
        self.assertEqual(fake.connected, ("192.0.2.1", 9))

    def test_docker_and_public_addresses_are_skipped(self):
        for own in ("172.30.32.1", "172.17.0.2", "8.8.8.8"):
            with self.subTest(own):
                with only_for(printer, "socket", "socket", FakeSocket(own)):
                    self.assertEqual(printer._networks([]), [], own)

    def test_no_network(self):
        with only_for(printer, "socket", "socket", FakeSocket(error=OSError("unreachable"))):
            self.assertEqual(printer._networks(), [])

    def test_open(self):
        conn = mock.MagicMock()
        with only_for(printer, "socket", "create_connection", return_value=conn) as cc:
            self.assertTrue(printer._open("192.168.1.20", 631, 0.5))
        cc.assert_called_once_with(("192.168.1.20", 631), timeout=0.5)
        with only_for(printer, "socket", "create_connection", side_effect=OSError()):
            self.assertFalse(printer._open("192.168.1.20", 631, 0.5))


if __name__ == "__main__":
    unittest.main()
