# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, finding 22): an answer that breaks off after the printer was found is a printer
error ("unclear": the page may be printing – look before printing again), not HTTP 500; the job is not sent again."""
import http.client
import socket
import struct
import threading
import urllib.error
import unittest
from unittest import mock

import api
import printer
from tests.test_printer import ITEMS


class BrokenAnswer(unittest.TestCase):
    def setUp(self):
        self.sent = 0
        for p in (mock.patch.object(printer, "_private", return_value=["192.168.1.20"]),
                  mock.patch.object(printer, "_ipp", self.ipp)):
            p.start()
            self.addCleanup(p.stop)

    def ipp(self, host, port, path, data, timeout=20, addrs=None):
        if data[2:4] == b"\x00\x0b":                    # found: takes PDF
            return 0, {"document-format-supported": ["application/pdf"]}
        self.sent += 1
        raise self.broken

    def test_list_and_recipe(self):
        for broken in (http.client.IncompleteRead(b"\x01\x01"), http.client.BadStatusLine("x"), struct.error("short"),
                       ValueError("garbled")):
            self.broken, self.sent = broken, 0
            with self.subTest(type(broken).__name__):
                with self.assertRaises(printer.Error) as e:
                    printer.print_list("192.168.1.20", "Liste", ITEMS)
                self.assertEqual((e.exception.kind, self.sent), ("unclear", 1))      # sent once, not again
                said = api._printer_error(e.exception)
                self.assertTrue(str(said).startswith(api._("The printer's answer broke off – the page may be printing. "
                                                           "Please look at the printer before printing again.")))
                doc = printer.Document(lambda: b"%PDF-1.4", lambda dpi: [])
                with self.assertRaises(printer.Error) as e:
                    printer.send("192.168.1.20", doc)                     # a recipe the same
                self.assertEqual(e.exception.kind, "unclear")


class RealSocket(unittest.TestCase):
    """The same against a small printer stand-in on this machine: which errors really reach send (review)."""
    def serve(self, answer):
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        self.addCleanup(srv.close)

        def one():
            c, _ = srv.accept()
            with c:
                head = b""
                while b"\r\n\r\n" not in head:
                    part = c.recv(4096)
                    if not part:                     # hung up before sending anything: done (Copilot)
                        return
                    head += part
                top, body = head.split(b"\r\n\r\n", 1)
                length = int(next(x.split(b":")[1] for x in top.split(b"\r\n") if x.lower().startswith(b"content-length")))
                while len(body) < length:
                    part = c.recv(65536)
                    if not part:
                        return
                    body += part
                if answer:
                    c.sendall(answer)
        threading.Thread(target=one, daemon=True).start()
        return srv.getsockname()[1]

    def send(self, port):
        info = {"name": "Stand-in", "formats": ["application/pdf"], "path": "/ipp/print", "pwg_resolutions": [],
                "pwg_types": [], "urf": [], "color_modes": [], "sides": [], "sheet_back": "normal"}
        with mock.patch.object(printer, "_private", return_value=["127.0.0.1"]), mock.patch.object(printer, "IPP_PORT", port), \
                mock.patch.object(printer, "ipp_info", return_value=info), self.assertRaises(printer.Error) as e:
            printer.send("192.168.1.20", printer.Document(lambda: b"%PDF-1.4 x", lambda dpi: []))
        return e.exception.kind

    def test_gone_while_sending(self):
        # independent review: a printer may print while it receives – reported as “off”, one printed the pages again
        class Gone:
            """A connection that is there, and breaks off in the middle of the document."""
            error: Exception = ConnectionResetError("gone")

            def sendall(self, data):
                raise self.error

            def __enter__(self):
                return self

            def __exit__(self, *a):
                self.close()

            def close(self):
                pass

            def shutdown(self, how):
                pass

            def setsockopt(self, *a):
                pass
        for error in (ConnectionResetError("gone"), TimeoutError("stalled")):
            gone = Gone()
            gone.error = error
            with self.subTest(error), mock.patch.object(printer, "_connect", return_value=gone):
                self.assertEqual(self.send(631), "unclear")
                with mock.patch.object(printer, "_private", return_value=["127.0.0.1"]), self.assertRaises(printer.Error) as e:
                    printer.send("192.168.1.20:9100", printer.Document(lambda: b"%PDF-1.4 x", lambda dpi: []))
                self.assertEqual(e.exception.kind, "unclear")

    def test_cut_by_the_deadline(self):
        with mock.patch.object(printer, "_ipp", side_effect=printer.Error("printer answer too slow or too long")):
            self.assertEqual(self.send(631), "unclear")

    def test_what_reaches_send(self):
        cut = b"HTTP/1.1 200 OK\r\nContent-Type: application/ipp\r\nContent-Length: 100\r\n\r\n\x01\x01\x00"
        self.assertEqual(self.send(self.serve(cut)), "unclear")                   # Content-Length not reached
        said_yes = cut[:-3] + b"\x01\x01\x00\x00\x00\x00\x00\x01\x03"
        self.assertEqual(self.send(self.serve(said_yes)), "unclear")              # … after a success header (Copilot)
        self.assertEqual(self.send(self.serve(None)), "unclear")                  # closed without a status line
        self.assertEqual(self.send(self.serve(b"HTTP/1.1 500 Oops\r\nContent-Length: 0\r\n\r\n")), "refused")
        free = socket.socket()
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
        free.close()                                                              # nobody listens there: off
        self.assertEqual(self.send(port), "off")

    def test_deadline_before_the_connection(self):
        # Copilot: the deadline passed while connecting – nothing was sent, so it is off, not “may be printing”
        def slow(addrs, port, timeout, deadline=None):
            printer._watched.holder["cut"] = True
            if self.answers:
                return socket.create_connection(("127.0.0.1", self.answers))
            raise TimeoutError("timed out")
        with mock.patch.object(printer, "_connect", slow):
            self.answers = 0
            self.assertEqual(self.send(631), "off")
            self.answers = self.serve(None)                                       # connected just after the deadline
            self.assertEqual(self.send(631), "off")

    def test_refused_when_asked_what_it_can_print(self):
        # Copilot: a printer answering that question with an error was reported as switched off
        doc = printer.Document(lambda: b"%PDF-1.4 x", lambda dpi: [])
        gone = urllib.error.URLError("no route")
        denied = urllib.error.HTTPError("http://x", 403, "no", None, None)        # type: ignore[arg-type]
        for answers, kind in ((denied, "refused"), ([(0x0403, {})] * 9, "refused"), ([gone] * 9, "off"),
                              ([gone, denied] + [gone] * 9, "refused"),
                              ([http.client.IncompleteRead(b"x")] * 9, "refused"),       # it is on, but talks nonsense
                              ([printer.Error("no IPP answer", "refused")] * 9, "refused"),
                              ([http.client.RemoteDisconnected("bye")] * 9, "off"), ([printer.Error("too slow")] * 9, "off")):
            with self.subTest(kind=kind), mock.patch.object(printer, "_private", return_value=["127.0.0.1"]), \
                    mock.patch.object(printer, "_ipp", side_effect=answers), self.assertRaises(printer.Error) as e:
                printer.send("192.168.1.20", doc)
            self.assertEqual(e.exception.kind, kind)
