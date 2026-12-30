# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Printing on the server: the recipe sheet (recipe_print.py), raster formats, colour and two-sided (printer.py)
and the print / PDF endpoints (api.py)."""
import base64
import json
import os
import struct
import subprocess
import unittest
import urllib.error
from unittest import mock

import printer
import recipe_print

from tests.test_http_api import A, Base, jpeg

RECIPE = {"title": "Linsen <Curry>", "servings": 2, "minutes": 30, "source": "https://example.org/linsen",
          "ingredients": ["## Für das Curry", "200 g Linsen", "1/2 Zwiebel", "Salz"],
          "steps": ["Zwiebel schneiden.", "Linsen kochen.", "Abschmecken."]}


def page(color=(255, 255, 255)):
    from PIL import Image
    return Image.new("RGB", (124, 175), color)


def unpack_runs(data, n, width):
    """Inverse of printer._runs for one line (test oracle)."""
    out, i = bytearray(), 0
    while len(out) < width * n:
        c = data[i]
        i += 1
        if c < 128:
            out += data[i:i + n] * (c + 1)
            i += n
        else:
            k = (257 - c) * n
            out += data[i:i + k]
            i += k
    return bytes(out), i


class Sheet(unittest.TestCase):
    def test_scale(self):
        self.assertEqual(recipe_print.scale("200 g Linsen", 2), "400 g Linsen")
        self.assertEqual(recipe_print.scale("1/2 Zwiebel", 2), "1 Zwiebel")
        self.assertEqual(recipe_print.scale("Salz", 3), "Salz")

    def test_sheet_servings_and_step_pictures(self):
        s = recipe_print.sheet(RECIPE, 4, b"pic", [None, b"step2"])
        self.assertEqual(s["servings"], 4)
        self.assertEqual(s["ingredients"][0], ("heading", "Für das Curry"))
        self.assertEqual(s["ingredients"][1], ("item", "400 g Linsen"))
        self.assertEqual(s["step_images"], [None, b"step2", None])
        self.assertIn("30", s["meta"])
        self.assertEqual(recipe_print.sheet(RECIPE, "x")["servings"], 2)        # nonsense: the recipe's own servings
        self.assertEqual(recipe_print.sheet(RECIPE, 500)["servings"], 40)
        self.assertEqual(recipe_print.sheet({"title": "Leer"})["steps"], [])

    def test_long_steps_split_with_what_they_need(self):
        long = ("Die Zwiebel schälen und fein würfeln. In einem Topf etwas Öl erhitzen und die Zwiebel darin glasig dünsten. "
                "Dann die Linsen gründlich waschen, abtropfen lassen und in den Topf geben. Mit Wasser ablöschen und alles "
                "aufkochen lassen. Bei mittlerer Hitze etwa 15 Minuten köcheln lassen, bis die Linsen weich sind, dabei umrühren. "
                "Zum Schluss mit Salz abschmecken, noch einmal gut umrühren und den Topf vom Herd nehmen, damit nichts anbrennt.")
        s = recipe_print.sheet(dict(RECIPE, steps=[long, "Servieren."]), 2, None, [b"pic"])
        self.assertGreater(len(s["steps"]), 2)                                 # as in the cooking mode
        self.assertEqual(s["step_images"][-2:], [b"pic", None])                # the picture below the last part of its step
        self.assertTrue(all(x is None for x in s["step_images"][:-2]))
        self.assertIn("1/2 Zwiebel", s["step_needs"][0])
        self.assertIn('class="need"', recipe_print.html(s))
        self.assertEqual(len(recipe_print.pages(s, 30)), 1)

    def test_html_escapes_and_holds_the_pictures(self):
        h = recipe_print.html(recipe_print.sheet(RECIPE, 2, jpeg(), [None, jpeg()]), "de")
        self.assertIn("Linsen &lt;Curry&gt;", h)
        self.assertEqual(h.count('class="step"'), 1)
        self.assertEqual(h.count("data:image/jpeg;base64,"), 2)
        self.assertNotIn("<script", h)

    def test_drawn_pages(self):
        s = recipe_print.sheet(dict(RECIPE, steps=RECIPE["steps"] * 12), 2, jpeg(400, 300), [jpeg(300, 200)] * 36)
        pics = recipe_print.pages(s, 40)
        self.assertGreater(len(pics), 1)                                       # long recipe with pictures: more pages
        self.assertEqual(pics[0].size, (round(8.2677 * 40), round(11.6929 * 40)))
        broken = recipe_print.sheet(RECIPE, 2, b"no picture", [b"no picture"])
        self.assertEqual(len(recipe_print.pages(broken, 40)), 1)              # broken pictures are left out
        self.assertGreaterEqual(len(recipe_print.list_pages("Einkaufsliste", [("Milch", "für Kuchen")] * 80, "08.12.2026", 40)), 2)

    def test_pdf_without_browser(self):
        s = recipe_print.sheet(RECIPE, 2)
        with mock.patch("runtime.integration", return_value=True):
            doc = recipe_print.pdf(s)
        self.assertTrue(doc.startswith(b"%PDF"))
        self.assertIn(b"/DCTDecode", doc)
        with mock.patch("runtime.integration", return_value=False), \
                mock.patch.object(recipe_print, "_chromium_pdf", side_effect=RuntimeError("busy")):
            self.assertTrue(recipe_print.pdf(s).startswith(b"%PDF"))
        with mock.patch("runtime.integration", return_value=False), \
                mock.patch.object(recipe_print, "_chromium_pdf", return_value=b"%PDF-chromium"):
            self.assertEqual(recipe_print.pdf(s), b"%PDF-chromium")

    def test_chromium_ways(self):
        import recipe_import
        with mock.patch.object(recipe_import, "BROWSER", mock.Mock(**{"acquire.return_value": False})),                 self.assertRaises(RuntimeError):
            recipe_print._chromium_pdf("<p>x</p>")
        with mock.patch.object(recipe_import, "separated", return_value=False), \
                mock.patch.object(recipe_print, "render_pdf", return_value=b"%PDF-1") as r:
            self.assertEqual(recipe_print._chromium_pdf("<p>x</p>"), b"%PDF-1")
        r.assert_called_once_with("<p>x</p>")

        def script(**communicate):
            p = mock.MagicMock(**{"communicate." + k: v for k, v in communicate.items()})
            p.__enter__.return_value = p
            return p
        done = script(return_value=(json.dumps({"pdf": base64.b64encode(b"%PDF-2").decode()}), ""))
        with mock.patch.object(recipe_import, "separated", return_value=True), \
                mock.patch("subprocess.Popen", return_value=done) as popen, mock.patch.object(recipe_import, "browser_end") as end:
            self.assertEqual(recipe_print._chromium_pdf("<p>x</p>"), b"%PDF-2")
        self.assertEqual(json.loads(done.communicate.call_args[0][0]), {"html": "<p>x</p>"})
        self.assertTrue(popen.call_args.kwargs["start_new_session"])
        end.assert_not_called()
        with mock.patch.object(recipe_import, "separated", return_value=True), \
                mock.patch("subprocess.Popen", return_value=script(return_value=("", "crash"))), \
                self.assertRaisesRegex(RuntimeError, "crash"):
            recipe_print._chromium_pdf("<p>x</p>")
        # takes too long: script, driver and browser are ended together; the sheet is then made without Chromium (pdf())
        slow = script(side_effect=subprocess.TimeoutExpired("x", 90))
        with mock.patch.object(recipe_import, "separated", return_value=True), mock.patch("subprocess.Popen", return_value=slow), \
                mock.patch.object(recipe_import, "browser_end") as end, self.assertRaises(recipe_print._CHROMIUM_FAILS):
            recipe_print._chromium_pdf("<p>x</p>")
        end.assert_called_once_with(slow)


class Raster(unittest.TestCase):
    def test_runs_round_trip(self):
        row = bytes([255] * 300 + [0, 1, 2, 3] + [7] * 2 + list(range(200)))
        packed = printer._runs(row, 1)
        self.assertEqual(unpack_runs(packed, 1, len(row)), (row, len(packed)))
        rgb = bytes([10, 20, 30] * 140 + [1, 2, 3, 4, 5, 6])
        self.assertEqual(unpack_runs(printer._runs(rgb, 3), 3, len(rgb) // 3)[0], rgb)

    def test_pwg_header_colour_and_two_sided(self):
        data = printer.pwg_raster([page(), page((0, 0, 0))], 30, color=True, duplex=True, sheet_back="rotated")
        self.assertTrue(data.startswith(b"RaS2PwgRaster"))
        head = data[4:4 + 1796]
        self.assertEqual(struct.unpack_from(">I", head, 272)[0], 1)                       # duplex
        self.assertEqual(struct.unpack_from(">II", head, 276), (30, 30))
        self.assertEqual(struct.unpack_from(">I", head, 384 + 16)[0], 19)                # sRGB
        self.assertEqual(struct.unpack_from(">I", head, 420)[0], 3)
        self.assertEqual(head[1732:1746], b"iso_a4_210x297")
        gray = printer.pwg_raster([page()], 30)
        self.assertEqual(struct.unpack_from(">I", gray, 4 + 272)[0], 0)
        self.assertEqual(struct.unpack_from(">I", gray, 4 + 384 + 16)[0], 18)            # sGray

    def test_back_sides(self):
        from PIL import Image
        im = Image.new("L", (2, 2))
        im.putpixel((0, 0), 255)
        self.assertIs(printer._back_sides([im, im], False, "rotated")[1], im)
        self.assertIs(printer._back_sides([im, im], True, "normal")[1], im)
        self.assertEqual(printer._back_sides([im, im], True, "rotated")[1].getpixel((1, 1)), 255)
        self.assertEqual(printer._back_sides([im, im], True, "flipped")[1].getpixel((0, 1)), 255)

    def test_urf(self):
        data = printer.urf_raster([page(), page()], 30, color=True, duplex=True)
        self.assertTrue(data.startswith(b"UNIRAST\x00"))
        self.assertEqual(struct.unpack_from(">I", data, 8)[0], 2)
        bpp, space, duplex, quality = data[12:16]
        self.assertEqual((bpp, space, duplex, quality), (24, 1, 3, 4))
        self.assertEqual(printer.urf_raster([page()], 30)[12:15], bytes([8, 0, 1]))

    def test_choose_format(self):
        self.assertEqual(printer.choose_format({"formats": []}), ("application/pdf", None))
        self.assertEqual(printer.choose_format({"formats": ["application/pdf", "image/urf"]}), ("application/pdf", None))
        self.assertEqual(printer.choose_format({"formats": ["application/postscript"]}, True), ("application/postscript", None))
        self.assertEqual(printer.choose_format({"formats": ["application/postscript"]}, False), (None, None))
        pwg = {"formats": ["image/pwg-raster"], "pwg_resolutions": ["600x600", "300x300"], "pwg_types": ["sgray_8", "srgb_8"]}
        self.assertEqual(printer.choose_format(pwg), ("image/pwg-raster", {"dpi": 300, "color": True}))
        urf = {"formats": ["image/urf"], "urf": ["W8", "SRGB24", "RS600"]}
        self.assertEqual(printer.choose_format(urf), ("image/urf", {"dpi": 600, "color": True}))
        self.assertEqual(printer.choose_format({"formats": ["image/urf"], "urf": ["W8"]}), ("image/urf", {"dpi": 300, "color": False}))
        self.assertEqual(printer.choose_format({"formats": ["text/plain"]}), (None, None))
        self.assertEqual(printer._dpi(["RS96-77"]), 77)

    def test_resolution_attribute(self):
        body = struct.pack(">BBHI", 1, 1, 0, 1) + b"\x04"
        name = b"pwg-raster-document-resolution-supported"
        body += struct.pack(">BH", 0x32, len(name)) + name + struct.pack(">H", 9) + struct.pack(">iib", 300, 300, 3)
        body += struct.pack(">BH", 0x32, 0) + struct.pack(">H", 9) + struct.pack(">iib", 118, 118, 4) + b"\x03"
        self.assertEqual(printer._ipp_parse(body)[1][name.decode()], ["300x300", "118x118dpcm"])


class Send(unittest.TestCase):
    def setUp(self):
        self.jobs = []
        for p in (mock.patch.object(printer, "_private", return_value=["192.168.1.20"]),
                  mock.patch.object(printer, "_ipp", self.ipp),
                  mock.patch.object(printer, "_send_raw", lambda h, port, data, timeout=20: self.jobs.append(("raw", data[:4])))):
            p.start()
            self.addCleanup(p.stop)
        self.info, self.status = {}, 0
        self.doc = printer.Document(lambda: b"%PDF-recipe", lambda dpi: [page()])

    def ipp(self, host, port, path, data, timeout=20, addrs=None):
        if data[2:4] == b"\x00\x0b":
            if self.info is None:
                raise OSError()
            return 0, self.info
        if self.status == "down":
            raise urllib.error.URLError(ConnectionRefusedError())   # what urllib really raises when it cannot connect
        self.jobs.append(data)
        return self.status, {}

    def test_pdf_in_colour_on_both_sides(self):
        self.info = {"document-format-supported": ["application/pdf"], "print-color-mode-supported": ["monochrome", "color"],
                     "sides-supported": ["one-sided", "two-sided-long-edge"]}
        self.assertEqual(printer.send("192.168.1.20", self.doc), "ipp-pdf")
        job = self.jobs[0]
        self.assertIn(b"\x02\x44\x00\x10print-color-mode\x00\x05color", job)
        self.assertIn(b"\x44\x00\x05sides\x00\x13two-sided-long-edge", job)
        self.assertTrue(job.endswith(b"\x03%PDF-recipe"))

    def test_no_colour_no_duplex_offered(self):
        self.info = {"document-format-supported": ["application/pdf"], "print-color-mode-supported": ["monochrome"]}
        printer.send("192.168.1.20", self.doc)
        self.assertNotIn(b"print-color-mode", self.jobs[0])
        self.assertNotIn(b"sides", self.jobs[0])

    def test_raster_when_no_pdf(self):
        self.info = {"document-format-supported": ["image/pwg-raster"], "pwg-raster-document-type-supported": ["srgb_8"],
                     "pwg-raster-document-resolution-supported": ["150x150"], "sides-supported": ["two-sided-long-edge"],
                     "pwg-raster-document-sheet-back": ["rotated"]}
        self.assertEqual(printer.send("192.168.1.20", self.doc), "ipp-pwg")
        self.assertIn(b"RaS2", self.jobs[0])
        self.info = {"document-format-supported": ["image/urf"], "urf-supported": ["SRGB24", "RS300"]}
        self.assertEqual(printer.send("192.168.1.20", self.doc), "ipp-urf")
        self.assertIn(b"UNIRAST", self.jobs[1])

    def test_errors_say_what_is_wrong(self):
        for info, status, kind in ((None, 0, "off"), ({"document-format-supported": ["text/plain"]}, 0, "format"),
                                   ({}, 0x0400, "refused"), ({}, "down", "off")):
            with self.subTest(kind, status=status):
                self.info, self.status = info, status
                with self.assertRaises(printer.Error) as e:
                    printer.send("192.168.1.20", self.doc)
                self.assertEqual(e.exception.kind, kind)

    def test_raw_port_takes_the_pdf_without_postscript(self):
        self.assertEqual(printer.send("192.168.1.20:9100", self.doc), "raw-pdf")
        self.assertEqual(self.jobs, [("raw", b"%PDF")])
        with mock.patch.object(printer, "_send_raw", side_effect=printer.Error("no", "off")), self.assertRaises(printer.Error) as e:
            printer.send("192.168.1.20:9100", self.doc)
        self.assertEqual(e.exception.kind, "off")


class Endpoints(Base):
    def setUp(self):
        super().setUp()
        import api
        api._FOUND.update(ts=0.0, printers=[])
        self.api = api
        for p in (mock.patch("settings.apply", side_effect=lambda v: os.environ.update(FOOODIE_PRINTER=v["printer"])),
                  mock.patch.dict(os.environ, {"FOOODIE_PRINTER": ""}),
                  mock.patch("ha.host_addresses", return_value=["192.168.1.10/24"]),
                  mock.patch("recipe_print.pdf", return_value=b"%PDF-sheet")):
            p.start()
            self.addCleanup(p.stop)

    def test_pdf(self):
        rid = self.recipe("Linsen / Curry", ("200 g Linsen",), servings=2)
        code, r = self.as_device(A, "/api/recipe/%d/pdf?servings=6" % rid)
        self.assertEqual(code, 200)
        self.assertEqual(base64.b64decode(r["pdf"]), b"%PDF-sheet")
        self.assertEqual(r["name"], "Linsen  Curry.pdf")
        self.assertEqual(self.api._recipe_document(rid, "6")[0]["ingredients"], [("item", "600 g Linsen")])
        self.assertEqual(self.as_device(A, "/api/recipe/99999/pdf")[0], 400)

    def test_step_pictures_are_read(self):
        import recipe_import
        rid = self.recipe(steps=["Eins.", "Zwei."])
        versions = recipe_import.step_images_save(rid, [None, jpeg(200, 150)])
        import db
        db.run("UPDATE recipes SET step_images=? WHERE id=?", json.dumps(versions), rid)
        s, doc = self.api._recipe_document(rid, None)
        self.assertIsNone(s["step_images"][0])
        self.assertTrue(s["step_images"][1].startswith(b"\xff\xd8"))
        self.assertEqual(doc.pdf(), b"%PDF-sheet")
        self.assertTrue(doc.pages(30))

    def post_print(self, rid, data=None, admin=True):
        """Print as a Home Assistant administrator (only an administrator's print searches and keeps a printer, F12)."""
        with mock.patch("api.may_configure", return_value=admin):
            return self.as_device(A, "/api/recipe/%d/print" % rid, dict({"servings": 2}, **(data or {})))

    def test_someone_who_may_only_plan_neither_searches_nor_keeps(self):
        # F12: no scan of the home network and no change of the setting by someone who is no administrator
        rid = self.recipe()
        self.api._FOUND.update(ts=0.0, printers=[{"address": "192.168.1.21", "name": "Brother", "ports": [631]}])
        with mock.patch("printer.find") as find, mock.patch("printer.send") as send:
            r = self.post_print(rid, admin=False)[1]
            self.assertTrue(r["no_printer"] and r["failed"] and r["error"])            # the text depends on the language
            r = self.post_print(rid, {"printer": "192.168.1.21"}, admin=False)[1]       # a printer of an earlier search
            self.assertTrue(r["no_printer"])
        find.assert_not_called()
        send.assert_not_called()
        self.assertEqual(os.environ["FOOODIE_PRINTER"], "")                             # not kept
        os.environ["FOOODIE_PRINTER"] = "192.168.1.20"                                    # set by an administrator
        with mock.patch("printer.send", return_value="ipp-pdf") as send:
            r = self.post_print(rid, {"printer": "192.168.1.21"}, admin=False)[1]
        self.assertEqual(r["printer"], "192.168.1.20")                                    # the setting prints
        self.assertEqual(os.environ["FOOODIE_PRINTER"], "192.168.1.20")

    def test_print_choice(self):
        rid = self.recipe()
        with mock.patch("printer.find", return_value=[]):
            r = self.post_print(rid)[1]
        self.assertTrue(r["no_printer"] and r["failed"])                   # none found: the way to the settings
        two = [{"address": "192.168.1.20", "name": "HP", "ports": [631]}, {"address": "192.168.1.21", "name": "Brother", "ports": [631]}]
        self.api._FOUND["ts"] = 0
        with mock.patch("printer.find", return_value=two):
            self.assertEqual(self.post_print(rid)[1], {"choose": two})       # several: the card asks
        self.assertEqual(self.post_print(rid, {"printer": "192.168.1.99"})[0], 400)    # not from the search
        with mock.patch("printer.send", return_value="ipp-pdf") as send:
            r = self.post_print(rid, {"printer": "192.168.1.21"})[1]
            self.assertEqual(r, {"ok": True, "way": "ipp-pdf", "printer": "192.168.1.21"})
            self.assertEqual(os.environ["FOOODIE_PRINTER"], "192.168.1.21")    # kept
            self.assertEqual(self.post_print(rid)[1]["printer"], "192.168.1.21")   # next time without asking
        self.assertEqual(send.call_count, 2)

    def test_exactly_one_printer_is_taken(self):
        rid = self.recipe()
        with mock.patch("printer.find", return_value=[{"address": "192.168.1.20", "name": "HP", "ports": [631]}]), \
                mock.patch("printer.send", return_value="ipp-urf"):
            self.assertEqual(self.post_print(rid)[1]["way"], "ipp-urf")
        self.assertEqual(os.environ["FOOODIE_PRINTER"], "192.168.1.20")

    def test_print_errors(self):
        rid = self.recipe()
        os.environ["FOOODIE_PRINTER"] = "192.168.1.20"
        texts = set()
        for kind in ("off", "format", "refused", "address", ""):
            with self.subTest(kind=kind):
                with mock.patch("printer.send", side_effect=printer.Error("detail", kind)):
                    code, r = self.post_print(rid)
                self.assertEqual(code, 400)
                self.assertIn("detail", r["error"])               # the technical detail stays visible
                texts.add(r["error"])
        self.assertEqual(len(texts), 5)                        # each cause has its own message
        self.assertEqual(self.as_device(A, "/api/recipe/99999/print", {})[0], 400)
        self.assertEqual(self.call("/api/recipe/%d/print" % rid, {})[0], 400)       # nobody known: no printing
        self.assertEqual(self.call("/api/recipe/%d/pdf" % rid)[0], self.call("/api/recipe/%d" % rid)[0])   # PDF as the recipe

    def test_shopping_list_uses_the_same_choice(self):
        with mock.patch("api.open_shopping_list", return_value=["Milch"]), mock.patch("printer.find", return_value=[]):
            self.assertTrue(self.as_device(A, "/api/print", {})[1]["no_printer"])
        with mock.patch("api.open_shopping_list", return_value=["Milch"]), mock.patch("shopping.for_remembered", return_value={}), \
                mock.patch("printer.print_list", side_effect=printer.Error("x", "off")):
            os.environ["FOOODIE_PRINTER"] = "192.168.1.20"
            r = self.as_device(A, "/api/print", {})
        self.assertEqual(r[0], 400)
        self.assertIn("x", r[1]["error"])

    def test_an_answer_without_the_shopping_list_is_no_empty_list(self):
        for entity, answer in (("todo.einkauf", {"service_response": {}}), ("einkaufsliste", {})):
            with self.subTest(entity), mock.patch.dict(os.environ, {"FOOODIE_LIST": entity}), \
                    mock.patch("ha.call_service", return_value=answer):
                code, r = self.as_device(A, "/api/print", {})
                self.assertEqual(code, 503)                          # not “the list is empty – nothing printed”
                self.assertNotIn("empty", r)


if __name__ == "__main__":
    unittest.main()
