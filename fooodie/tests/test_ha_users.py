# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""ha_users: the small WebSocket client against a fake Home Assistant on 127.0.0.1 (handshake, masking, long frames,
fragments, ping, close), the user list, the token check and the check of voice assistant runs."""
import json
import socket
import struct
import threading
import time
import unittest
from unittest import mock

import ha_users


def frame(payload, opcode=1, fin=True):
    b = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    head = bytearray([(0x80 if fin else 0) | opcode])
    if len(b) < 126:
        head.append(len(b))
    elif len(b) < 65536:
        head += bytes([126]) + struct.pack(">H", len(b))
    else:
        head += bytes([127]) + struct.pack(">Q", len(b))
    return bytes(head) + b


class FakeHa:
    """WebSocket server: answers every client message with what `reply(message)` returns (list of raw frames)."""

    def __init__(self, reply, greeting=(), status=b"101 Switching Protocols"):
        self.reply, self.greeting, self.status, self.received = reply, list(greeting), status, []
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(5)
        self.url = "http://127.0.0.1:%d/api/websocket" % self.sock.getsockname()[1]
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        while True:
            try:
                c, _a = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._client, args=(c,), daemon=True).start()

    @staticmethod
    def _read(c, n):
        b = b""
        while len(b) < n:
            d = c.recv(n - len(b))
            if not d:
                raise ConnectionError()
            b += d
        return b

    def _client(self, c):
        try:
            head = b""
            while b"\r\n\r\n" not in head:
                head += c.recv(1024)
            if self.status is None:
                c.close()
                return
            c.sendall(b"HTTP/1.1 " + self.status + b"\r\nUpgrade: websocket\r\n\r\n")
            for g in self.greeting:
                c.sendall(g)
            while True:
                a, b = self._read(c, 2)
                n = b & 0x7F
                if n == 126:
                    n = struct.unpack(">H", self._read(c, 2))[0]
                elif n == 127:
                    n = struct.unpack(">Q", self._read(c, 8))[0]
                mask = self._read(c, 4)
                d = bytes(x ^ mask[i % 4] for i, x in enumerate(self._read(c, n)))
                if a & 0x0F == 10:                 # pong
                    self.received.append("pong")
                    continue
                m = json.loads(d)
                self.received.append(m)
                for out in self.reply(m):
                    c.sendall(out)
        except (ConnectionError, OSError, ValueError):
            pass
        finally:
            c.close()

    def close(self):
        self.sock.close()


def ha_script(users=None, auth_ok=True, me=None, traces=None, success=True):
    def reply(m):
        if m.get("type") == "auth":
            return [frame({"type": "auth_ok" if auth_ok else "auth_invalid"})]
        if m.get("type") == "config/auth/list":
            return [frame({"type": "event", "id": 99}), frame({"id": m["id"], "type": "result", "success": success,
                                                                "result": users, "error": "no admin"})]
        if m.get("type") == "auth/current_user":
            return [frame({"id": m["id"], "type": "result", "success": True, "result": me})]
        if m.get("type") == "trace/list":
            return [frame({"id": m["id"], "success": True, "result": traces["list"]})]
        if m.get("type") == "trace/get":
            return [frame({"id": m["id"], "success": True, "result": traces["runs"].get(m["run_id"])})]
        return []
    return reply


USERS = [{"id": "u1", "name": "Alex Example", "is_admin": True}, {"id": "u2", "name": "Sam Example", "group_ids": ["system-users"]},
         {"id": "u3", "name": "Supervisor", "is_owner": True, "system_generated": True},
         {"id": "u4", "name": "Old Example", "is_active": False}, {"id": "u5", "name": "Kim Example", "group_ids": ["system-admin"]}]


class Base(unittest.TestCase):
    def ha(self, reply, **kw):
        h = FakeHa(reply, **kw)
        self.addCleanup(h.close)
        return h

    def setUp(self):
        for p in (mock.patch.dict(ha_users._cache, {"ts": 0.0, "user": None}), mock.patch("ha.available", return_value=True),
                  mock.patch("ha.token", return_value="supervisor-token")):
            p.start()
            self.addCleanup(p.stop)


class WebSocket(Base):
    def test_frames_of_every_size_ping_and_fragments(self):
        big, huge = {"x": "a" * 300}, {"x": "b" * 70000}

        def reply(m):
            if m.get("type") == "echo":
                return [frame(b"", opcode=9), frame(b'{"part": ', fin=False), frame(b'1}', opcode=0), frame(big), frame(huge)]
            return []
        h = self.ha(reply, greeting=[frame({"type": "auth_required"})])
        ws = ha_users._WS(h.url)
        self.assertEqual(ws.receive(), {"type": "auth_required"})
        ws.send({"type": "echo", "pad": "p" * 200})
        ws.send({"type": "echo2", "pad": "p" * 70000})
        self.assertEqual(ws.receive(), {"part": 1})
        self.assertEqual(ws.receive(), big)
        self.assertEqual(ws.receive(), huge)
        for _i in range(100):                     # the fake HA reads the pong in its own thread
            if "pong" in h.received:
                break
            time.sleep(0.02)
        self.assertIn("pong", h.received)
        ws.to()
        ws.to()

    def test_close_and_refusal(self):
        h = self.ha(lambda m: [], greeting=[frame(b"", opcode=8)])
        ws = ha_users._WS(h.url)
        self.assertRaises(ConnectionError, ws.receive)
        ws.to()
        h = self.ha(lambda m: [], status=b"403 Forbidden")
        self.assertRaises(ConnectionError, ha_users._WS, h.url)
        h = self.ha(lambda m: [], status=None)
        self.assertRaises(ConnectionError, ha_users._WS, h.url)
        h = self.ha(lambda m: [])
        ws = ha_users._WS(h.url)
        h.close()
        ws.s.shutdown(socket.SHUT_RDWR)
        self.assertRaises(ConnectionError, ws.receive)
        ws.to()

    def test_only_the_supervisor(self):
        # no person's login is ever sent: the client only talks to the Supervisor proxy (localhost for the tests)
        for url in ("https://ha.example:8123/api/websocket", "http://homeassistant:8123/api/websocket", "wss://x/y"):
            with self.subTest(url):
                self.assertRaises(ValueError, ha_users._WS, url)


class Users(Base):
    def test_admins_people_and_cache(self):
        h = self.ha(ha_script(USERS), greeting=[frame({"type": "auth_required"})])
        with mock.patch.object(ha_users, "URL", h.url):
            self.assertEqual(ha_users.admins(), ["Alex Example", "Kim Example"])
            self.assertEqual(ha_users.people(), ["Alex Example", "Kim Example", "Sam Example"])
            self.assertTrue(ha_users.is_ha_admin("u1"))
            self.assertFalse(ha_users.is_ha_admin("u2"))
            self.assertTrue(ha_users.is_ha_admin(None, "Kim Example"))
            self.assertFalse(ha_users.is_ha_admin("nobody"))
            self.assertIsNone(ha_users.is_ha_admin(None))
        self.assertEqual(h.received[0], {"type": "auth", "access_token": "supervisor-token"})
        self.assertEqual(sum(1 for m in h.received if isinstance(m, dict) and m.get("type") == "config/auth/list"), 1)   # cached

    def test_refused_and_not_available(self):
        for name, script in (("auth refused", ha_script(USERS, auth_ok=False)), ("list fails", ha_script(USERS, success=False))):
            with self.subTest(name):
                h = self.ha(script, greeting=[frame({"type": "auth_required"})])
                ha_users._cache.update(ts=0.0, user=None)
                with mock.patch.object(ha_users, "URL", h.url), mock.patch("builtins.print"):
                    self.assertIsNone(ha_users.user())
        ha_users._cache.update(ts=0.0, user=None)
        with mock.patch("ha.available", return_value=False):
            self.assertIsNone(ha_users.user())
            self.assertIsNone(ha_users.is_ha_admin("u1"))


class CallEvents(Base):
    NONCE = "fn_" + "Q" * 32

    def setUp(self):
        super().setUp()
        ha_users._calls.clear()
        self.addCleanup(ha_users._calls.clear)

    def test_card_calls_are_remembered_from_the_event_stream(self):
        card = {"type": "event", "event": {"context": {"id": "c", "user_id": "u1", "parent_id": None},
                                           "data": {"domain": "rest_command", "service": "fooodie_post",
                                                    "service_data": {"path": "device", "data": {"nonce": self.NONCE}}}}}
        other = {"type": "event", "event": {"context": {"user_id": "u2"}, "data": {"domain": "light", "service": "turn_on"}}}

        def reply(m):
            if m.get("type") == "auth":
                return [frame({"type": "auth_ok"})]
            if m.get("type") == "subscribe_events":
                return [frame({"id": m["id"], "type": "result", "success": True}), frame(other), frame(card), frame(b"", opcode=8)]
            return []
        h = self.ha(reply, greeting=[frame({"type": "auth_required"})])
        self.assertRaises(ConnectionError, ha_users._watch_once, h.url)       # ends when HA closes the stream
        self.assertIn({"id": 1, "type": "subscribe_events", "event_type": "call_service"}, h.received)
        self.assertEqual(list(ha_users._calls), [self.NONCE])
        with mock.patch.object(ha_users, "user", return_value=USERS):
            self.assertEqual(ha_users.caller(self.NONCE, wait=0), "Alex Example")

    def test_refused_stream(self):
        h = self.ha(lambda m: [frame({"type": "auth_invalid"})] if m.get("type") == "auth" else [],
                    greeting=[frame({"type": "auth_required"})])
        self.assertRaises(PermissionError, ha_users._watch_once, h.url)


class VoiceRuns(Base):
    TRACES = {"list": [{"run_id": "r1", "timestamp": {"start": "2026-12-01"}}, {"run_id": "r2", "timestamp": {"start": "2026-12-02"}},
                       {"run_id": "r3", "timestamp": {"start": "2026-11-30"}}, {"run_id": "r4", "timestamp": {"start": "2026-11-29"}}],
              "runs": {"r2": {"context": {"id": "ctx-2"}, "trace": {"action/0": [], "trigger/0": [
                  {"changed_variables": {"trigger": {"platform": "conversation", "id": "meal", "slots": {"day": "heute"},
                                                     "user_input": {"context": {"user_id": "u1"}}}}}]}},
                       "r1": {"context": {"id": "ctx-1"}, "trace": {}},
                       "r3": {"context": {"id": "ctx-3"}, "trace": {"trigger/0": [         # automation.trigger by hand
                           {"changed_variables": {"trigger": {"platform": None}}}]}},
                       "r4": {"context": {"id": "ctx-4"}, "trace": {"trigger/0": [         # a satellite: nobody logged in
                           {"changed_variables": {"trigger": {"platform": "conversation", "id": "week",
                                                              "user_input": {"context": {}}}}}]}}}}

    def test_run_is_found_with_its_speaker(self):
        ha_users._used_runs.clear()
        self.addCleanup(ha_users._used_runs.clear)
        h = self.ha(ha_script(traces=self.TRACES), greeting=[frame({"type": "auth_required"})])
        with mock.patch.object(ha_users, "URL", h.url):
            self.assertIsNone(ha_users.run("auto1", "ctx-2"))          # started days ago: too old (F8)
        h = self.ha(ha_script(traces=self.TRACES), greeting=[frame({"type": "auth_required"})])
        with mock.patch.object(ha_users, "URL", h.url), mock.patch.object(ha_users, "_run_fresh", return_value=True):
            self.assertEqual(ha_users.run("auto1", "ctx-2"), {"user_id": "u1", "intent": "meal", "slots": {"day": "heute"}})
            self.assertIsNone(ha_users.run("auto1", "ctx-2"))          # a run counts only once (F8)
            self.assertIsNone(ha_users.run("auto1", "ctx-1"))          # no trigger step: nothing was said
            self.assertIsNone(ha_users.run("auto1", "ctx-3"))          # started by hand: nobody spoke (F4, F23)
            self.assertEqual(ha_users.run("auto1", "ctx-4"), {"user_id": None, "intent": "week", "slots": {}})
            self.assertIsNone(ha_users.run("auto1", "ctx-unknown"))
        ha_users._used_runs.clear()
        self.assertIsNone(ha_users.run("auto1", ""))
        h2 = self.ha(ha_script(auth_ok=False), greeting=[frame({"type": "auth_required"})])
        with mock.patch.object(ha_users, "URL", h2.url):
            self.assertIsNone(ha_users.run("auto1", "ctx-2"))
        h3 = self.ha(lambda m: [frame(b"", opcode=8)] if m.get("type") != "auth" else [frame({"type": "auth_ok"})],
                     greeting=[frame({"type": "auth_required"})])
        with mock.patch.object(ha_users, "URL", h3.url), mock.patch("builtins.print"):
            self.assertIsNone(ha_users.run("auto1", "ctx-2"))


class FreshRuns(unittest.TestCase):
    def test_run_age(self):
        import datetime as dt
        now = dt.datetime.now(dt.timezone.utc)
        self.assertTrue(ha_users._run_fresh({"timestamp": {"start": now.isoformat()}}))
        self.assertTrue(ha_users._run_fresh({"timestamp": {"start": now.replace(tzinfo=None).isoformat()}}))
        self.assertFalse(ha_users._run_fresh({"timestamp": {"start": (now - dt.timedelta(minutes=5)).isoformat()}}))
        self.assertFalse(ha_users._run_fresh({"timestamp": {"start": "rubbish"}}))
        self.assertFalse(ha_users._run_fresh({}))


if __name__ == "__main__":
    unittest.main()
