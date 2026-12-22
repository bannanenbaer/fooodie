# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Printing the shopping list on a network printer (printer.py)."""
import re
import struct
import unittest
from unittest import mock

import printer

ITEMS = [("2 l Milch", "für Kuchen"), ("Äpfel (rot)", ""), ("Brot \\ Brötchen", "")]


def ipp_answer(status=0, attrs=()):
    body = struct.pack(">BBHI", 1, 1, status, 1) + b"\x04"
    for name, value in attrs:
        body += printer._attr(0x41 if name != "document-format-supported" else 0x49, name, value)
    return body + b"\x03"


class Address(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(printer.parse("192.168.1.20"), ("192.168.1.20", None, None))
        self.assertEqual(printer.parse(" drucker.local:9100 "), ("drucker.local", 9100, None))
        self.assertEqual(printer.parse("ipp://192.168.1.20:631/ipp/print"), ("192.168.1.20", 631, "/ipp/print"))
        for bad in ("", "http://x/a?b", "a b", "1.2.3.4:0", "1.2.3.4:70000", "-x"):
            with self.subTest(bad=bad):
                with self.assertRaises(printer.Error, msg=bad):
                    printer.parse(bad)

    def test_ipps_is_refused_not_sent_unencrypted(self):
        with self.assertRaisesRegex(printer.Error, "ipps") as e:
            printer.parse("IPPS://192.168.1.20/ipp/print")
        self.assertEqual(e.exception.kind, "address")

    def test_only_home_network(self):
        self.assertEqual(printer._private("192.168.1.20"), ["192.168.1.20"])
        for bad in ("8.8.8.8", "127.0.0.1"):
            with self.subTest(bad):
                with self.assertRaises(printer.Error):
                    printer._private(bad)
        with mock.patch("socket.getaddrinfo", side_effect=OSError()), self.assertRaises(printer.Error):
            printer._private("nowhere.invalid")


class Documents(unittest.TestCase):
    def test_pdf_is_well_formed(self):
        doc = printer.pdf("Einkaufsliste", ITEMS * 15, "05.12.2026")
        self.assertTrue(doc.startswith(b"%PDF-1.4"))
        self.assertTrue(doc.rstrip().endswith(b"%%EOF"))
        xref = int(re.search(rb"startxref\n(\d+)", doc).group(1))
        self.assertTrue(doc[xref:].startswith(b"xref"))
        for n, off in enumerate(re.findall(rb"(\d{10}) 00000 n", doc), 1):     # every offset points at its object
            self.assertTrue(doc[int(off):].startswith(b"%d 0 obj" % n))
        self.assertIn(b"/Count 2", doc)                                     # 45 entries -> two pages
        self.assertIn("(Äpfel \\(rot\\))".encode("cp1252"), doc)
        self.assertIn(b"Brot \\\\ Br", doc)

    def test_postscript(self):
        doc = printer.postscript("Einkaufsliste", ITEMS, "05.12.2026")
        self.assertTrue(doc.startswith(b"%!PS"))
        self.assertEqual(doc.count(b"showpage"), 1)
        self.assertIn("(Äpfel \\(rot\\)) show".encode("latin-1"), doc)
        self.assertIn(b"(f\xfcr Kuchen)", doc)

    def test_empty_list_still_prints_a_page(self):
        self.assertEqual(printer.postscript("Liste", []).count(b"showpage"), 1)


class Ipp(unittest.TestCase):
    def test_parse_answer(self):
        status, attrs = printer._ipp_parse(ipp_answer(0, [("printer-make-and-model", "Example Printer"),
                                                          ("document-format-supported", "application/pdf"),
                                                          ("", "image/urf")]))
        self.assertEqual(status, 0)
        self.assertEqual(attrs["printer-make-and-model"], ["Example Printer"])
        self.assertEqual(attrs["document-format-supported"], ["application/pdf", "image/urf"])
        with self.assertRaises(printer.Error):
            printer._ipp_parse(b"\x01")

    def test_request_header(self):
        r = printer._ipp_request(0x0002, "ipp://h:631/ipp/print", fmt="application/pdf")
        self.assertEqual(struct.unpack(">BBHI", r[:8]), (1, 1, 2, 1))
        self.assertIn(b"application/pdf", r)
        self.assertTrue(r.endswith(b"\x03"))

    def test_info_tries_the_usual_paths(self):
        calls = []

        def ipp(host, port, path, data, timeout=20, addrs=None):
            calls.append(path)
            if path != "/ipp":
                raise OSError()
            return printer._ipp_parse(ipp_answer(0, [("printer-make-and-model", "Brother")]))
        with mock.patch.object(printer, "_ipp", ipp):
            self.assertEqual(printer.ipp_info("192.168.1.20"),
                             {"name": "Brother", "formats": [], "path": "/ipp", "pwg_resolutions": [], "pwg_types": [], "urf": [],
                              "color_modes": [], "sides": [], "sheet_back": "normal"})
        self.assertEqual(calls, ["/ipp/print", "/ipp"])
        with mock.patch.object(printer, "_ipp", side_effect=OSError()):
            self.assertIsNone(printer.ipp_info("192.168.1.20"))


class PrintList(unittest.TestCase):
    def setUp(self):
        self.sent = []
        p = [mock.patch.object(printer, "_private", return_value=["192.168.1.20"]),
             mock.patch.object(printer, "_ipp", self.ipp),
             mock.patch.object(printer, "_send_raw", lambda h, port, data, timeout=20: self.sent.append(("raw", port, data[:4])))]
        for x in p:
            x.start()
            self.addCleanup(x.stop)
        self.info, self.status = None, 0

    def ipp(self, host, port, path, data, timeout=20, addrs=None):
        if data[2:4] == b"\x00\x0b":                    # Get-Printer-Attributes
            if self.info is None:
                raise OSError()
            return 0, self.info
        self.sent.append(("ipp", port, b"application/pdf" in data, data.count(b"%PDF")))
        return self.status, {}

    def test_ipp_with_pdf(self):
        self.info = {"document-format-supported": ["application/pdf"]}
        self.assertEqual(printer.print_list("192.168.1.20", "Liste", ITEMS), "ipp-pdf")
        self.assertEqual(self.sent, [("ipp", 631, True, 1)])

    def test_ipp_postscript_only(self):
        self.info = {"document-format-supported": ["application/postscript"]}
        self.assertEqual(printer.print_list("192.168.1.20", "Liste", ITEMS), "ipp-ps")

    def test_refused_job(self):
        self.info, self.status = {}, 0x0400
        with self.assertRaises(printer.Error):
            printer.print_list("192.168.1.20", "Liste", ITEMS)

    def test_port_9100_only_when_named(self):
        with self.assertRaises(printer.Error) as e:                # no IPP answer: printer off, no guessing on 9100
            printer.print_list("192.168.1.20", "Liste", ITEMS)
        self.assertEqual(e.exception.kind, "off")
        self.assertEqual(self.sent, [])
        self.assertEqual(printer.print_list("192.168.1.20:9100", "Liste", ITEMS), "raw-ps")
        self.assertEqual(self.sent, [("raw", 9100, b"%!PS")])

    def test_explicit_ipp_port_without_answer(self):
        with self.assertRaises(printer.Error):
            printer.print_list("192.168.1.20:631", "Liste", ITEMS)

    def test_nothing_answers(self):
        with mock.patch.object(printer, "_send_raw", side_effect=printer.Error("no", "off")), self.assertRaises(printer.Error):
            printer.print_list("192.168.1.20", "Liste", ITEMS)


class Find(unittest.TestCase):
    def test_networks(self):
        self.assertEqual([str(n) for n in printer._networks(["192.168.1.10/24", "fe80::1/64", "8.8.8.8/24", "x"])],
                         ["192.168.1.0/24"])
        self.assertEqual([str(n) for n in printer._networks(["10.1.2.3/16"])], ["10.1.2.0/24"])

    def test_find(self):
        open_ports = {("192.168.1.20", 9100), ("192.168.1.20", 631), ("192.168.1.5", 9100), ("192.168.1.7", 631)}
        info = {"192.168.1.20": {"name": "Example Printer", "formats": [], "path": "/ipp/print"}}
        with mock.patch.object(printer, "_open", lambda h, p, t: (h, p) in open_ports), \
                mock.patch.object(printer, "ipp_info", lambda h, *a, **k: info.get(h)):
            res = printer.find(["192.168.1.10/24"])
        self.assertEqual(res, [{"address": "192.168.1.5", "name": "", "ports": [9100]},
                               {"address": "192.168.1.20", "name": "Example Printer", "ports": [631, 9100]}])

    def test_supervisor_addresses(self):
        data = {"data": {"interfaces": [{"ipv4": {"address": ["192.168.1.10/24"]}}, {"ipv4": None}]}}
        self.assertEqual(printer.supervisor_addresses(lambda: data), ["192.168.1.10/24"])
        self.assertEqual(printer.supervisor_addresses(lambda: (_ for _ in ()).throw(OSError())), [])


if __name__ == "__main__":
    unittest.main()
