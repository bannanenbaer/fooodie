# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-18 (CLAUDE-SECURITY-20261218-155104): bodies and keys at Home Assistant's address."""
import json
import re
import socket
import time
import unittest
from unittest import mock

import keys
from tests.test_http_api import A, LOCAL, Base, new_key

BIG = 5 * 1024 * 1024                                         # more than 4 MB


class HaCoreBodies(Base):
    """F19: Home Assistant's address without a key is an unknown caller: 4 MB at most, few bodies at a time."""

    def announced(self, path, length, headers=None):
        """Only the request head with a large Content-Length: the server answers before any body (sending 5 MB to a
        server that refused them breaks the pipe on Linux). -> (status, JSON answer)."""
        s = socket.create_connection((LOCAL, self.srv.server_address[1]), timeout=10)
        self.addCleanup(s.close)
        extra = "".join("%s: %s\r\n" % kv for kv in (headers or {}).items())
        s.sendall(("POST %s HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\nContent-Length: %d\r\n%s\r\n"
                   % (path, length, extra)).encode())
        data = b""
        while b"\r\n\r\n" not in data or len(data.split(b"\r\n\r\n", 1)[1]) < int(
                re.search(rb"Content-Length: (\d+)", data, re.I).group(1) if re.search(rb"Content-Length: (\d+)", data, re.I) else 0):
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
        head, body = data.split(b"\r\n\r\n", 1)
        return int(head.split()[1]), json.loads(body.decode() or "{}")

    def test_large_upload_needs_a_card_that_may_plan(self):
        with mock.patch.object(self.server, "HA_CORE", LOCAL):
            self.assertEqual(self.announced("/api/import", BIG)[0], 413)                    # no key: 4 MB
            k = new_key(A)
            raw = b'{"text": "' + b"x" * BIG + b'"}'
            body = self.call("/api/import", raw=raw, headers={"X-Fooodie-Key": k})[1]       # a card of a planner: read
            self.assertNotEqual(body.get("failed"), 413)
            # a card's errors come back as 200 with "failed" (rest_command keeps quiet about them): a wrong key, 4 MB
            body = self.announced("/api/import", BIG, {"X-Fooodie-Key": "fp_" + "z" * 40})[1]
            self.assertEqual(body["failed"], 413)
            body = self.announced("/api/import", BIG, {"X-Fooodie-Key": new_key(A, "shopping")})[1]   # no device key
            self.assertEqual(body["failed"], 413)
        with mock.patch.object(self.server, "HA_CORE", LOCAL), mock.patch.object(keys, "lookup", side_effect=keys.Throttled()):
            self.assertEqual(self.call("/api/import", raw=b"{}", headers={"X-Fooodie-Key": "fp_" + "z" * 40})[1]["failed"], 429)
        with mock.patch.object(self.server, "HA_CORE", LOCAL), mock.patch.object(keys, "lookup", side_effect=OSError()):
            self.assertEqual(self.call("/api/import", raw=b"{}", headers={"X-Fooodie-Key": "fp_" + "z" * 40})[1]["failed"], 503)

    def test_without_a_key_it_waits_in_the_anonymous_gate(self):
        with mock.patch.object(self.server, "HA_CORE", LOCAL), mock.patch.object(self.server, "_ANONYMOUS") as gate:
            gate.acquire.return_value = False
            self.assertEqual(self.call("/api/vote", {"x": 1})[0], 503)


class SlowBody(Base):
    """F14: a body sent a byte now and then loses its slot after BODY_TIME in all."""

    def test_slow_body_is_cut(self):
        k = new_key(A)
        with mock.patch.object(self.server, "BODY_TIME", 0.6):
            s = socket.create_connection((LOCAL, self.srv.server_address[1]), timeout=5)
            self.addCleanup(s.close)
            s.sendall(b"POST /api/vote HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n"
                      b"X-Api-Key: " + k.encode() + b"\r\nContent-Length: 50\r\n\r\n{")
            start = time.monotonic()
            for _ in range(3):                                   # a byte now and then, then nothing
                time.sleep(0.1)
                s.sendall(b" ")
            got = s.recv(200)
        self.assertIn(b"408", got)
        self.assertLess(time.monotonic() - start, 4)

    def test_a_client_gone_mid_body(self):
        handler = self.server.Handler.__new__(self.server.Handler)
        handler.timeout, handler.connection = 5, mock.Mock()
        handler.rfile = mock.Mock(read1=mock.Mock(side_effect=[b"ab", b""]))
        self.assertEqual(handler._body(10), b"ab")
        handler.rfile = mock.Mock(read1=mock.Mock(side_effect=TimeoutError()))
        self.assertEqual(handler._body(10), b"")
        with mock.patch.object(self.server, "BODY_TIME", -1):
            self.assertEqual(handler._body(10), b"")


class SharedKeys(unittest.TestCase):
    """F17: wrong keys from Home Assistant's shared address do not lock the old keys of every card."""

    def test_shared_address_is_not_throttled(self):
        keys._fails.clear()
        self.addCleanup(keys._fails.clear)
        for _ in range(keys.MAX_FAILS + 1):
            keys._failed("172.30.32.1")
            keys._failed("192.168.1.9")
        self.assertFalse(keys._throttled("172.30.32.1"))
        self.assertTrue(keys._throttled("192.168.1.9"))


if __name__ == "__main__":
    unittest.main()
