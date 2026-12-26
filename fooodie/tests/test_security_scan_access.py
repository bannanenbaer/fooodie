# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-12, server and access: no lockout of cards through HA's shared address (F18), a deadline
for request headers and a connection limit (F19), view-only people neither fill the list nor take from the pantry
(F21, F29), and large uploads only for keys of people who may plan (F25)."""
import io
import os
import socket
import time
import unittest
from unittest import mock

import api
import plan
from tests.test_http_api import LOCAL, OUTSIDER, A, B, Base, new_key


class ViewOnlyPeople(Base):
    def test_a_view_only_person_does_not_fill_the_list_or_scan(self):
        for path, data in (("/api/shopping/barcode", {"code": "4006381333931"}), ("/api/shopping/fill", {"days": 2})):
            with self.subTest(path):
                code, res = self.ingress(OUTSIDER, path, data, admin=False)
                self.assertEqual(code, 400, res)                      # view only (F21, F29)
                self.assertIn(OUTSIDER, res["error"])
                code, res = self.as_device(OUTSIDER, path, data, method="POST")
                self.assertEqual(code, 400, res)                      # the same with a device key

    def test_planners_and_automations_still_scan(self):
        with mock.patch("api.barcode_scan", return_value={"ok": True}) as scan, \
                mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}):       # scanning is part of the pantry
            self.assertEqual(self.ingress(A, "/api/shopping/barcode", {"code": "4006381333931"}, admin=False)[0], 200)
            self.assertEqual(self.as_key(new_key(A, "full"), "/api/shopping/barcode", {"code": "4006381333931"})[0], 200)
            self.assertEqual(self.as_key(new_key(OUTSIDER, "shopping"), "/api/shopping/barcode", {"code": "4006381333931"})[0],
                             200)                                     # an automation's key keeps working
        self.assertEqual(scan.call_count, 3)


class Uploads(Base):
    def big(self, headers):
        """A POST that announces a 30 MB import: refused or let through before any byte of the body is read."""
        s = socket.create_connection((LOCAL, self.srv.server_address[1]), timeout=10)
        self.addCleanup(s.close)
        head = ("POST /api/import HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n"
                "Content-Length: %d\r\nExpect: 100-continue\r\n" % (30 * 1024 * 1024))
        s.sendall((head + "".join("%s: %s\r\n" % kv for kv in headers.items()) + "\r\n").encode())
        line = b""
        while b"\r\n" not in line and len(line) < 1000:   # TCP keeps no message boundaries: read the whole status line
            more = s.recv(200)
            if not more:
                break
            line += more
        return line.split(b"\r\n", 1)[0].split(b" ")[1]

    def test_large_uploads_only_for_keys_of_people_who_may_plan(self):
        self.assertEqual(self.big({"X-Api-Key": new_key(OUTSIDER)}), b"413")         # a view-only device key (F25)
        self.assertEqual(self.big({"X-Api-Key": new_key(A)}), b"100")                # a planner's: go on
        self.assertEqual(self.big({"X-Api-Key": new_key(B, "full")}), b"100")      # (another person's slots are their own)


class FillLock(unittest.TestCase):
    def test_a_fill_that_hangs_does_not_hold_every_request(self):
        c = api.Caller(A, "u1")
        api._FILL_LOCK.acquire()
        self.addCleanup(api._FILL_LOCK.release)
        with mock.patch.object(api, "FILL_WAIT", 0.05), mock.patch.object(plan, "voters", return_value=[A]), \
                self.assertRaises(plan.Unavailable):
            api.route(c, "POST", "/shopping/fill", {}, {"days": 2})


class Connections(Base):
    def test_headers_sent_byte_by_byte_are_cut_off(self):
        with mock.patch.object(self.server, "HEADER_TIME", 0.5):
            s = socket.create_connection((LOCAL, self.srv.server_address[1]), timeout=5)
            self.addCleanup(s.close)
            start = time.monotonic()
            got = b"x"
            try:
                for b in b"GET /api/status HTTP/1.1\r\nHost: 127.0.0.1\r\nX-A: " + b"a" * 100:
                    s.sendall(bytes([b]))
                    time.sleep(0.05)
                got = s.recv(100)
            except OSError:
                got = b""
        self.assertEqual(got, b"")                                     # closed: no thread held for ever (F19)
        self.assertLess(time.monotonic() - start, 4)
        handler = self.server.Handler.__new__(self.server.Handler)
        handler.connection = mock.Mock(shutdown=mock.Mock(side_effect=OSError("already closed")))
        handler._cut()                                                 # the client hung up first: nothing to cut

    def test_a_request_cut_at_the_deadline_is_not_run(self):
        """On Linux the cut ends the stream, and the parser takes that end for the end of the headers: a request with
        a key and a Content-Length but no empty line would run with an empty body. Cut at the deadline: nothing runs."""
        def parsed(late):
            handler = self.server.Handler.__new__(self.server.Handler)
            handler.rfile = io.BytesIO(b"Host: 127.0.0.1\r\nContent-Length: 2\r\n")   # then the end of the stream
            handler.raw_requestline = b"POST /api/shopping/fill HTTP/1.1\r\n"
            handler.connection, handler.timeout, handler._headers_watch = mock.Mock(), 5, mock.Mock()
            handler.request_version, handler.close_connection, handler._late = "HTTP/0.9", False, late
            return handler.parse_request(), handler.close_connection
        self.assertEqual(parsed(late=False), (True, False))                    # the parser does accept it
        self.assertEqual(parsed(late=True), (False, True))                     # but not once the deadline cut it

    def test_connections_beyond_the_limit_are_closed_at_once(self):
        srv = self.server.Server((LOCAL, 0), self.server.Handler)
        self.addCleanup(srv.server_close)
        for _ in range(self.server.MAX_CONNECTIONS):
            srv._slots.acquire()
        request = mock.Mock()
        with mock.patch.object(srv, "shutdown_request") as shut, mock.patch("threading.Thread") as thread:
            srv.process_request(request, ("10.0.0.1", 1))
        shut.assert_called_once_with(request)
        thread.assert_not_called()
        srv._slots.release()
        with mock.patch("threading.Thread", side_effect=RuntimeError("can't start new thread")), \
                self.assertRaises(RuntimeError):
            srv.process_request(request, ("10.0.0.1", 1))
        self.assertTrue(srv._slots.acquire(blocking=False))           # the slot came back
        srv._slots.release()
        self.assertTrue(srv._take("10.0.0.1"))                          # as process_request does before the thread
        with mock.patch.object(srv, "finish_request"), mock.patch.object(srv, "shutdown_request"):
            srv.process_request_thread(request, ("10.0.0.1", 1))
        self.assertTrue(srv._slots.acquire(blocking=False))           # released after the connection
        self.assertEqual(srv._per_address, {})

    def test_one_address_cannot_take_every_slot(self):
        # F1: at most PER_ADDRESS connections from one address, and a reserve only the sidebar (Supervisor) may use
        srv = self.server.Server((LOCAL, 0), self.server.Handler)
        self.addCleanup(srv.server_close)
        taken = [srv._take("172.30.33.5") for _ in range(self.server.PER_ADDRESS + 1)]
        self.assertEqual(taken.count(True), self.server.PER_ADDRESS)
        others = 0
        while srv._take("10.0.%d.%d" % divmod(others, 250)):
            others += 1
        self.assertEqual(others + self.server.PER_ADDRESS, self.server.MAX_CONNECTIONS - self.server.SUPERVISOR_RESERVE
                         - self.server.PER_ADDRESS)                             # (as many are kept for Home Assistant Core)
        for _ in range(self.server.SUPERVISOR_RESERVE):
            self.assertTrue(srv._take(self.server.SUPERVISOR))      # the sidebar still gets in
        self.assertFalse(srv._take(self.server.SUPERVISOR))         # all slots in use
        srv._give("172.30.33.5")
        self.assertTrue(srv._take(self.server.SUPERVISOR))
        self.assertEqual(srv._per_address[self.server.SUPERVISOR], self.server.SUPERVISOR_RESERVE + 1)


class SharedAddressLockout(unittest.TestCase):
    def test_bad_keys_from_ha_do_not_lock_out_a_card_without_old_keys(self):
        import db
        import keys
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        keys._fails.clear()
        self.addCleanup(keys._fails.clear)
        for i in range(keys.MAX_FAILS + 5):
            self.assertIsNone(keys.lookup("fp_bad%040d" % i, "172.30.32.1"))
        self.assertIsNone(keys.lookup("fp_expired_card" + "k" * 30, "172.30.32.1"))   # "key gone", not 429 (F18)


if __name__ == "__main__":
    unittest.main()
