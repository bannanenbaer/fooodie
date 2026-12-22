# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Scan 2026-12-19: printer address checks (F33, F34), unknown keys from HA's shared address (F17), NAS files and the
NAS backup folder (F20, F31), Open Food Facts quantities (F35)."""
import io
import json
import os
import sqlite3
import struct
import tempfile
import threading
import unittest
from unittest import mock

import db
import keys
import pantry
import printer
import recipe_import
import server
from tests import test_folder_writes as fw
from tests.test_coverage_print import only_for


def _answer(*attrs):
    body = struct.pack(">BBHI", 1, 1, 0, 1) + b"\x04"
    for tag, name, value in attrs:
        body += printer._attr(tag, name, value)
    return body + b"\x03"


class _Reply:
    def __init__(self, body):
        self.parts = [body]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read1(self, n):
        return self.parts.pop(0) if self.parts else b""


class PrinterAddress(unittest.TestCase):
    """scan 2026-12-19 F33: the name is resolved once and every connection goes to the address that was checked."""

    def rebinding(self):
        answers = iter([[(2, 1, 6, "", ("192.168.1.20", 0))]])         # a second lookup would get 172.30.32.2
        return mock.patch("socket.getaddrinfo", side_effect=lambda *a, **k: next(answers, [(2, 1, 6, "", ("172.30.32.2", 0))]))

    def test_ipp_connects_to_the_checked_address(self):
        seen = []

        def ipp(host, port, path, data, timeout=20, addrs=None):
            seen.append((host, addrs))
            return (0, {"document-format-supported": ["application/pdf"]}) if len(seen) == 1 else (0, {})
        doc = printer.Document(lambda: b"%PDF-1.4", lambda dpi: [])
        with self.rebinding() as resolve, mock.patch.object(printer, "_ipp", side_effect=ipp):
            self.assertEqual(printer.send("drucker.local", doc), "ipp-pdf")
        self.assertEqual(resolve.call_count, 1)
        self.assertEqual(seen[-1], ("drucker.local", ["192.168.1.20"]))
        self.assertTrue(all(addrs == ["192.168.1.20"] for _host, addrs in seen))

    def test_raw_connects_to_the_checked_address(self):
        with self.rebinding(), only_for(printer, "socket", "create_connection", return_value=mock.MagicMock()) as cc:
            self.assertEqual(printer.send("drucker.local:9100", printer.Document(lambda: b"%PDF-1.4", None)), "raw-pdf")
        self.assertEqual(cc.call_args[0][0], ("192.168.1.20", 9100))

    def test_the_connection_goes_to_the_address_not_the_name(self):
        # a real connection: the name cannot be resolved at all, the checked address answers – the URL keeps the name
        import http.server
        import socket
        import threading
        hosts = []

        class Printer(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                hosts.append(self.headers["Host"])
                body = _answer()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), Printer)        # listens from here on: no waiting for it to be ready
        serving = threading.Thread(target=srv.handle_request, daemon=True)
        serving.start()
        real, tried = socket.create_connection, []

        def connect(address, timeout=None):
            # the first address refuses here and never leaves this machine: in some networks (proxy, VPN) somebody
            # answers for 192.0.2.1 and hangs up – RemoteDisconnected (external review, Manus)
            tried.append(address[0])
            if address[0] == "192.0.2.1":
                raise ConnectionRefusedError()
            return real(address, timeout)
        try:
            with only_for(printer, "socket", "create_connection", side_effect=connect):
                status, _attrs = printer._ipp("drucker.invalid", srv.server_port, "/ipp/print", b"x",
                                              addrs=["192.0.2.1", "127.0.0.1"])     # the first does not answer: the next
            serving.join(10)
            self.assertFalse(serving.is_alive())
        finally:
            srv.server_close()
        self.assertEqual((status, tried), (0, ["192.0.2.1", "127.0.0.1"]))
        self.assertEqual(hosts, ["drucker.invalid:%d" % srv.server_port])


class MappedAddresses(unittest.TestCase):
    """scan 2026-12-19 F34: an IPv4-mapped IPv6 answer is checked as the IPv4 address it reaches."""

    def resolve(self, addr):
        with mock.patch("socket.getaddrinfo", return_value=[(23, 1, 6, "", (addr, 0, 0, 0))]):
            return printer._private("drucker.local")

    def test_mapped_internal_addresses_are_refused(self):
        for bad in ("::ffff:172.30.32.2", "::ffff:127.0.0.1", "::ffff:0.0.0.0", "::ffff:8.8.8.8"):
            with self.subTest(bad), self.assertRaises(printer.Error):
                self.resolve(bad)

    def test_mapped_home_address_is_used_as_ipv4(self):
        self.assertEqual(self.resolve("::ffff:192.168.1.20"), ["192.168.1.20"])
        self.assertEqual(self.resolve("fd00::20"), ["fd00::20"])                # plain IPv6 in the home network: as it is

    def test_link_local_keeps_its_zone_and_every_address_is_kept(self):
        answers = [(10, 1, 6, "", ("fe80::20", 0, 0, 2)), (10, 1, 6, "", ("fe80::21%eth0", 0, 0, 0)),
                   (2, 1, 6, "", ("192.168.1.20", 0)), (2, 2, 17, "", ("192.168.1.20", 0))]
        with mock.patch("socket.getaddrinfo", return_value=answers):
            self.assertEqual(printer._private("drucker.local"), ["fe80::20%2", "fe80::21%eth0", "192.168.1.20"])

    def test_connect_tries_each_checked_address(self):
        good = mock.MagicMock()
        with only_for(printer, "socket", "create_connection", side_effect=[OSError("refused"), good]) as cc:
            self.assertIs(printer._connect(["192.168.1.20", "192.168.1.21"], 9100, 5), good)
        self.assertEqual([c.args[0] for c in cc.call_args_list], [("192.168.1.20", 9100), ("192.168.1.21", 9100)])
        with only_for(printer, "socket", "create_connection", side_effect=OSError("refused")), \
                self.assertRaisesRegex(OSError, "refused"):
            printer._connect(["192.168.1.20"], 9100, 5)

    def test_the_deadline_bounds_every_attempt(self):
        # three addresses that each wait their full timeout must not take three times the time (scan review)
        with only_for(printer, "socket", "create_connection", side_effect=OSError("timed out")) as cc, \
                only_for(printer, "time", "monotonic", side_effect=[100.0, 103.0, 107.0]):
            with self.assertRaises(TimeoutError):
                printer._connect(["192.168.1.20", "192.168.1.21", "192.168.1.22"], 631, 4, deadline=106.0)
        self.assertEqual([c.args[1] for c in cc.call_args_list], [4, 3.0])      # the second only gets what is left

    def test_raw_printing_has_one_deadline_for_all_addresses(self):
        # scan review: each address must not get the full timeout of its own
        with only_for(printer, "socket", "create_connection", side_effect=OSError("timed out")) as cc, \
                only_for(printer, "time", "monotonic", side_effect=[100.0, 100.0, 104.0, 107.0]):
            with self.assertRaises(printer.Error) as e:
                printer._send_raw(["192.168.1.20", "192.168.1.21", "192.168.1.22"], 9100, b"x", timeout=6)
        self.assertEqual(e.exception.kind, "off")                               # nothing was sent
        self.assertEqual([c.args[1] for c in cc.call_args_list], [6, 2.0])

    def test_dual_stack_printer_keeps_its_home_address(self):
        def resolve(*addrs):
            answers = [(10 if ":" in a else 2, 1, 6, "", (a, 0, 0, 0) if ":" in a else (a, 0)) for a in addrs]
            with mock.patch("socket.getaddrinfo", return_value=answers):
                return printer._private("drucker.local")
        self.assertEqual(resolve("192.168.1.20", "2003:e1::20", "2a00:1450::1"), ["192.168.1.20"])
        for bad in (("2a00:1450::1",), ("8.8.8.8", "2a00:1450::1"), ("192.168.1.20", "127.0.0.1"),
                    ("192.168.1.20", "2a00:1450::1", "172.30.32.2"), ("192.168.1.20", "::"), ("fd00::20", "::1")):
            with self.subTest(bad), self.assertRaises(printer.Error):
                resolve(*bad)

    def test_ipp_connection_keeps_nodelay(self):
        sock = mock.MagicMock()
        printer._watched.holder = {"addrs": ["192.168.1.20"], "deadline": None}
        self.addCleanup(setattr, printer._watched, "holder", None)
        with mock.patch.object(printer, "_connect", return_value=sock):
            printer._WatchedConnection("drucker.local", 631, timeout=4).connect()
        sock.setsockopt.assert_called_once_with(printer.socket.IPPROTO_TCP, printer.socket.TCP_NODELAY, 1)
        sock.setsockopt.side_effect = OSError("not TCP")
        with mock.patch.object(printer, "_connect", return_value=sock):
            conn = printer._WatchedConnection("drucker.local", 631, timeout=4)
            conn.connect()                                  # only slower: still connected
        self.assertIs(conn.sock, sock)

    def test_no_proxy_for_printers(self):
        with mock.patch("urllib.request.getproxies", return_value={"http": "http://proxy:3128"}):
            opener = printer._opener()
            plain = printer.urllib.request.build_opener()             # what the default would have done
        self.assertTrue(any(getattr(h, "proxies", None) for h in plain.handlers))
        self.assertFalse(any(getattr(h, "proxies", None) for h in opener.handlers))


class SharedAddressBudget(unittest.TestCase):
    """scan 2026-12-19 F17: HA's shared address has a larger budget of unknown keys, but not an endless one."""

    def setUp(self):
        keys._fails.clear()
        self.addCleanup(keys._fails.clear)

    def test_shared_address_is_throttled_after_its_own_budget(self):
        for _ in range(keys.SHARED_MAX_FAILS - 1):
            keys._failed("172.30.32.1", slow=True)
        self.assertFalse(keys._throttled("172.30.32.1"))                        # far more than one address may
        keys._failed("172.30.32.1", slow=True)
        self.assertTrue(keys._throttled("172.30.32.1"))
        self.assertEqual(len(keys._fails["172.30.32.1"]), keys.SHARED_MAX_FAILS)

    def test_slow_hash_from_shared_address_stops_after_the_budget(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        db.run("INSERT INTO api_keys (name, hash) VALUES (?, ?)", "old", "ab" * keys.LENGTH)    # a key from before 0.9.2
        for _ in range(keys.SHARED_MAX_FAILS):
            keys._failed("172.30.32.1", slow=True)
        with mock.patch.object(keys, "_old_hash") as slow, self.assertRaises(keys.Throttled):
            keys.lookup("fp_unknown" + "k" * 30, "172.30.32.1")
        slow.assert_not_called()

    def test_junk_keys_do_not_throttle_the_shared_address(self):
        # scan review: implausible keys and fast misses cost nothing – any host-network app could send them endlessly
        # and lock every card's old key out
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        for _ in range(keys.SHARED_MAX_FAILS + 50):
            self.assertIsNone(keys.lookup("x", "172.30.32.1"))                  # implausible
            self.assertIsNone(keys.lookup("fp_unknown" + "k" * 30, "172.30.32.1"))   # no old keys: a fast miss
        self.assertFalse(keys._throttled("172.30.32.1"))
        db.run("INSERT INTO api_keys (name, hash) VALUES (?, ?)", "old", keys._old_hash("fe_oldkey123"))
        db.run("INSERT INTO api_keys (name, hash) VALUES (?, ?)", "other", "ab" * keys.LENGTH)   # stays an old key
        for _ in range(keys.SHARED_MAX_FAILS + 50):
            keys.lookup("x", "172.30.32.1")
        self.assertEqual(keys.lookup("fe_oldkey123", "172.30.32.1")["name"], "old")
        self.assertNotIn("172.30.32.1", keys._fails)
        keys.lookup("fe_oldkey999", "172.30.32.1")        # a miss that ran the slow hash: counted there
        self.assertEqual(len(keys._fails["172.30.32.1"]), 1)
        keys.lookup("x", "192.168.1.5")                   # any other address counts every unknown key
        self.assertEqual(len(keys._fails["192.168.1.5"]), 1)


class NasPicture(unittest.TestCase):
    """scan 2026-12-19 F20: a named pipe swapped in for a picture never blocks the request."""

    def test_opened_without_blocking(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, True))
        path = os.path.join(tmp, "1.jpg")
        with open(path, "wb") as f:
            f.write(b"jpeg")
        real, flags = os.open, []

        def opener(p, fl, *a, **k):
            flags.append(fl)
            return real(p, fl & ~0x40000000, *a, **k)
        with mock.patch("os.O_NONBLOCK", 0x40000000, create=True), mock.patch("os.open", opener), \
                mock.patch("os.set_blocking") as blocking:
            self.assertEqual(recipe_import.read_regular(path), b"jpeg")
        self.assertTrue(flags[0] & 0x40000000)
        self.assertIs(blocking.call_args[0][1], True)      # the real file reads blocking again: no short read (FUSE)

    def test_without_nonblock_nothing_to_undo(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, True))
        path = os.path.join(tmp, "1.jpg")
        with open(path, "wb") as f:
            f.write(b"jpeg")
        with mock.patch("os.O_NONBLOCK", 0, create=True), mock.patch("os.set_blocking") as blocking:
            self.assertEqual(recipe_import.read_regular(path), b"jpeg")
        blocking.assert_not_called()

    @unittest.skipUnless(hasattr(os, "mkfifo"), "named pipes: Linux")
    def test_a_named_pipe_is_refused_at_once(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, True))
        path = os.path.join(tmp, "1.jpg")
        os.mkfifo(path)
        out = []
        t = threading.Thread(target=lambda: out.append(self.assertRaises(OSError, recipe_import.read_regular, path)), daemon=True)
        t.start()
        t.join(5)
        self.assertFalse(t.is_alive())
        self.assertEqual(len(out), 1)


class NasBackupFolder(fw.Base):
    """scan 2026-12-19 F31: the backup folder is made and opened in the NAS folder as trusted, never through a link."""

    def setUp(self):
        super().setUp()
        self.nas = os.path.join(self.tmp, "nas")
        os.makedirs(self.nas)
        recipe_import.trust_nas(again=True, nas=self.nas)
        db.reconnect(os.path.join(self.tmp, "f.db"))
        self.addCleanup(db.reconnect, ":memory:")
        room = mock.patch.object(recipe_import, "free_mb", return_value=10 ** 9)
        room.start()
        self.addCleanup(room.stop)

    def test_made_inside_the_nas_folder(self):
        with mock.patch("builtins.print"):
            server._backup(self.nas, os.path.join(self.nas, "backup"), sqlite3)
        self.assertEqual(len(os.listdir(os.path.join(self.nas, "backup"))), 1)
        made = [c for c in self.fs.calls if c[0] == "mkdir" and c[1] == "backup"]
        self.assertEqual(len(made), 1)
        self.assertIsNotNone(made[0][2])                                         # relative to the folder opened step by step

    def test_a_nas_folder_swapped_for_a_link_gets_no_backup(self):
        self.fs.links.add(os.path.realpath(self.nas))
        with mock.patch.object(recipe_import, "write_safely") as wrote:
            server._backup(self.nas, os.path.join(self.nas, "backup"), sqlite3)
        wrote.assert_not_called()
        self.assertFalse(any(c[0] == "mkdir" and c[1] == "backup" for c in self.fs.calls))
        self.assertFalse(os.path.exists(os.path.join(self.nas, "backup")))
        self.assertEqual(self.fs.folders, {})                                    # nothing left open

    def test_path_way_makes_the_folder_by_path(self):
        with mock.patch.object(recipe_import, "DIR_FD", False), mock.patch("builtins.print"):
            server._backup(self.nas, os.path.join(self.nas, "backup"), sqlite3)
        self.assertEqual(len(os.listdir(os.path.join(self.nas, "backup"))), 1)

    def test_a_folder_handle_needs_dir_fd(self):
        # the backup goes through open_nas now: open_folder's own answer without dir_fd (Windows) is checked here
        with mock.patch.object(recipe_import, "DIR_FD", False):
            self.assertIsNone(recipe_import.open_folder(self.nas, "backup", readable=True))


class OpenFoodFactsQuantity(unittest.TestCase):
    """scan 2026-12-19 F35: a quantity that is no finite number is not taken from Open Food Facts."""

    def setUp(self):
        db.reconnect(":memory:")
        pantry.setup()

    def lookup(self, product):
        body = json.dumps({"status": 1, "product": dict(product_name="Milch", **product)}).encode()
        with mock.patch("urllib.request.urlopen", return_value=fw_answer(body)):
            return pantry.product("4006381333931")

    def test_non_finite_quantity(self):
        for q in ("inf", "nan", "1e400", float("inf"), "-5"):
            with self.subTest(q):
                p = self.lookup({"product_quantity": q, "product_quantity_unit": "g"})
                self.assertEqual((p["amount"], p["unit"], p["source"]), (1.0, "stk", "openfoodfacts"))
                json.dumps(p, allow_nan=False)
        p = self.lookup({"product_quantity": "500", "product_quantity_unit": "g"})
        self.assertEqual((p["amount"], p["unit"]), (500.0, "g"))
        p = self.lookup({"product_quantity": {"x": 1}, "product_quantity_unit": "g"})   # not a number at all: by hand
        self.assertEqual(p["source"], None)

    def test_odd_fields_are_taken_as_text(self):
        # scan review: anyone can edit Open Food Facts – a number or a list where text belongs is no 500
        p = self.lookup({"quantity": 500, "brands": ["Hof", "Markt"]})
        self.assertEqual((p["name"], p["brand"], p["amount"], p["unit"], p["source"]),
                         ("Milch", "Hof", 1.0, "stk", "openfoodfacts"))
        p = self.lookup({"quantity": ["500 g"], "brands": 7})
        self.assertEqual((p["brand"], p["amount"], p["unit"]), ("7", 500.0, "g"))
        body = json.dumps({"status": 1, "product": {"product_name": 1}}).encode()
        with mock.patch("urllib.request.urlopen", return_value=fw_answer(body)):
            self.assertEqual(pantry.product("4006381333931")["name"], "1")
        for answer in ({"status": 1, "product": "Milch"}, ["status", 1], {"status": 1, "product": {"brands": {"a": 1}}}):
            with self.subTest(answer), mock.patch("urllib.request.urlopen", return_value=fw_answer(json.dumps(answer).encode())):
                p = pantry.product("4006381333931")
                self.assertEqual((p["name"], p["amount"], p["unit"]), ("", 1.0, "stk"))


def fw_answer(body):
    class Answer(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    return Answer(body)


if __name__ == "__main__":
    unittest.main()
