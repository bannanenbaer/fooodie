# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""HTTP endpoints of server.py: who may do what (confirmed device, API key, Ingress sidebar, HA core, SYSTEM paths)
and the error cases. Home Assistant, the AI and the network are mocked – nothing leaves the machine."""
import base64
import errno
import datetime as dt
import http.client
import io
import json
import os
import pathlib
import secrets
import shutil
import sqlite3
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from unittest import mock

import api
import db
import keys
import pantry
import plan
import recipe_import

NAMES = os.environ["FOOODIE_VOTERS"]

A, B, C = NAMES.split(",")[:3]
OUTSIDER = "Guest Example"
LOCAL = "127.0.0.1"


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


def new_key(who, permission="person"):
    raw = ("fp_" if permission == "person" else "fe_") + secrets.token_urlsafe(16)
    db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES (?,?,?,?,?,?)",
           "Test", keys.key_hash(raw), who, permission, time.time(), keys.fast_hash(raw))
    return raw


def jpeg(width=40, height=30):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (width, height), (200, 120, 40)).save(b, "JPEG")
    return b.getvalue()


class Base(unittest.TestCase):
    """A real HTTP server on 127.0.0.1 – the Supervisor/HA addresses are bent to 127.0.0.1 where a test needs them."""

    @classmethod
    def setUpClass(cls):
        import preferences
        import recipe_import
        import server
        cls.server = server
        cls.tmp = tempfile.mkdtemp(prefix="fooodie_http_")
        cls._patches = [mock.patch.object(recipe_import, "IMAGES", os.path.join(cls.tmp, "images")),
                        mock.patch.object(preferences, "KEY", os.path.join(cls.tmp, "preferences.key")),
                        mock.patch.object(server.api, "UPLOADS", os.path.join(cls.tmp, "uploads"))]
        for p in cls._patches:
            p.start()
        cls.srv = server.Server((LOCAL, 0), server.Handler)          # as in the app: hang-ups are no error
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d" % cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        for p in cls._patches:
            p.stop()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        db.reconnect(":memory:")
        keys.forget()
        env = {"FOOODIE_VOTERS": NAMES, "ADMINS": A, "FOOODIE_ONLY_LISTED_USERS": "false", "FOOODIE_READ_ONLY": ""}
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(self.server.api._round.update, active=False)
        shutil.rmtree(os.path.join(self.tmp, "images"), ignore_errors=True)
        pantry.setup()
        ha = mock.patch("ha.available", return_value=False)
        ha.start()
        self.addCleanup(ha.stop)

    # ---- helpers
    def call(self, path, data=None, headers=None, method=None, raw=None, content_type="application/json"):
        """A body whose Content-Length is given is only announced: the server closes the connection when it refuses one
        unread, and the answer could be lost with it while the body is still being sent."""
        body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
        h = {"Content-Type": content_type} if body is not None else {}
        h.update(headers or {})
        if "Content-Length" in h:
            body, method = None, "POST"
        req = urllib.request.Request(self.url + path, body, h, method=method)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, self._decode(r)
        except urllib.error.HTTPError as e:
            return e.code, self._decode(e)

    @staticmethod
    def _decode(r):
        b = r.read()
        if (r.headers.get("Content-Type") or "").startswith("application/json"):
            return json.loads(b.decode())
        return b

    def as_device(self, who, path, data=None, **kw):
        """Dashboard card of a confirmed device: key in the body (POST) or in the query (GET)."""
        k = new_key(who)
        if data is None and kw.get("method") != "POST":
            return self.call(path + ("&" if "?" in path else "?") + "key=" + k, **kw)
        return self.call(path, dict(data or {}, key=k), **kw)

    def as_key(self, key, path, data=None, bearer=False, **kw):
        h = {"Authorization": "Bearer " + key} if bearer else {"X-Api-Key": key}
        return self.call(path, data, headers=h, **kw)

    def ingress(self, who, path, data=None, admin=True, user_id="u1", **kw):
        """Sidebar: the request comes from the Supervisor with the logged-in HA user in the header."""
        h = {"X-Remote-User-Display-Name": who, "X-Remote-User-Id": user_id}
        h.update(kw.pop("headers", {}))
        with mock.patch.object(self.server, "SUPERVISOR", LOCAL), \
                mock.patch("ha_users.is_ha_admin", return_value=admin):
            return self.call(path, data, headers=h, **kw)

    def from_ha(self, path, data=None, **kw):
        """HA itself (rest_command of dashboard cards, automations)."""
        with mock.patch.object(self.server, "HA_CORE", LOCAL):
            return self.call(path, data, **kw)

    def recipe(self, title="Linsen", ingr=("200 g Linsen", "1 Zwiebel"), **extra):
        return db.save_recipe(dict({"title": title, "ingredients": list(ingr), "steps": ["Kochen."]}, **extra))


class Access(Base):
    def test_pages_carry_an_etag_and_an_unchanged_one_is_not_sent_again(self):
        for path in ("/card.js", "/"):
            with urllib.request.urlopen(self.url + path) as r:
                tag, body = r.headers["ETag"], r.read()
            self.assertTrue(tag.startswith('"') and body)
            req = urllib.request.Request(self.url + path, headers={"If-None-Match": 'W/"other", W/' + tag})
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(req)
            self.assertEqual((e.exception.code, e.exception.headers["ETag"]), (304, tag))   # the browser keeps its copy
            e.exception.close()
            req = urllib.request.Request(self.url + path, headers={"If-None-Match": "*"})   # any version will do
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(req)
            self.assertEqual(e.exception.code, 304)
            e.exception.close()
            for other in ('"other"', '"foo,*,bar"'):                              # a * inside a tag is no wildcard
                req = urllib.request.Request(self.url + path, headers={"If-None-Match": other})
                with urllib.request.urlopen(req) as r:
                    self.assertEqual((r.status, r.read()), (200, body))

    def test_a_page_is_read_again_only_when_it_changed(self):
        folder = tempfile.mkdtemp(prefix="fooodie_page_")
        self.addCleanup(shutil.rmtree, folder, True)
        name = os.path.join(folder, "page.js")
        with open(name, "w", encoding="utf-8") as f:
            f.write("one")
        with mock.patch.dict(self.server._PAGES, clear=True):
            b, tag = self.server._page_bytes(name)
            with mock.patch("pathlib.Path.read_bytes", side_effect=AssertionError("read again")):
                self.assertEqual(self.server._page_bytes(name), (b, tag))               # unchanged: from memory
            with open(name, "w", encoding="utf-8") as f:
                f.write("two, longer")                                                    # an app update
            b2, tag2 = self.server._page_bytes(name)
        self.assertEqual((b, b2), (b"one", b"two, longer"))
        self.assertNotEqual(tag, tag2)

    def test_unknown_host_is_refused(self):
        self.assertEqual(self.call("/api/status", headers={"Host": "evil.example"})[0], 403)

    def test_server_header_names_no_python_version(self):
        for headers in ({}, {"Host": "evil.example"}):           # an answer and a refusal
            req = urllib.request.Request(self.url + "/api/status", headers=headers)
            try:
                with urllib.request.urlopen(req) as r:
                    server = r.headers["Server"]
            except urllib.error.HTTPError as e:
                server = e.headers["Server"]
                e.close()
            self.assertEqual(server, "fooodie/1")

    def test_page_card_and_status(self):
        code, page = self.call("/")
        self.assertEqual(code, 200)
        self.assertIn(b"<", page)
        self.assertEqual(self.call("/card.js")[0], 200)
        self.assertEqual(self.call("/index.html")[0], 200)
        code, s = self.call("/api/status")
        self.assertTrue(s["ok"])
        self.assertEqual(s["recipes"], 0)
        self.assertIsNone(self.call("/api/me")[1]["who"])
        self.assertEqual(self.call("/api/gibtsnicht")[0], 404)
        self.assertEqual(self.call("/api/status", method="OPTIONS")[0], 204)

    def test_legacy_path_and_query_still_work(self):
        self.assertEqual(self.call("/api/plan?tage=2")[0], 200)

    def test_post_needs_json_and_own_origin(self):
        self.assertEqual(self.call("/api/remember", raw=b"x=1", content_type="application/x-www-form-urlencoded")[0], 415)
        self.assertEqual(self.call("/api/remember", {"name": "view"}, headers={"Origin": "https://evil.example"})[0], 403)
        self.assertEqual(self.call("/api/remember", raw=b"{nope")[0], 400)
        self.assertEqual(self.call("/api/remember", raw=b"x", headers={"Content-Length": "abc"})[0], 400)

    def test_json_as_text_from_rest_command(self):
        inner = json.dumps({"name": "view", "value": "list", "key": new_key(A)})
        self.assertEqual(self.call("/api/remember", raw=json.dumps(inner).encode()), (200, {"ok": True}))

    def test_not_confirmed_cannot_change(self):
        rid = self.recipe()
        code, v = self.call("/api/suggestion", {"who": A, "date": day_in(1), "recipe_id": rid})
        self.assertEqual(code, 400)
        code, v = self.as_device(OUTSIDER, "/api/suggestion", {"date": day_in(1), "recipe_id": rid})
        self.assertEqual(code, 400)            # confirmed, but not a voter

    def test_home_network_only_with_key(self):
        with mock.patch("settings.value", side_effect=lambda k: "only_with_key" if k == "home_network_write" else None), \
                mock.patch.dict(os.environ, {"FOOODIE_LOCAL_TEST": ""}):
            self.assertEqual(self.call("/api/remember", {"name": "view"})[0], 403)
            raw = new_key(A, "full")
            self.assertEqual(self.as_key(raw, "/api/remember", {"name": "view", "value": "list"})[0], 200)

    def test_api_keys(self):
        full, read = new_key(A, "full"), new_key("", "read")
        self.assertEqual(self.as_key("fe_wrong", "/api/status")[0], 401)
        self.assertEqual(self.as_key("fe_wrong", "/api/remember", {"name": "view"})[0], 401)
        self.assertEqual(self.as_key(read, "/api/remember", {"name": "view", "value": "x"})[0], 403)
        self.assertEqual(self.as_key(read, "/api/plan?days=2")[0], 200)
        code, v = self.as_key(full, "/api/remember", {"name": "view", "value": "list"}, bearer=True)
        self.assertEqual((code, v), (200, {"ok": True}))
        self.assertEqual(self.as_key(full, "/api/remember")[1], {"view": "list"})
        self.assertIsNotNone(db.one("SELECT last_used FROM api_keys WHERE who=?", A)["last_used"])

    def test_last_used_is_written_at_most_once_an_hour(self):
        full = new_key(A, "full")
        lately = time.time() - 60
        db.run("UPDATE api_keys SET last_used=? WHERE who=?", lately, A)
        self.assertEqual(self.as_key(full, "/api/plan?days=2")[0], 200)
        self.assertEqual(db.one("SELECT last_used FROM api_keys WHERE who=?", A)["last_used"], lately)   # no write
        long_ago = time.time() - self.server.LAST_USED_STEP - 1
        db.run("UPDATE api_keys SET last_used=? WHERE who=?", long_ago, A)
        self.assertEqual(self.as_key(full, "/api/plan?days=2")[0], 200)
        self.assertGreater(db.one("SELECT last_used FROM api_keys WHERE who=?", A)["last_used"], lately)  # renewed
        device = new_key(B)
        lagging = time.time() - self.server.DEVICE_DAYS * 86400 - self.server.LAST_USED_STEP / 2
        db.run("UPDATE api_keys SET last_used=? WHERE who=?", lagging, B)   # used within the days, written an hour before
        self.assertFalse(self.server.device_expired(db.one("SELECT * FROM api_keys WHERE who=?", B)))
        self.assertEqual(self.from_ha("/api/status", headers={"X-Fooodie-Key": device})[0], 200)

    def test_bearer_from_ha_is_not_an_api_key(self):
        # HA and the Supervisor send their own Authorization – it must neither count nor fail
        code, _v = self.from_ha("/api/status", headers={"Authorization": "Bearer ha-internal"})
        self.assertEqual(code, 200)

    def test_only_listed_users(self):
        with mock.patch.dict(os.environ, {"FOOODIE_ONLY_LISTED_USERS": "true"}):
            self.assertEqual(self.call("/api/plan?days=1")[0], 200)                 # open GET
            self.assertEqual(self.call("/api/recipes")[0], 403)                     # closed without a device
            self.assertEqual(self.as_device(OUTSIDER, "/api/recipes")[0], 403)
            self.assertEqual(self.as_device(A, "/api/recipes")[0], 200)
            self.assertEqual(self.ingress(OUTSIDER, "/api/recipes")[0], 403)
            self.assertEqual(self.ingress(OUTSIDER, "/api/status")[0], 200)
            self.assertEqual(self.ingress(A, "/api/recipes")[0], 200)

    def test_cors(self):
        h = {"Origin": "http://127.0.0.1:8123"}
        req = urllib.request.Request(self.url + "/api/status", headers=h)
        with urllib.request.urlopen(req) as r:
            self.assertEqual(r.headers.get("Access-Control-Allow-Origin"), "http://127.0.0.1:8123")
        req = urllib.request.Request(self.url + "/api/status", headers={"Origin": "http://[bad"})
        with urllib.request.urlopen(req) as r:
            self.assertIsNone(r.headers.get("Access-Control-Allow-Origin"))

    def test_errors_become_json(self):
        with mock.patch("plan.overview", side_effect=KeyError("x")):
            self.assertEqual(self.call("/api/plan")[0], 400)
        with mock.patch("plan.overview", side_effect=ValueError("x")):
            self.assertEqual(self.call("/api/plan")[0], 400)
        with mock.patch("plan.overview", side_effect=RuntimeError("boom")), mock.patch("traceback.print_exc"):
            self.assertEqual(self.call("/api/plan")[0], 500)


CHUNKED = b"2\r\n{}\r\n0\r\n\r\n"           # a chunked body “{}”: the server reads Content-Length only


class KeepAlive(Base):
    """HTTP/1.1: one connection serves several requests; a body that was not read ends it (#88)."""

    def connect(self):
        c = http.client.HTTPConnection(LOCAL, self.srv.server_address[1], timeout=10)
        self.addCleanup(c.close)
        return c

    def test_two_requests_on_one_connection(self):
        c = self.connect()
        c.request("GET", "/api/status")
        r = c.getresponse()
        r.read()
        sock = c.sock
        self.assertIsNotNone(sock)                                    # kept open after the answer
        c.request("GET", "/api/status")
        r2 = c.getresponse()
        r2.read()
        self.assertEqual((r.status, r2.status, r.version, r2.version), (200, 200, 11, 11))
        self.assertIs(c.sock, sock)                                   # the same connection
        self.assertIsNone(r2.getheader("Connection"))

    def raw(self, request):
        """Send bytes on a socket of its own and read until the server closes it (a timeout fails the test)."""
        import socket
        with socket.create_connection((LOCAL, self.srv.server_address[1]), timeout=10) as s:
            s.sendall(request)
            answer = b""
            while chunk := s.recv(4096):
                answer += chunk
        return answer

    def test_a_body_refused_unread_closes_the_connection(self):
        head = b"POST /api/remember HTTP/1.1\r\nHost: 127.0.0.1\r\n"
        for request in (head + b"Content-Type: text/plain\r\nContent-Length: 8\r\n\r\n" + b'{"x": 1}',     # refused: JSON only
                        head + b"Content-Type: application/json\r\nTransfer-Encoding: chunked\r\n\r\n" + CHUNKED,
                        head + b"Content-Type: application/json\r\nContent-Length: x\r\n\r\n",
                        head + b"Content-Type: application/json\r\nContent-Length: \xc2\xb2\r\n\r\n",     # “²”: no plain number
                        head + b"Content-Type: application/json\r\nContent-Length: +2\r\n\r\n{}",       # int() would take these
                        head + b"Content-Type: application/json\r\nContent-Length: 0_2\r\n\r\n{}",
                        head + b"Content-Type: application/json\r\nContent-Length: " + b"9" * 5000 + b"\r\n\r\n",   # too long
                        head + b"Content-Type: application/json\r\nContent-Length: 1\r\nTransfer-Encoding:\r\n\r\nx",   # read, yet
                        b"GET /api/status HTTP/1.1\r\nTransfer-Encoding:\r\n\r\nGET /api/status HTTP/1.1\r\n\r\n",
                        b"GET /api/status HTTP/1.1\r\nContent-Length: 2\r\n\r\n{}",
                        # a broken header line hides the length behind it from the parser
                        b"GET /api/status HTTP/1.1\r\nBroken line\r\nContent-Length: 2\r\n\r\n{}",
                        head + b"Content-Type: application/json\r\nContent-Length: 2\r\nBroken line\r\n\r\n{}"):
            with self.subTest(request[:90]):
                answer = self.raw(request)                               # returns only once the server hung up
                self.assertIn(b"\r\nConnection: close\r\n", answer)
                self.assertEqual(answer.count(b"HTTP/1.1 "), 1)          # the unread bytes were no second request

    def test_conflicting_lengths_are_refused_and_end_the_connection(self):
        answer = self.raw(b"GET /api/status HTTP/1.1\r\nContent-Length: 0\r\nContent-Length: 45\r\n\r\n"
                          b"GET /api/status HTTP/1.1\r\n\r\n")
        self.assertTrue(answer.startswith(b"HTTP/1.1 400"))
        self.assertEqual(answer.count(b"HTTP/1.1 "), 1)                  # the bytes behind it were no second request

    def test_the_same_length_twice_is_one_length(self):
        answer = self.raw(b"GET /api/status HTTP/1.1\r\nContent-Length: 0\r\nContent-Length: 0\r\n\r\n"
                          b"GET /api/status HTTP/1.1\r\nConnection: close\r\n\r\n")
        self.assertEqual(answer.count(b"HTTP/1.1 200"), 2)               # kept: both requests answered

    def test_a_read_body_keeps_the_connection(self):
        c = self.connect()
        c.request("POST", "/api/remember", body=json.dumps({"name": "x"}), headers={"Content-Type": "application/json"})
        r = c.getresponse()
        r.read()
        sock = c.sock
        self.assertIsNotNone(sock)
        self.assertIsNone(r.getheader("Connection"))
        c.request("GET", "/api/status")
        self.assertEqual(c.getresponse().status, 200)
        self.assertIs(c.sock, sock)                                   # the GET came on the POST's connection

    def test_an_idle_connection_is_closed_and_a_204_has_no_length(self):
        import server
        with mock.patch.object(server, "KEEP_ALIVE", 0.2):
            c = self.connect()
            c.request("OPTIONS", "/api/status")
            r = c.getresponse()
            r.read()
            self.assertEqual((r.status, r.getheader("Content-Length")), (204, None))
            c.sock.settimeout(1.0)                                    # closed within the idle time, not 10 s later
            self.assertEqual(c.sock.recv(10), b"")                   # idle too long: closed by the server

    def test_100_continue_only_after_the_checks(self):
        import socket

        def ask(content_type):
            with socket.create_connection((LOCAL, self.srv.server_address[1]), timeout=10) as s:
                s.sendall(b"POST /api/remember HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: " + content_type +
                          b"\r\nContent-Length: 13\r\nExpect: 100-continue\r\nConnection: close\r\n\r\n")
                early = b""
                while b"\r\n\r\n" not in early:                       # the server speaks first: invitation or refusal
                    chunk = s.recv(100)
                    self.assertTrue(chunk, "closed before a complete head")
                    early += chunk
                if early.startswith(b"HTTP/1.1 100"):
                    s.sendall(b'{"name": "x"}')
                answer = early
                while chunk := s.recv(4096):
                    answer += chunk
            return early, answer

        early, answer = ask(b"application/json")                     # passes the checks: invited, then answered
        self.assertTrue(early.startswith(b"HTTP/1.1 100 Continue\r\n"))
        self.assertIn(b"Content-Type: application/json", answer.split(b"\r\n\r\n", 1)[1])
        early, answer = ask(b"text/plain")                           # refused: the final answer, no invitation
        self.assertTrue(early.startswith(b"HTTP/1.1 415"))
        self.assertNotIn(b"100 Continue", answer)

    def test_a_broken_request_line_is_answered_and_the_connection_ends(self):
        self.assertTrue(self.raw(b"GET /a b HTTP/1.1\r\n\r\n").startswith(b"HTTP/1.1 400"))   # four words: no request


class Device(Base):
    """Device keys are retired: /device issues none and stores nothing. Keys of earlier versions that are still
    presented keep their checks (expiry, renewal) – there are none after the start clean-up."""

    def test_sidebar_gets_no_device_key(self):
        code, v = self.ingress(A, "/api/device", {"old": "fp_unknown", "device": "abc123", "label": "iPad"})
        self.assertEqual((code, v["key"], v["who"]), (200, None, A))
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys")["n"], 0)

    def test_card_gets_no_device_key_and_no_error(self):
        nonce = "fn_" + "Z" * 32
        code, v = self.from_ha("/api/device", {"nonce": nonce, "old": "", "device": "abc123"})     # an older card
        self.assertEqual((code, v["key"], v["who"]), (200, None, None))
        self.assertNotIn(nonce, json.dumps(v))
        code, v = self.from_ha("/api/device", {"ha_token": "a.b.c"})                 # login tokens are not used anymore
        self.assertEqual((code, v["key"]), (200, None))
        self.assertEqual(self.call("/api/device", {"nonce": nonce})[1]["key"], None)  # the home network: the same
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys")["n"], 0)

    def test_expired_key_deletes_only_its_own_row(self):
        v = {"key": new_key(B)}                                 # a device key of an earlier version
        long_ago = time.time() - (self.server.DEVICE_DAYS + 1) * 86400
        db.run("UPDATE api_keys SET last_used=?, created=? WHERE who=?", long_ago, long_ago, B)
        real = keys.lookup

        def replaced(key, address=""):
            row = real(key, address)
            db.run("UPDATE api_keys SET fast='new' WHERE id=?", row["id"])     # a new key got this id meanwhile
            return row
        with mock.patch.object(keys, "lookup", side_effect=replaced):
            code, s = self.from_ha("/api/status", headers={"X-Fooodie-Key": v["key"]})
        self.assertEqual(code, 200)
        self.assertTrue(s["key_gone"])                                          # the old key is gone for this card …
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys WHERE fast='new'")["n"], 1)      # … the new one stays

    def test_only_the_checked_key_is_renewed(self):
        v = {"key": new_key(B)}                                 # a device key of an earlier version
        an_hour_ago = time.time() - 3600                                        # used lately: not expired
        db.run("UPDATE api_keys SET last_used=? WHERE who=?", an_hour_ago, B)
        real = keys.lookup

        def replaced(key, address=""):
            row = real(key, address)
            db.run("UPDATE api_keys SET fast='new' WHERE id=?", row["id"])     # a new key got this id meanwhile
            return row
        with mock.patch.object(keys, "lookup", side_effect=replaced):
            code, s = self.from_ha("/api/status", headers={"X-Fooodie-Key": v["key"]})
        self.assertTrue(s["key_gone"])                                          # the old key is not valid any more
        self.assertEqual(db.one("SELECT last_used FROM api_keys WHERE fast='new'")["last_used"], an_hour_ago)  # not renewed

    def test_key_that_expires_before_its_renewal_is_not_renewed(self):
        v = {"key": new_key(B)}                                 # a device key of an earlier version
        real, long_ago = keys.lookup, time.time() - (self.server.DEVICE_DAYS + 1) * 86400

        def expired_meanwhile(key, address=""):
            row = real(key, address)                                            # still valid here …
            db.run("UPDATE api_keys SET last_used=?, created=? WHERE id=?", long_ago, long_ago, row["id"])
            return row                                                          # … expired before the renewal
        with mock.patch.object(keys, "lookup", side_effect=expired_meanwhile):
            code, s = self.from_ha("/api/status", headers={"X-Fooodie-Key": v["key"]})
        self.assertTrue(s["key_gone"])
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys WHERE who=?", B)["n"], 0)

    def test_expired_key_used_meanwhile_stays(self):
        v = {"key": new_key(B)}                                 # a device key of an earlier version
        long_ago = time.time() - (self.server.DEVICE_DAYS + 1) * 86400
        db.run("UPDATE api_keys SET last_used=?, created=? WHERE who=?", long_ago, long_ago, B)
        real = keys.lookup

        def used_meanwhile(key, address=""):
            row = real(key, address)
            db.run("UPDATE api_keys SET last_used=? WHERE id=?", time.time(), row["id"])     # another request used it
            return row
        with mock.patch.object(keys, "lookup", side_effect=used_meanwhile):
            code, s = self.from_ha("/api/status", headers={"X-Fooodie-Key": v["key"]})
        self.assertNotIn("key_gone", s)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys WHERE who=?", B)["n"], 1)

        db.run("UPDATE api_keys SET last_used=?, created=? WHERE who=?", long_ago, long_ago, B)

        def old_key_upgraded_and_used_meanwhile(key, address=""):
            row = dict(real(key, address), fast=None, hash="pbkdf2-hash-before-the-upgrade")    # snapshot from before 0.9.2
            db.run("UPDATE api_keys SET last_used=? WHERE id=?", time.time(), row["id"])
            return row
        with mock.patch.object(keys, "lookup", side_effect=old_key_upgraded_and_used_meanwhile):
            code, s = self.from_ha("/api/status", headers={"X-Fooodie-Key": v["key"]})
        self.assertNotIn("key_gone", s)

        db.run("UPDATE api_keys SET last_used=?, created=? WHERE who=?", long_ago, long_ago, B)

        def old_key_only_upgraded_meanwhile(key, address=""):
            return dict(real(key, address), fast=None, hash="pbkdf2-hash-before-the-upgrade")   # upgraded meanwhile, not used
        with mock.patch.object(keys, "lookup", side_effect=old_key_only_upgraded_meanwhile):
            code, s = self.from_ha("/api/status", headers={"X-Fooodie-Key": v["key"]})
        self.assertTrue(s["key_gone"])                                   # expired all the same
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys WHERE who=?", B)["n"], 0)

    def test_expired_device_key_is_forgotten_quietly(self):
        """A device key unused for 90 days: the card gets a quiet hint (key_gone) and forgets it – no error."""
        key = new_key(B)                                         # a device key of an earlier version
        long_ago = time.time() - (self.server.DEVICE_DAYS + 1) * 86400
        db.run("UPDATE api_keys SET last_used=?, created=? WHERE who=?", long_ago, long_ago, B)
        code, s = self.from_ha("/api/status", headers={"X-Fooodie-Key": key})
        self.assertEqual(code, 200)                                      # no error for reading
        self.assertTrue(s["key_gone"])
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys WHERE who=?", B)["n"], 0)     # gone, not renewed
        code, bad = self.from_ha("/api/remember", {"name": "x", "value": 1}, headers={"X-Fooodie-Key": key})
        self.assertEqual((code, bad["failed"], bad["key_gone"]), (200, 400, True))           # quiet for HA's log
        self.assertTrue(bad["key_header"])          # the key did arrive in the header: the card keeps sending it there
        code, bad = self.from_ha("/api/remember?key=" + key, {"name": "x", "value": 1})
        self.assertEqual((code, bad["key_header"]), (200, False))       # old YAML: only then may the card fall back

    def test_expired_device_key_is_no_api_key_either(self):
        """Sent as X-Api-Key or Bearer, an expired device key is refused and deleted – never renewed by that use."""
        key = new_key(B)                                         # a device key of an earlier version
        self.assertEqual(self.as_key(key, "/api/plan")[0], 200)                                     # valid: works as before
        long_ago = time.time() - (self.server.DEVICE_DAYS + 1) * 86400
        db.run("UPDATE api_keys SET last_used=?, created=? WHERE who=?", long_ago, long_ago, B)
        self.assertEqual(self.as_key(key, "/api/plan", bearer=True)[0], 401)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys WHERE who=?", B)["n"], 0)

    def test_long_steps_are_shown_split_and_stored_unchanged(self):
        long_step = ("Suppengemüse putzen und in grobe Stücke schneiden, Zwiebeln schälen und würfeln. Pfeffer, Piment, "
                     "Wacholder, Lorbeer, Rosmarin, Thymian und etwas Salz fein mörsern und den Braten damit einreiben. Das "
                     "Fleisch in etwas Öl in einer Pfanne anbraten, anschließend in einen Bräter geben. In der Pfanne "
                     "anschließend das Gemüse und die Zwiebeln anbraten, Tomatenmark dazugeben. Nach und nach mit Glühwein "
                     "ablöschen. Zum Schluss die Rinderbrühe dazugeben. Gemüse und Flüssigkeit über den Braten im Bräter "
                     "geben. Bei 140 Grad etwa 2,5 Stunden im Ofen schmoren. Für die Soße den Soßenlebkuchen in der Sahne "
                     "einweichen. Das Fleisch aus dem Bräter nehmen und warm stellen. Den Schmorsud durch ein Sieb in einen "
                     "Topf geben. Preiselbeeren und Lebkuchensahne dazugeben. Mit Salz und Pfeffer abschmecken.")
        self.assertGreater(len(long_step), 750)                          # the NDR roast beef: 790 characters in one step
        rid = self.recipe("Rinderbraten", ("1,5 kg Rinderbraten", "200 g Suppengemüse", "0,5 l Glühwein", "200 ml Sahne"),
                          steps=["Den Ofen vorheizen.", long_step, "Servieren."])
        code, r = self.as_device(B, "/api/recipe/%d" % rid)
        self.assertEqual(code, 200)
        self.assertEqual(r["steps"], ["Den Ofen vorheizen.", long_step, "Servieren."])       # stored: unchanged
        self.assertGreater(len(r["view_steps"]), 3)
        self.assertEqual(" ".join(r["view_steps"][1:-1]), long_step)
        self.assertTrue(all(len(t) <= 320 for t in r["view_steps"]))
        self.assertEqual(r["view_origin"][0], 0)
        self.assertEqual(set(r["view_origin"][1:-1]), {1})
        self.assertEqual(r["view_origin"][-1], 2)
        parts = r["view_ingredients"]
        self.assertEqual(len(parts), len(r["view_steps"]))
        self.assertIn(1, parts[1])                                       # Suppengemüse in the first part only
        self.assertNotIn(3, parts[1])                                    # the cream is no part of the first part …
        sauce = next(i for i, t in enumerate(r["view_steps"]) if "in der Sahne" in t)
        self.assertIn(3, parts[sauce])                                   # … but of the part with the sauce
        self.assertIn(2, parts[next(i for i, t in enumerate(r["view_steps"]) if "Glühwein" in t)])
        self.assertEqual(db.one("SELECT steps FROM recipes WHERE id=?", rid)["steps"],
                         json.dumps(["Den Ofen vorheizen.", long_step, "Servieren."], ensure_ascii=False))
        rid2 = self.recipe("Kurz", steps=["Linsen waschen.", "Kochen."])
        code, r2 = self.as_device(B, "/api/recipe/%d" % rid2)
        self.assertEqual((r2["view_steps"], r2["view_origin"]), (["Linsen waschen.", "Kochen."], [0, 1]))
        self.assertEqual(r2["view_ingredients"], r2["step_ingredients"])
        self.assertEqual(r2["view_components"], [[], []])

    def test_trivia_is_shown_below_the_steps_and_the_dish_name_maps_nothing(self):
        rid = self.recipe("Chicken Tikka Masala mit Basmati-Reis", ("300 g Basmatireis", "1 TL Garam Masala Gewürz"),
                          steps=["0,5 TL Garam Masala zugeben.",
                                 "Chicken Tikka Masala anrichten. Info: Eine britische Erfindung."])
        code, r = self.as_device(B, "/api/recipe/%d" % rid)
        self.assertEqual(code, 200)
        self.assertEqual(r["steps"][1], "Chicken Tikka Masala anrichten. Info: Eine britische Erfindung.")   # stored as is
        self.assertEqual((r["view_steps"], r["view_origin"]), (["0,5 TL Garam Masala zugeben.", "Chicken Tikka Masala anrichten."], [0, 1]))
        self.assertEqual(r["view_info"], ["Info: Eine britische Erfindung."])
        self.assertEqual((r["step_ingredients"], r["view_ingredients"]), ([[1], []], [[1], []]))
        code, saved = self.as_device(B, "/api/recipe/%d/edit" % rid, {"servings": 4})
        self.assertEqual(code, 200)
        self.assertEqual((saved["view_steps"], saved["view_info"]), (r["view_steps"], r["view_info"]))   # as when opened
        import api
        with mock.patch.object(api, "_recipe_shown", side_effect=sqlite3.OperationalError("locked")):
            code, plain = self.as_device(B, "/api/recipe/%d/edit" % rid, {"servings": 3})
        self.assertEqual((code, plain["servings"], "view_steps" in plain), (200, 3, False))   # saved: no error, plain recipe
        self.assertTrue(plain["view_incomplete"])                               # marked: the card reads it again later

    def test_key_in_the_header_not_in_address_or_payload(self):
        key = new_key(B)
        # a key in the header X-Fooodie-Key counts like the key in the payload
        code, s = self.from_ha("/api/status", headers={"X-Fooodie-Key": key})
        self.assertEqual(code, 200)
        self.assertTrue(s["key_header"])
        code, v = self.from_ha("/api/device", {}, headers={"X-Fooodie-Key": key})
        self.assertEqual((v["key"], v["key_header"]), (None, True))          # no key issued, none repeated
        # an invalid key in the header: the answer repeats no key or nonce
        code, bad = self.from_ha("/api/device", {"nonce": "fn_" + "W" * 32}, headers={"X-Fooodie-Key": "fp_wrong"})
        self.assertEqual((code, bad["key"], bad["key_gone"]), (200, None, True))
        self.assertNotIn("fp_wrong", json.dumps(bad))
        self.assertNotIn("W" * 32, json.dumps(bad))

    def test_errors_stay_quiet_only_for_cards(self):
        # an older card sends a nonce, a login token or an old key along: HA would log that payload, so 200 with “failed”
        for sent in ({"nonce": "fn_" + "Z" * 32}, {"ha_token": "a.b.c"}, {"old": "fp_x"}, {"key": "fp_x"}):
            with self.subTest(sent=sent):
                code, v = self.from_ha("/api/remember", dict(sent, name="view", value="list"))
                self.assertEqual((code, v["failed"]), (200, 400))
        # not a card (nothing of that, no card header): real status codes, e.g. for automations and the home network
        self.assertEqual(self.from_ha("/api/remember", {"name": "view", "value": "list"})[0], 400)
        self.assertEqual(self.call("/api/remember", {"nonce": "fn_" + "Z" * 32, "name": "view"})[0], 400)

    def test_no_access(self):
        with mock.patch.dict(os.environ, {"FOOODIE_ONLY_LISTED_USERS": "true"}):
            self.assertEqual(self.ingress(OUTSIDER, "/api/device", {})[0], 403)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys")["n"], 0)


class Keys(Base):
    def test_only_admins_in_the_sidebar(self):
        self.assertEqual(self.call("/api/key")[0], 400)
        self.assertEqual(self.ingress(B, "/api/key", admin=False)[0], 400)
        code, v = self.ingress(A, "/api/key", {"name": "Shortcut", "permission": "full"})
        self.assertEqual((code, v["as_person"]), (200, A))
        self.assertEqual(self.as_key(v["key"], "/api/remember", {"name": "view", "value": 1})[0], 200)
        code, r = self.ingress(A, "/api/key", {"name": "Wall", "permission": "read"})
        self.assertIsNone(r["as_person"])
        self.assertEqual(self.ingress(A, "/api/key", {"name": " "})[0], 400)
        listed = self.ingress(A, "/api/key")[1]["key"]
        self.assertEqual(len(listed), 2)
        self.assertEqual(self.ingress(A, "/api/key/away", {"id": listed[0]["id"]})[1], {"ok": True})
        self.assertEqual(len(self.ingress(A, "/api/key")[1]["key"]), 1)

    def test_shopping_only_key(self):
        code, v = self.ingress(A, "/api/key", {"name": "Automation Einkauf", "permission": "shopping"})
        self.assertEqual((code, v["permission"], v["as_person"]), (200, "shopping", A))
        k = v["key"]
        self.assertEqual(self.as_key(k, "/api/status")[0], 200)
        # everything apart from filling the list and scanning is refused – reading the plan, voting, settings
        for path, data in (("/api/plan", None), ("/api/ballot", {"suggestion_id": 1, "value": "yes"}),
                           ("/api/settings", {"name": "x", "value": "y"}), ("/api/key", None)):
            with self.subTest(path):
                self.assertEqual(self.as_key(k, path, data)[0], 403, path)
        # a key in the address is no key: refused before anything else
        self.assertNotEqual(self.call("/api/shopping/fill?key=" + k, {"days": 3})[0], 200)
        # unknown permissions become “read”
        self.assertEqual(self.ingress(A, "/api/key", {"name": "x", "permission": "admin"})[1]["permission"], "read")

    def test_ha_unknown_admin_falls_back_to_app_admins(self):
        self.assertEqual(self.ingress(A, "/api/key", admin=None)[0], 200)
        self.assertEqual(self.ingress(B, "/api/key", admin=None)[0], 400)
        code, s = self.ingress(A, "/api/status", admin=None)
        self.assertTrue(s["configure"])


class Remember(Base):
    def test_per_person(self):
        self.assertEqual(self.call("/api/remember")[1], {})
        self.assertEqual(self.as_device(A, "/api/remember", {"name": "language", "value": "xx-evil"})[0], 400)
        self.assertEqual(self.as_device(A, "/api/remember", {"name": "secret", "value": 1})[0], 400)
        self.assertEqual(self.as_device(A, "/api/remember", {"name": "language", "value": "fr"})[0], 200)
        self.assertEqual(self.as_device(A, "/api/remember")[1], {"language": "fr"})
        self.assertEqual(self.as_device(B, "/api/remember")[1], {})

    def test_welcome_is_remembered_per_person(self):
        # the allergy welcome comes once per person – on every device, but not for the others
        self.assertEqual(self.as_device(A, "/api/remember", {"name": "welcome", "value": True})[0], 200)
        self.assertEqual(self.as_device(A, "/api/remember")[1], {"welcome": True})
        self.assertEqual(self.as_device(B, "/api/remember")[1], {})

    def test_whats_new_for_admins_in_their_language(self):
        # admins in the sidebar get the newest changelog entry in the language of the request; others are refused
        code, n = self.ingress(A, "/api/news", headers={"X-Language": "de"})
        self.assertEqual((code, n["language"]), (200, "de"))
        self.assertRegex(n["version"], r"^\d+(?:\.\d+){2,3}$")
        self.assertTrue(n["items"])
        self.assertEqual(self.ingress(A, "/api/news", headers={"X-Language": "en"})[1]["version"], n["version"])
        self.assertEqual(self.ingress(B, "/api/news", admin=False)[0], 400)
        self.assertEqual(self.as_device(A, "/api/news")[0], 400)
        self.assertEqual(self.as_device(A, "/api/remember", {"name": "news_seen", "value": n["version"]})[0], 200)
        self.assertEqual(self.as_device(A, "/api/remember")[1], {"news_seen": n["version"]})


class Settings(Base):
    def test_activities(self):
        code, v = self.call("/api/activities")
        self.assertEqual(code, 200)
        self.assertIn("activities", v)
        self.assertEqual(self.as_device(A, "/api/activities", {"activities": []})[0], 400)
        with mock.patch("activities.save", return_value={"ok": True}):
            self.assertEqual(self.ingress(A, "/api/activities", {"activities": []})[1], {"ok": True})
        with mock.patch("activities.save", side_effect=ValueError("bad")):
            self.assertEqual(self.ingress(A, "/api/activities", {"activities": []})[0], 400)

    def test_setup(self):
        with mock.patch("ha_users.people", return_value=[A]), mock.patch("ha_users.admins", return_value=[A]):
            code, v = self.ingress(A, "/api/setup")
            self.assertEqual((code, v["me"]), (200, A))
            self.assertTrue(self.ingress(A, "/api/setup", {"done": True})[1]["done"])
            self.assertFalse(self.ingress(A, "/api/setup", {"done": False})[1]["done"])
        self.assertEqual(self.call("/api/setup")[0], 400)

    def test_ai_models_and_test(self):
        self.assertEqual(self.ingress(A, "/api/ai/models?url=ftp://x")[0], 400)
        with mock.patch("providers.models", return_value=["llama"]):
            self.assertEqual(self.ingress(A, "/api/ai/models?url=http://ollama.example:11434")[1], {"models": ["llama"]})
        with mock.patch("ai.question_json", return_value=({"ok": True}, "ollama")):
            self.assertEqual(self.ingress(A, "/api/ai/test", {})[1], {"ok": True, "source": "ollama"})
        with mock.patch("ai.question_json", side_effect=RuntimeError("down")):
            self.assertEqual(self.ingress(A, "/api/ai/test", {})[1], {"ok": False, "error": "down"})

    def test_languages(self):
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call", return_value={"language": "fr"}), \
                mock.patch.dict(self.server.api._ha_language_cache, {"ts": 0}):
            v = self.call("/api/languages")[1]
        self.assertEqual(v["ha"], "fr")
        self.assertIn("fr", v["present"])
        self.assertIn("texts", self.call("/api/language/de")[1])
        self.assertEqual(self.call("/api/language/de/state")[0], 400)          # admins in the sidebar only
        with mock.patch("translation.state", return_value={"running": False}):
            self.assertEqual(self.ingress(A, "/api/language/fr/state")[1], {"running": False})
        with mock.patch("translation.items", return_value={"items": []}):
            self.assertEqual(self.ingress(A, "/api/language/fr/items")[1], {"items": []})
        with mock.patch("translation.check", return_value=[]):
            self.assertEqual(self.ingress(A, "/api/language/fr/check")[1], {"hints": []})
        with mock.patch("translation.edit", side_effect=ValueError("no")):
            self.assertEqual(self.ingress(A, "/api/language/fr/change", {"changes": {}})[0], 400)
        with mock.patch("translation.launch", return_value={"job": 1}):
            self.assertEqual(self.ingress(A, "/api/language/fr/translate", {"new": True})[1], {"job": 1})
        self.assertEqual(self.ingress(A, "/api/language/fr/nothing")[0], 404)

    def test_settings(self):
        self.assertEqual(self.as_device(A, "/api/settings")[0], 400)
        with mock.patch("settings.form", return_value={"x": 1}):
            self.assertEqual(self.ingress(A, "/api/settings")[1], {"x": 1, "allergies_unlisted": []})
        with mock.patch("settings.apply", return_value={"ok": True}):
            self.assertEqual(self.ingress(A, "/api/settings", {"values": {"days": 7}})[1], {"ok": True})
        with mock.patch("settings.apply", return_value={"ok": True}), \
                mock.patch("assist.setup", side_effect=RuntimeError("HA says no")):
            v = self.ingress(A, "/api/settings", {"values": {"voice_assistant": "on"}})[1]
        self.assertIn("HA says no", v["voice_assistant"]["message"])
        with mock.patch("settings.apply", return_value={"ok": True}), mock.patch("assist.setup", return_value={"ok": 1}):
            self.assertEqual(self.ingress(A, "/api/settings", {"values": {"voice_assistant": "on"}})[1]["voice_assistant"], {"ok": 1})
        with mock.patch("settings.apply", side_effect=ValueError("bad")):
            self.assertEqual(self.ingress(A, "/api/settings", {"values": {"x": 1}})[0], 400)
        with mock.patch("settings.apply", side_effect=OSError("supervisor gone")):
            self.assertEqual(self.ingress(A, "/api/settings", {"values": {"x": 1}})[0], 400)

    def test_mealie(self):
        with mock.patch("mealie.ha_integration", return_value=None):
            self.assertIn("ha_integration", self.ingress(A, "/api/mealie")[1])
        with mock.patch("mealie.launch", return_value={"running": True}):
            self.assertEqual(self.ingress(A, "/api/mealie", {"url": "http://m", "token": "t"})[1], {"running": True})
        with mock.patch("mealie.launch", side_effect=ValueError("bad")):
            self.assertEqual(self.ingress(A, "/api/mealie", {"url": "x"})[0], 400)

    def test_reminders_db_learning(self):
        with mock.patch("reminders.open_poll", return_value=[]), mock.patch("reminders.thaw", return_value=[]), \
                mock.patch("reminders.missing_shopping", return_value=[]), mock.patch("reminders.to_to_check_days", return_value=[]):
            self.assertEqual(self.ingress(A, "/api/reminders/test", {})[1]["days"], [])
        self.assertEqual(self.ingress(B, "/api/reminders/test", {})[0], 400)
        v = self.ingress(A, "/api/db")[1]
        self.assertIn("free_mb", v)
        self.assertEqual(self.as_device(B, "/api/db")[0], 400)
        self.assertEqual(self.ingress(A, "/api/learning")[0], 200)

    def test_assist(self):
        import settings
        self.assertEqual(self.ingress(A, "/api/assist/state")[0], 200)
        with mock.patch("assist.answer", return_value={"speech": "ok"}) as answer:
            with mock.patch.dict(settings.current, {"voice_assistant": "off"}):       # the default: nothing of it runs
                self.assertIn("answer", self.from_ha("/api/assist", {"text": "x"})[1])
                answer.assert_not_called()
            with mock.patch.dict(settings.current, {"voice_assistant": "on"}):
                self.assertEqual(self.call("/api/assist", {"text": "was gibt es"})[1], {"speech": "ok"})
                self.assertEqual(self.from_ha("/api/assist", {"text": "x"})[1], {"speech": "ok"})
        with mock.patch("assist.setup", return_value={"ok": True}):
            self.assertEqual(self.ingress(A, "/api/assist/setup", {})[1], {"ok": True})
        import assist
        with mock.patch("assist.setup", side_effect=assist.Error("no")):
            self.assertEqual(self.ingress(A, "/api/assist/setup", {})[0], 400)
        with mock.patch("assist.setup", side_effect=RuntimeError("no")):
            self.assertEqual(self.ingress(A, "/api/assist/setup", {})[0], 400)

    def test_filters(self):
        self.assertEqual(self.call("/api/filter")[0], 200)
        self.assertEqual(self.as_device(A, "/api/filter", {"name": "x"})[0], 400)
        with mock.patch("filters.save") as save:
            self.assertEqual(self.ingress(A, "/api/filter", {"name": "Scharf"})[0], 200)
            save.assert_called_once()
        with mock.patch("filters.delete") as delete:
            self.ingress(A, "/api/filter", {"delete": 3})
            delete.assert_called_once_with(3)
        with mock.patch("filters.move") as move:
            self.ingress(A, "/api/filter", {"move": 3, "direction": -1})
            move.assert_called_once_with(3, -1)
        with mock.patch("filters.save", side_effect=ValueError("bad")):
            self.assertEqual(self.ingress(A, "/api/filter", {"name": ""})[0], 400)
        self.assertEqual(self.ingress(A, "/api/filter/mapping", {"recipe_id": "x"})[0], 400)
        rid = self.recipe()
        with mock.patch("filters.mapping_set"), mock.patch("filters.tags_by", return_value={1: {"fits": True}}):
            self.assertEqual(self.ingress(A, "/api/filter/mapping", {"recipe_id": rid, "filter_id": 1, "fits": True})[1]["tags"], {"1": True})


class Recipes(Base):
    def test_list_and_detail(self):
        rid = self.recipe("Gulasch", ["500 g Rind", "2 Zwiebeln"])
        self.recipe("Vorschau", status="preview")
        v = self.call("/api/recipes")[1]["recipes"]
        self.assertEqual([r["title"] for r in v], ["Gulasch"])
        self.assertEqual(self.call("/api/recipes?search=gul")[1]["recipes"][0]["id"], rid)
        self.assertEqual(len(self.call("/api/recipes?status=ok,preview")[1]["recipes"]), 2)
        r = self.call("/api/recipe/%d" % rid)[1]
        self.assertEqual(r["classification"]["meat"], "meat")
        self.assertEqual(self.call("/api/recipe/999999")[0], 400)

    def test_new_and_edit(self):
        self.assertEqual(self.call("/api/recipe/new", {"title": "X"})[0], 400)
        self.assertEqual(self.as_device(A, "/api/recipe/new", {"title": ""})[0], 400)
        self.assertEqual(self.as_device(A, "/api/recipe/new", {"title": "X", "servings": "viele"})[0], 400)
        self.assertEqual(self.as_device(A, "/api/recipe/new", {"title": "X", "ingredients": []})[0], 400)
        code, r = self.as_device(A, "/api/recipe/new", {"title": "Omas Kuchen", "ingredients": ["3 Eier", " "], "steps": ["Backen."],
                                                         "servings": "4", "minutes": ""})
        self.assertEqual((code, r["servings"], r["ingredients"]), (200, 4, ["3 Eier"]))
        rid = r["id"]
        code, e = self.as_device(A, "/api/recipe/%d/edit" % rid, {"title": " Omas Torte ", "source": "", "minutes": "50",
                                                                  "steps": ["Rühren.", ""]})
        self.assertEqual((e["title"], e["source"], e["minutes"], e["steps"]), ("Omas Torte", None, 50, ["Rühren."]))
        self.assertEqual(self.as_device(A, "/api/recipe/%d/edit" % rid, {"title": " "})[0], 400)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/edit" % rid, {"servings": "x"})[0], 400)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/accept" % rid)[0], 400)        # GET changes nothing

    def test_preview_accept_discard_delete(self):
        rid = self.recipe("Neu", status="preview")
        code, r = self.as_device(A, "/api/recipe/%d/accept" % rid, {"title": "Neu!"})
        self.assertEqual((r["title"], r["status"]), ("Neu!", "ok"))
        self.assertEqual(self.as_device(A, "/api/recipe/%d/discard" % rid, {})[0], 400)    # not a preview any more
        other = self.recipe("Weg", status="preview")
        self.assertEqual(self.as_device(B, "/api/recipe/%d/discard" % other, {})[1], {"ok": True})
        self.assertIsNone(db.recipe(other))
        # Accept and Discard at the same moment: whichever comes second does nothing harmful
        racing = self.recipe("Beides", status="preview")
        stale = dict(db.recipe(racing))                                 # Discard read it as a preview …
        db.run("UPDATE recipes SET status='ok' WHERE id=?", racing)     # … then Accept saved it
        with mock.patch("db.recipe", side_effect=[stale]):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/discard" % racing, {})[0], 400)
        self.assertIsNotNone(db.recipe(racing))                         # the accepted recipe stays
        gone = self.recipe("Weg2", status="preview")
        opened = db.recipe(gone)
        db.run("DELETE FROM recipes WHERE id=?", gone)
        with mock.patch("db.recipe", side_effect=[opened, None]):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/accept" % gone, {})[0], 400)   # discarded meanwhile
        self.assertIsNone(db.recipe(gone))                              # not brought back
        self.assertEqual(self.as_device(B, "/api/recipe/%d/delete" % rid, {})[0], 400)    # admins only
        plan.suggest(day_in(1), rid, A)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/delete" % rid, {})[0], 400)    # still in the plan
        third = self.recipe("Alt")
        os.makedirs(self.server.recipe_import.IMAGES, exist_ok=True)
        pathlib.Path(os.path.join(self.server.recipe_import.IMAGES, "%d_s1.jpg" % third)).write_bytes(b"x")
        self.assertEqual(self.as_device(A, "/api/recipe/%d/delete" % third, {})[1], {"ok": True})
        self.assertFalse(os.path.exists(os.path.join(self.server.recipe_import.IMAGES, "%d_s1.jpg" % third)))

    def test_comments(self):
        rid = self.recipe()
        self.assertEqual(self.as_device(A, "/api/recipe/%d/comment" % rid, {"text": " "})[0], 400)
        cid = self.as_device(A, "/api/recipe/%d/comment" % rid, {"text": "Mehr Salz", "step": 0})[1]["id"]
        self.assertEqual(self.call("/api/recipe/%d" % rid)[1]["comments"][0]["text"], "Mehr Salz")
        self.assertEqual(self.as_device(B, "/api/recipe/%d/comment_away" % rid, {"id": cid})[0], 400)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/comment_away" % rid, {"id": cid})[1], {"ok": True})

    def test_images(self):
        rid = self.recipe()
        self.assertEqual(self.call("/api/image/%d.jpg" % rid)[0], 404)
        self.assertEqual(self.call("/api/image64/%d" % rid)[1], {"image": None})
        self.assertEqual(self.as_device(A, "/api/recipe/%d/image" % rid, {})[0], 400)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/image" % rid, {"url": "ftp://x"})[0], 400)
        with mock.patch("recipe_import.image_load", return_value=None):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/image" % rid, {"url": "https://img.example/a.jpg"})[0], 400)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/image" % rid, {"data": base64.b64encode(b"no image").decode()})[0], 400)
        good = {"data": "data:image/jpeg;base64," + base64.b64encode(jpeg()).decode()}
        for broken in (base64.b64encode(jpeg()[:n]).decode() for n in (30, -200)):        # cut off: the picture's fault
            code, v = self.as_device(A, "/api/recipe/%d/image" % rid, {"data": broken})
            self.assertEqual((code, "JPEG, PNG" in v["error"]), (400, True))
        with mock.patch("recipe_import.write_safely", side_effect=OSError(errno.ENOSPC, "No space left on device")):
            code, v = self.as_device(A, "/api/recipe/%d/image" % rid, good)                   # not the picture's fault
        self.assertEqual((code, "JPEG, PNG" in v["error"]), (503, False))
        code, v = self.as_device(A, "/api/recipe/%d/image" % rid, good)
        self.assertEqual(code, 200)
        self.assertGreater(v["image"], 1)
        code, b = self.call("/api/image/%d.jpg" % rid)
        self.assertEqual((code, b[:2]), (200, b"\xff\xd8"))
        self.assertEqual(self.call("/api/image/%d_small.jpg" % rid)[0], 200)
        self.assertTrue(self.call("/api/image64/%d" % rid)[1]["image"].startswith("data:image/jpeg;base64,"))
        with mock.patch("recipe_import.image_load", return_value=jpeg()):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/image" % rid, {"url": "https://img.example/a.jpg"})[0], 200)
        with mock.patch.object(self.server.api, "MAX_FILE", 10):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/image" % rid, {"data": base64.b64encode(jpeg()).decode()})[0], 400)

    def test_ai_image_translate_reimport(self):
        import image_ai
        import recipe_translate
        rid = self.recipe(source="https://www.example.org/linsen")
        with mock.patch("image_ai.generate", return_value=(jpeg(), "ollama")):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/ai_image" % rid, {})[1]["away"], "ollama")
            before = db.one("SELECT image FROM recipes WHERE id=?", rid)["image"]
            shown = self.as_device(A, "/api/recipe/%d/ai_image" % rid, {"preview": True, "wish": "mehr"})[1]     # only shown, nothing stored
            self.assertTrue(base64.b64decode(shown["preview"].split(",")[1]).startswith(b"\xff\xd8"))
            self.assertEqual((image_ai.generate.call_args.args[1], db.one("SELECT image FROM recipes WHERE id=?", rid)["image"]), ("mehr", before))
        with mock.patch("image_ai.generate", return_value=(b"junk", "x")), mock.patch("traceback.print_exc"):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/ai_image" % rid, {"preview": True})[0], 400)
        with mock.patch("image_ai.generate") as paint:                              # an old card that still shows no picture
            self.assertEqual(self.as_device(A, "/api/recipe/%d/ai_image" % rid, {"asked": 0})[0], 400)
            paint.assert_not_called()
        self.assertEqual(db.one("SELECT image FROM recipes WHERE id=?", rid)["image"], before)
        path = recipe_import.image_find("%d.jpg" % rid)
        self.assertTrue(path)
        self.assertEqual(self.as_device(OUTSIDER, "/api/recipe/%d/image_remove" % rid, {})[0], 400)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/image_remove" % rid, {"asked": before - 1})[0], 400)
        self.assertTrue(os.path.exists(path))                                      # (someone who may not plan; another picture than shown)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/image_remove" % rid, {"asked": before})[1], {"image": 0})
        self.assertFalse(os.path.exists(path))
        self.assertEqual(db.one("SELECT image FROM recipes WHERE id=?", rid)["image"], 0)
        self.assertFalse(recipe_import.image_add(rid, jpeg()))                     # it does not come back by itself (PDF, Mealie)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/image" % rid, {"data": base64.b64encode(jpeg()).decode()})[0], 200)
        self.assertIsNone(db.one("SELECT picture_removed p FROM recipes WHERE id=?", rid)["p"])
        now = db.one("SELECT image FROM recipes WHERE id=?", rid)["image"]          # an AI proposal never replaces one set since
        mine = {"data": base64.b64encode(jpeg()).decode()}
        self.assertEqual(self.as_device(A, "/api/recipe/%d/image" % rid, dict(mine, asked=now - 1))[0], 400)
        self.assertEqual(db.one("SELECT image FROM recipes WHERE id=?", rid)["image"], now)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/image" % rid, dict(mine, asked=now))[0], 200)
        with mock.patch("image_ai.generate", side_effect=image_ai.Error("off")):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/ai_image" % rid, {})[0], 400)
        with mock.patch("image_ai.generate", return_value=(b"junk", "x")), mock.patch("traceback.print_exc"):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/ai_image" % rid, {})[0], 400)
        with mock.patch("recipe_translate.translate", return_value={"title": "Lentils"}):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/translate" % rid, {"target": "en"})[1], {"title": "Lentils"})
        with mock.patch("recipe_translate.translate", side_effect=recipe_translate.Error("no")):
            self.assertEqual(self.as_device(A, "/api/recipe/%d/translate" % rid, {"target": "en"})[0], 400)
        with mock.patch.object(self.server.api, "import_queue") as q:
            v = self.as_device(A, "/api/recipe/%d/new_import" % rid, {})[1]
        self.assertTrue(q.put.called)
        self.assertIn("job", v)
        self.assertEqual(self.as_device(A, "/api/recipe/%d/nothing" % rid, {})[0], 404)

    def test_classification_rating_preferences(self):
        rid = self.recipe()
        self.assertEqual(self.as_device(A, "/api/recipes/classification", {"id": rid, "kind": "main"})[0], 200)
        with mock.patch("classify.by_manual", side_effect=ValueError("no")):
            self.assertEqual(self.as_device(A, "/api/recipes/classification", {"id": rid, "kind": "x"})[0], 400)
        self.assertEqual(self.as_device(A, "/api/rating", {"recipe_id": rid, "stars": 5})[0], 200)
        self.assertEqual(self.as_device(A, "/api/rating", {"recipe_id": rid, "stars": 9})[0], 400)
        self.assertEqual(self.call("/api/preferences")[0], 400)
        code, v = self.as_device(OUTSIDER, "/api/preferences", {"kind": "allergy", "value": "Nüsse"})
        self.assertEqual(code, 200)
        self.assertEqual(v["unreadable"], [])                                # ids of entries that cannot be read
        pid = v["owned"][0]["id"]
        self.assertEqual(self.as_device(OUTSIDER, "/api/preferences", {"kind": "nonsense", "value": "x"})[0], 400)
        with mock.patch("preferences.enter", side_effect=OSError("old key not readable right now")):
            self.assertEqual(self.as_device(OUTSIDER, "/api/preferences", {"kind": "allergy", "value": "Mais"})[0], 503)
        v = self.as_device(OUTSIDER, "/api/preferences/away", {"id": pid, "unreadable": True})[1]
        self.assertEqual([e["id"] for e in v["owned"]], [pid])               # readable: the "not readable" Remove keeps it
        self.assertEqual(self.as_device(OUTSIDER, "/api/preferences/away", {"id": pid, "unreadable": "true"})[1]["owned"],
                         [])                                                 # only a real true is the flag

    def test_duplicates(self):
        keep = self.recipe("Dal", ["200 g Linsen"])
        away = self.recipe("Dal", ["200 g Linsen"])
        os.makedirs(self.server.recipe_import.IMAGES, exist_ok=True)
        pathlib.Path(os.path.join(self.server.recipe_import.IMAGES, "%d.jpg" % away)).write_bytes(jpeg())
        self.assertEqual(self.as_device(B, "/api/duplicates")[0], 400)
        self.assertEqual(self.ingress(A, "/api/duplicates")[0], 200)
        db.run("UPDATE recipes SET image=1 WHERE id=?", away)
        self.assertEqual(self.ingress(A, "/api/duplicates/together", {"keep": keep, "away": away})[0], 200)
        self.assertTrue(os.path.exists(os.path.join(self.server.recipe_import.IMAGES, "%d.jpg" % keep)))
        with mock.patch("preferences.merge", side_effect=ValueError("same")):
            self.assertEqual(self.ingress(A, "/api/duplicates/together", {"keep": keep, "away": keep})[0], 400)


class Imports(Base):
    def test_import_link_text_files(self):
        q = mock.patch.object(self.server.api, "import_queue")
        q.start()
        self.addCleanup(q.stop)
        self.assertEqual(self.as_device(A, "/api/import", {"url": "kein link"})[0], 400)
        self.assertEqual(self.as_device(A, "/api/import", {"text": "@@FILES@@[]"})[0], 400)
        job = self.as_device(A, "/api/import", {"url": "https://www.example.org/r"})[1]["job"]
        self.recipe("Schon da", source="https://www.example.org/da")
        self.assertIn("already_there", self.as_device(A, "/api/import", {"url": "https://www.example.org/da"})[1])
        self.as_device(A, "/api/import", {"text": "Dal: Linsen kochen.", "url": "kein link"})
        files = [{"name": "a.jpg", "data": base64.b64encode(jpeg()).decode()},
                 {"name": "b.pdf", "data": base64.b64encode(b"%PDF-1.4 x").decode()}]
        fjob = self.as_device(A, "/api/import", {"files": files})[1]["job"]
        t = db.one("SELECT text FROM imports WHERE id=?", fjob)["text"]
        self.assertTrue(t.startswith("@@FILES@@") and t.endswith('.pdf"]'))
        self.assertEqual(self.as_device(A, "/api/import", {"files": files * 5})[0], 400)
        self.assertEqual(self.as_device(A, "/api/import", {"files": [{"data": ""}]})[0], 400)
        self.assertEqual(self.call("/api/import")[0], 400)                 # the list of imports: admins only
        self.assertEqual(self.as_device(B, "/api/import")[0], 400)
        v = self.as_device(A, "/api/import")[1]
        self.assertEqual(len(v["imports"]), 3)
        self.assertIn(job, v["running"])
        self.assertEqual(self.as_device(A, "/api/import/%d" % job)[1]["status"], "waiting")       # one's own job
        self.assertEqual(self.call("/api/import/%d" % job)[1], {"status": "unknown"})              # nobody's
        self.assertEqual(self.as_device(B, "/api/import/%d" % job)[1], {"status": "unknown"})      # someone else's
        other = self.as_device(B, "/api/import", {"url": "https://www.example.org/b"})[1]["job"]
        self.assertEqual(self.as_device(A, "/api/import/%d" % other)[1]["status"], "waiting")     # an admin's look
        self.assertEqual(self.call("/api/import/999999")[1], {"status": "unknown"})

    def test_uploads_full(self):
        with mock.patch.object(self.server.api, "_uploads_size", return_value=400 * 1024 * 1024):
            self.assertEqual(self.as_device(A, "/api/import", {"files": [{"data": "eA=="}]})[0], 400)

    def test_batch(self):
        q = mock.patch.object(self.server.api, "import_queue")
        q.start()
        self.addCleanup(q.stop)
        self.recipe("Da", source="https://www.example.org/da")
        self.assertEqual(self.as_device(A, "/api/import/batch", {"urls": []})[0], 400)
        v = self.as_device(A, "/api/import/batch", {"urls": "https://www.example.org/a https://www.example.org/da kaputt"})[1]
        self.assertEqual((v["imports"], v["already_there"]), (1, ["Da"]))
        self.assertEqual(len(v["error"]), 1)
        with mock.patch("ha.available", return_value=True), mock.patch("ha.call_service") as cs:
            v = self.as_device(A, "/api/import/batch", {"urls": ["https://www.example.org/da"]})[1]
        self.assertEqual(v["imports"], 0)
        self.assertEqual(cs.call_args[0][:2], ("persistent_notification", "create"))
        v = self.as_device(A, "/api/import/batch", {"urls": ["https://www.example.org/r"], "report": False, "review": True})[1]
        self.assertFalse(db.one("SELECT auto FROM imports WHERE id=?", v["jobs"][0])["auto"])   # from the card: reviewed


class Planning(Base):
    def test_suggest_vote_move_and_more(self):
        rid, rid2 = self.recipe("Gulasch", ["500 g Rind"]), self.recipe("Dal")
        code, v = self.as_device(A, "/api/suggestion", {"date": day_in(2), "recipe_id": rid})
        self.assertEqual(code, 200)
        sid = v["id"]
        code, t = self.as_device(B, "/api/vote", {"suggestion_id": sid, "value": "yes"})
        self.assertEqual(t["day"]["date"], day_in(2))
        self.assertEqual(self.as_device(A, "/api/suggestion", {"date": day_in(2), "recipe_id": rid2, "change": True})[0], 200)
        self.assertEqual(self.as_device(A, "/api/plan/move", {"author": day_in(2), "after": day_in(3)})[1], {"ok": True})
        self.assertEqual(self.ingress(A, "/api/suggestion/fixed", {"id": sid, "fixed": False})[0], 200)
        self.assertEqual(self.ingress(A, "/api/day/empty", {"date": day_in(3)})[0], 200)
        self.assertEqual(self.as_device(A, "/api/suggestion/delete", {})[0], 400)
        sid2 = self.as_device(A, "/api/suggestion", {"date": day_in(4), "recipe_id": rid})[1]["id"]
        self.assertEqual(self.as_device(A, "/api/suggestion/away", {"id": sid2})[1], {"ok": True})
        sid3 = self.as_device(A, "/api/suggestion", {"date": day_in(5), "recipe_id": rid})[1]["id"]
        self.assertEqual(self.ingress(A, "/api/suggestion/delete", {"id": sid3})[0], 200)
        self.assertEqual(self.as_device(A, "/api/vote", {"value": "yes"})[0], 400)        # missing field: no crash
        self.assertEqual(self.as_device(A, "/api/plan/ai_day", {})[0], 400)
        self.assertEqual(self.as_device(A, "/api/plan/manual", {"days": {day_in(6): rid}})[0], 200)
        self.assertEqual(self.as_device(A, "/api/poll")[0], 200)

    def test_courses(self):
        rid = self.recipe()
        code, v = self.as_device(A, "/api/course", {"date": day_in(1), "kind": "dessert", "text": "Eis"})
        self.assertEqual(code, 200)
        gid = db.one("SELECT id FROM courses")["id"]
        self.assertEqual(self.as_device(A, "/api/course/away", {"id": gid})[0], 200)
        self.assertEqual(self.as_device(A, "/api/course", {"date": day_in(1), "kind": "starter", "recipe_id": rid})[0], 200)

    def test_ai_plan(self):
        with mock.patch("plan.ai_plan", return_value={"days": []}) as ap:
            self.assertEqual(self.as_device(A, "/api/plan/ai", {"days": 3})[1], {"days": []})
        self.assertEqual(ap.call_args[0][2], 3)
        with mock.patch("plan.ai_day", return_value={"ok": True}) as ad:
            self.as_device(A, "/api/plan/ai_day", {"date": day_in(1), "reason": " Gäste ", "fixed": 1})
        self.assertEqual(ad.call_args[0][2], "Gäste")
        with mock.patch("plan.approve", return_value={"ok": True}):
            self.assertEqual(self.as_device(A, "/api/plan/approve", {"plan_id": 1})[1], {"ok": True})
        with mock.patch("plan.for_all_approve", return_value={"ok": True}):
            self.assertEqual(self.as_device(A, "/api/plan/for_all", {"plan_id": 1})[1], {"ok": True})

    def test_poll_notifies_phones(self):
        rid = self.recipe()
        plan.suggest(day_in(1), rid, A)
        with mock.patch.dict(os.environ, {"FOOODIE_PHONES": "%s=notify.mobile_app_b,%s=mobile_app_c,kaputt" % (B, C)}), \
                mock.patch("ha.available", return_value=True), \
                mock.patch("ha.call_service", side_effect=[None, RuntimeError("phone off")]) as cs:
            v = self.as_device(A, "/api/poll", {"days": 3})[1]
        self.assertEqual(v["notified"], [B])
        self.assertEqual(cs.call_args_list[0][0][:2], ("notify", "mobile_app_b"))
        with mock.patch.dict(os.environ, {"FOOODIE_PHONES": "%s=mobile_app_a" % A}), \
                mock.patch("ha.available", return_value=True), mock.patch("ha.call_service"):
            self.assertEqual(self.as_device(A, "/api/poll", {"days": 3, "test": True})[1]["notified"], [A])

    def test_open_votes_come_with_the_allergy_warning(self):
        rid = self.recipe()
        plan.suggest(day_in(1), rid, A)
        self.as_device(A, "/api/poll", {"days": 3})
        with mock.patch("preferences.planning_entries", return_value=[(C, "allergy", "x")]), \
                mock.patch("preferences.hits", return_value={"allergy": {C}}):
            asked = "/api/poll?who=" + urllib.parse.quote(B)
            card = self.call(asked)[1]["cards"][0]
            self.assertEqual((card["recipe_id"], card["fits_not"]), (rid, True))
            self.as_device(B, "/api/vote", {"suggestion_id": card["suggestion_id"], "value": "yes"})
            votes = self.call(asked + "&shown=%d" % card["suggestion_id"])[1]
        self.assertEqual(votes["cards"], [])
        marks = [(v["suggestion_id"], v["fits_not"]) for v in votes["others"]]
        self.assertEqual(marks, [(card["suggestion_id"], True)])

    def test_round_on_the_tv(self):
        self.assertEqual(self.call("/api/round")[1]["active"], False)
        self.assertEqual(self.as_device(A, "/api/round", {"date": day_in(1)})[1]["active"], False)
        self.assertEqual(self.as_device(A, "/api/round", {"action": "start"})[0], 400)        # no HA
        with mock.patch("ha.available", return_value=True):
            self.assertEqual(self.as_device(A, "/api/round", {"action": "start"})[0], 400)    # no TV
            with mock.patch.dict(os.environ, {"FOOODIE_TV_CAST": "media_player.tv", "FOOODIE_TV_ON": "media_player.tv_on"}), \
                    mock.patch("ha.call_service") as cs, mock.patch("ha.call") as hc, mock.patch("time.sleep"):
                v = self.as_device(A, "/api/round", {"action": "start", "days": 3})[1]
                self.assertTrue(v["active"])
                self.assertEqual(self.as_device(A, "/api/round", {"date": day_in(1), "recipe_id": 5})[1]["recipe_id"], 5)
                self.as_device(A, "/api/suggestion", {"date": day_in(1), "recipe_id": self.recipe()})    # the TV reloads
                self.assertFalse(self.as_device(A, "/api/round", {"action": "end"})[1]["active"])
                self.assertIn("cast", [c[0][0] for c in cs.call_args_list])
                self.assertTrue(hc.called)
                cs.side_effect = RuntimeError("tv off")
                hc.side_effect = RuntimeError("ha gone")
                with mock.patch("traceback.print_exc"):
                    self.assertEqual(self.as_device(A, "/api/round", {"action": "start"})[0], 400)
                    self.assertFalse(self.as_device(A, "/api/round", {"action": "end"})[1]["active"])


class Shopping(Base):
    def test_fill_needs_ha_and_list(self):
        self.assertEqual(self.call("/api/shopping/fill", {})[0], 400)                 # SYSTEM path, but no HA
        with mock.patch("ha.available", return_value=True):
            self.assertEqual(self.call("/api/shopping/fill", {})[0], 400)             # no list set
            with mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.einkauf"}), \
                    mock.patch("ha.shopping_list_new", return_value={"items": ["Milch"], "days": [], "left_out": []}):
                k = new_key(A, "shopping")
                self.assertEqual(self.from_ha("/api/shopping/fill", {"days": 3})[0], 400)          # HA address alone: no (F21)
                with mock.patch.object(self.server, "HA_CORE", LOCAL):
                    self.assertEqual(self.as_key(k, "/api/shopping/fill", {"days": 3})[1]["entries"], 1)   # automation with key
                self.assertEqual(self.as_key(k, "/api/shopping/fill", {"only_sort": True, "new": True})[0], 200)
                self.assertEqual(self.as_device(A, "/api/shopping/fill", {"only_sort": True})[0], 200)
                self.assertEqual(self.as_key(k, "/api/shopping/fill", {"days_choice": "x"})[0], 400)

    def test_shopping_compute_and_preview(self):
        rid = self.recipe("Dal", ["200 g Linsen"])
        plan.suggest(day_in(0), rid, A)
        with mock.patch("ai.question_json", side_effect=RuntimeError("off")):
            v = self.as_device(A, "/api/shopping", {"days": 2, "test_run": True})[1]
            self.assertTrue(any("Linsen" in x for x in v["items"]))
            self.assertIn("days", self.as_device(A, "/api/shopping", {"only_days": True})[1])
            self.assertEqual(self.as_device(A, "/api/shopping", {"days_choice": "x"})[0], 400)
            self.assertEqual(self.as_device(A, "/api/shopping/preview", {"days_choice": "x"})[0], 400)
            job = self.as_device(A, "/api/shopping/preview", {"days": 2})[1]["job"]
            for _i in range(200):
                j = self.call("/api/shopping/preview/" + job)[1]
                if j["done"]:
                    break
                time.sleep(0.05)
        self.assertTrue(j["done"])
        self.assertIsNone(j["error"])
        self.assertEqual(self.call("/api/shopping/preview/nothere")[0], 400)
        with mock.patch("shopping.compute", side_effect=RuntimeError("x")), mock.patch("traceback.print_exc"):
            job = self.as_device(A, "/api/shopping/preview", {"days": 1})[1]["job"]
            for _i in range(100):
                j = self.call("/api/shopping/preview/" + job)[1]
                if j["done"]:
                    break
                time.sleep(0.05)
        self.assertEqual(j["error"], "x")
        self.assertIsInstance(self.call("/api/shopping/descriptions")[1], dict)

    def test_preview_limit(self):
        with mock.patch.dict(self.server.api._previews, {str(i): {"done": False} for i in range(3)}):
            self.assertEqual(self.as_device(A, "/api/shopping/preview", {"days": 1})[0], 400)

    def test_pantry_and_print(self):
        self.assertIn("pantry", self.call("/api/pantry")[1])
        self.assertEqual(self.as_device(A, "/api/pantry", {"name": "salz", "staple": True})[0], 200)
        self.assertEqual(self.as_device(A, "/api/pantry", {"name": "milch", "all": True})[0], 200)
        r = self.as_device(A, "/api/print", {})               # empty list: no blank sheet
        self.assertEqual(r[0], 200)
        self.assertTrue(r[1]["failed"] and r[1]["empty"])
        with mock.patch.dict(os.environ, {"FOOODIE_PRINT_SCRIPT": "script.drucken"}), mock.patch("ha.call_service") as cs:
            self.assertEqual(self.as_device(A, "/api/print", {})[1], {"ok": True})
        cs.assert_called_once_with("script", "drucken")

    def test_network_printer(self):
        with (
            mock.patch.dict(os.environ, {"FOOODIE_PRINTER": "192.168.1.20"}),
            mock.patch("api.open_shopping_list", return_value=["Milch", "Brot"]),
            mock.patch("shopping.for_remembered", return_value={"Milch": "für Kuchen"}),
            mock.patch("printer.print_list", return_value="ipp-pdf") as pl,
        ):
            self.assertEqual(self.as_device(A, "/api/print", {})[1], {"ok": True, "way": "ipp-pdf", "printer": "192.168.1.20"})
        self.assertEqual(pl.call_args[0][2], [("Milch", "für Kuchen"), ("Brot", "")])
        with (
            mock.patch("printer.find", return_value=[{"address": "192.168.1.20", "name": "HP", "ports": [631]}]),
            mock.patch("ha.host_addresses", return_value=["192.168.1.10/24"]),
        ):
            self.assertEqual(self.ingress(A, "/api/printer/find", {})[1]["printers"][0]["name"], "HP")
            self.assertEqual(self.ingress(B, "/api/printer/find", {}, admin=False)[0], 400)      # only HA admins (F33)
            self.assertEqual(self.ingress(A, "/api/printer/find", {}, admin=False)[0], 400)      # a Fooodie admin is not enough
            self.assertEqual(self.as_device(A, "/api/printer/find", {})[0], 400)    # only in the sidebar
        self.assertEqual(self.ingress(A, "/api/printer/test", {})[0], 400)         # no printer set
        with mock.patch("printer.print_list", side_effect=__import__("printer").Error("down")):
            r = self.ingress(A, "/api/printer/test", {"address": "192.168.1.20"})
        self.assertEqual(r[0], 400)
        self.assertIn("down", r[1]["error"])
        import printer
        self.assertRaises(printer.Error, printer.parse, "192.168.1.20:22")      # only printer ports (F33)
        self.assertRaises(printer.Error, printer.parse, "nas.local:8123")
        self.assertEqual(printer.parse("192.168.1.20:9100")[1], 9100)
        self.assertEqual(printer.parse("ipp://drucker.local:631/ipp/print")[1:], (631, "/ipp/print"))


class Scanner(Base):
    def setUp(self):
        super().setUp()
        on = mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"})     # scanning is part of the pantry
        on.start()
        self.addCleanup(on.stop)

    def test_barcode_and_names(self):
        self.assertEqual(self.from_ha("/api/shopping/barcode", {"code": "4006381333931"})[0], 400)   # no key (F21)
        k = new_key(A, "shopping")          # the README key: “shopping only”
        self.assertEqual(self.as_key(k, "/api/shopping/barcode", {"code": "abc"})[0], 400)
        with mock.patch("scanner.detect", return_value={"ean": "4000000000000", "text": "Milch", "ingredient": "milch", "known": False}):
            v = self.as_key(k, "/api/shopping/barcode", {"code": "4006381333931", "source": "tablet"})[1]
            self.assertFalse(v["on_list"])
            self.assertIn("Milch", v["message"])
            self.assertTrue(self.as_key(k, "/api/shopping/barcode", {"code": "4006381333931"})[1]["duplicate"])
        with mock.patch("scanner.detect", return_value={"ean": "x", "text": "Butter", "ingredient": "butter", "known": True}), \
                mock.patch("scanner.duplicate", return_value=False), mock.patch("ha.available", return_value=True), \
                mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.einkauf"}), mock.patch("ha.call_service") as cs, \
                mock.patch.object(self.server.api, "open_shopping_list", return_value=[]), mock.patch.object(self.server.api, "_resort"):
            self.assertTrue(self.as_key(k, "/api/shopping/barcode", {"code": "4006381333948"})[1]["on_list"])
            self.assertEqual(cs.call_args[0][:2], ("todo", "add_item"))
            with mock.patch.object(self.server.api, "open_shopping_list", return_value=["Butter"]):
                self.assertTrue(self.as_key(k, "/api/shopping/barcode", {"code": "4006381333948"})[1]["already_on_it"])
        self.assertIn("unknown", self.call("/api/products/unknown")[1])
        with mock.patch("scanner.set_name", side_effect=ValueError("no")):
            self.assertEqual(self.as_device(A, "/api/products/unknown", {"ean": "1", "name": "x"})[0], 400)
        unnamed = "Unknown item (EAN 4006381333948)"
        with mock.patch("scanner.set_name", return_value="Hafermilch"), \
                mock.patch("scanner.text_of", return_value="Hafermilch"), \
                mock.patch("ha.available", return_value=True), mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.einkauf"}), \
                mock.patch.object(self.server.api, "open_shopping_list", return_value=[unnamed]), \
                mock.patch("ha.shopping_list_new") as new:
            named = self.as_device(A, "/api/products/unknown", {"ean": "4006381333948", "name": "Hafermilch"})[1]
            self.assertEqual(named["text"], "Hafermilch")
        new.assert_called_once()
        self.assertIn("Brot", new.call_args[0][1]([unnamed, "Brot"])["items"])

    def test_stock(self):
        self.assertIn("unknown", self.call("/api/stock")[1])          # also with the pantry off: the card asks it once
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "false"}), mock.patch("pantry.product") as product, \
                mock.patch("pantry.recipes_for") as rf, mock.patch("pantry.check_in") as check_in:     # off (the default)
            self.assertEqual(self.call("/api/product/40063813")[0], 404)
            self.assertEqual(self.call("/api/recipes_with/milch")[0], 404)
            self.assertEqual(self.call("/api/products/unknown")[0], 404)                # naming packages: pantry too
            for path in ("/api/stock", "/api/stock/out", "/api/min", "/api/cooked", "/api/shopping/barcode", "/api/products/unknown"):
                with mock.patch("scanner.detect") as detect:
                    self.assertEqual(self.as_device(A, path, {"ean": "1", "code": "4006381333931"})[0], 404)
                detect.assert_not_called()                             # no Open Food Facts look-up either
        for m in (product, rf, check_in):
            m.assert_not_called()
        on = mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"})
        on.start()
        self.addCleanup(on.stop)
        milk = {"ingredient": "milch", "amount": 1000, "unit": "ml"}
        with mock.patch("pantry.check_in", return_value=milk):
            self.assertIsNone(self.as_device(A, "/api/stock", {"ean": "1"})[1]["struck"])
        with mock.patch("pantry.check_in", return_value=milk), mock.patch("ha.available", return_value=True), \
                mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.einkauf"}), mock.patch("ha.shopping_tick_off", return_value="Milch"):
            self.assertEqual(self.as_device(A, "/api/stock", {"ean": "1"})[1]["struck"], "Milch")
        with mock.patch("pantry.check_in", return_value=milk), mock.patch("ha.available", return_value=True), \
                mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.einkauf"}), mock.patch("ha.shopping_tick_off", side_effect=RuntimeError()), \
                mock.patch("traceback.print_exc"):
            self.assertIsNone(self.as_device(A, "/api/stock", {"ean": "1"})[1]["struck"])
        with mock.patch("pantry.use_up", return_value="milch"), mock.patch("pantry.low", return_value=True):
            self.assertEqual(self.as_device(A, "/api/stock/out", {"id": 1})[1], {"ingredient": "milch", "refilled": False})
        with mock.patch("pantry.min_set"), mock.patch("pantry.low", return_value=True), \
                mock.patch.object(self.server.api, "shopping_fill", return_value={"ok": True}):
            self.assertEqual(self.as_device(A, "/api/min", {"ingredient": "milch", "amount": 2})[1], {"ok": True, "refilled": True})
        with mock.patch("pantry.cooked", return_value={"ok": True}), mock.patch("pantry.low", return_value=False):
            self.assertEqual(self.as_device(A, "/api/cooked", {"date": day_in(0)})[1], {"ok": True, "refilled": False})
        with mock.patch("pantry.product", return_value={"ean": "1"}):
            self.assertEqual(self.call("/api/product/1")[1], {"ean": "1"})
        with mock.patch("pantry.recipes_for", return_value=[]) as rf:
            self.assertEqual(self.call("/api/recipes_with/Gr%C3%BCne%20Bohnen")[1], {"recipes": []})
        rf.assert_called_once_with("grüne bohnen")


class Uploads(Base):
    def test_size_limits(self):
        k = new_key(A, "full")
        announced = {"Content-Length": str(5 * 1024 * 1024)}       # refused before the body is read
        self.assertEqual(self.call("/api/import", raw=b"{}", headers=announced)[0], 413)
        with mock.patch.object(self.server, "_LARGE") as sem:
            sem.acquire.return_value = False
            self.assertEqual(self.call("/api/import", raw=b"{}", headers=dict(announced, **{"X-Api-Key": k}))[0], 503)
        big = b'{"x": "' + b"a" * (5 * 1024 * 1024) + b'"}'
        self.assertNotEqual(self.as_key(k, "/api/import", raw=big)[0], 413)      # with a key: large uploads are fine



class Triage092(Base):
    """F2, F6/F15/F16, F22, F25: keys are checked cheaply and before any body is read; no family data without identity."""

    def lan(self, *a, **kw):
        """A caller from the home network or another app (not HA, not the sidebar, no local test switch)."""
        env = {k: v for k, v in os.environ.items() if k != "FOOODIE_LOCAL_TEST"}
        with mock.patch.dict(os.environ, env, clear=True):
            return self.call(*a, **kw)

    def test_f25_no_family_data_without_identity(self):
        self.assertEqual(self.lan("/api/plan")[0], 401)
        self.assertEqual(self.lan("/api/poll")[0], 401)
        self.addCleanup(db.run, "DELETE FROM recipes WHERE id=?", db.save_recipe({"title": "Soup"}))
        with mock.patch.dict(api._round, {"active": True, "who": A, "recipe_id": 1}):
            code, s = self.lan("/api/status")
            mine = self.from_ha("/api/status")[1]
        self.assertEqual((code, s["voters"], s["round"], s["days"]), (200, [], {"active": False, "who": None}, 7))   # what the card needs stays
        self.assertEqual((s["recipes"], s["ok"], s["variant"], set(mine) - set(s)), (0, True, "app", set()))        # no counts either
        self.assertTrue(mine["recipes"] and mine["round"]["active"])
        self.assertEqual(self.lan("/api")[1]["voters"], [])
        self.assertEqual(self.from_ha("/api/status")[1]["voters"], NAMES.split(","))
        self.assertEqual(self.lan("/card.js")[0], 200)
        k = new_key(A)
        self.assertEqual(self.lan("/api/status?key=" + k)[1]["voters"], NAMES.split(","))
        self.assertEqual(self.lan("/api/plan?key=" + k)[0], 200)                 # confirmed device
        self.assertEqual(self.lan("/api/plan", headers={"X-Api-Key": k})[0], 200)

    def test_f14_the_ha_core_address_alone_proves_nothing(self):
        """Other apps in the host network reach the app from HA Core's address: without a key they get what the home
        network gets, and the host check; a card's device key or an API key in the rest_command reads as before."""
        k, read = new_key(A), new_key("", "read")
        with mock.patch.object(self.server, "HA_CORE", LOCAL):
            self.assertEqual(self.lan("/api/plan")[0], 401)
            self.assertEqual(self.lan("/api/import")[0], 401)
            self.assertEqual(self.lan("/api/status")[1]["voters"], [])                       # F15
            self.assertEqual(self.lan("/api/plan", headers={"X-Fooodie-Key": k})[0], 200)   # a confirmed card
            self.assertEqual(self.lan("/api/plan", headers={"X-Api-Key": read})[0], 200)    # a read-only key
            self.assertEqual(self.lan("/api/status", headers={"X-Api-Key": read})[1]["voters"], NAMES.split(","))
            self.assertEqual(self.lan("/api/plan", headers={"X-Api-Key": read, "Host": "evil.example"})[0], 403)
            self.assertEqual(self.lan("/card.js")[0], 200)

    def test_f22_blank_bearer_is_no_key(self):
        s, r = self.lan("/api/vote", {"suggestion_id": 1}, headers={"Authorization": "Bearer "})
        self.assertEqual(s, 403)
        self.assertIn("home_network_write", r["error"])

    def test_a_forbidden_request_is_no_use_of_the_key(self):
        k = new_key("", "read")
        db.run("UPDATE api_keys SET last_used=1.0")
        self.assertEqual(self.call("/api/import", raw=b"{}", headers={"X-Api-Key": k})[0], 403)
        self.assertEqual(db.one("SELECT last_used FROM api_keys")["last_used"], 1.0)     # not renewed

    def test_a_refused_body_is_no_use_of_the_key(self):
        k = new_key(A)                                                       # a device key
        db.run("UPDATE api_keys SET last_used=?", time.time() - 3600)
        before = db.one("SELECT last_used FROM api_keys")["last_used"]
        too_large = {"X-Api-Key": k, "Content-Length": str(5 * 1024 * 1024)}
        self.assertEqual(self.call("/api/vote", raw=b"{}", headers=too_large)[0], 413)
        self.assertEqual(self.call("/api/vote", raw=b"{not json", headers={"X-Api-Key": k})[0], 400)
        for body in (b"[]", b'"[1]"', b'"{not json"'):                    # not an object (also as rest_command text)
            self.assertEqual(self.call("/api/vote", raw=body, headers={"X-Api-Key": k})[0], 400)
        self.assertEqual(db.one("SELECT last_used FROM api_keys")["last_used"], before)  # not renewed
        self.as_key(k, "/api/vote", {"suggestion_id": 1})                    # a body it may send: its use
        self.assertGreater(db.one("SELECT last_used FROM api_keys")["last_used"], before)

    def test_an_expired_key_is_refused_before_the_body_is_read(self):
        k = new_key(A)
        long_ago = time.time() - (self.server.DEVICE_DAYS + 1) * 86400
        db.run("UPDATE api_keys SET last_used=?, created=?", long_ago, long_ago)
        announced = {"X-Api-Key": k, "Content-Length": str(5 * 1024 * 1024)}
        self.assertEqual(self.call("/api/import", raw=b"{}", headers=announced)[0], 401)   # never 413 or a large read
        self.assertIsNone(db.one("SELECT 1 FROM api_keys"))                                 # and ended

    def test_a_key_gone_while_the_body_was_read(self):
        k = new_key(A)
        def gone_after_the_body(row, key, person_only=False, renew=True):
            return None if renew else row                                   # there when checked, gone when renewed
        with mock.patch.object(self.server, "_in_use", side_effect=gone_after_the_body) as in_use:
            s = self.as_key(k, "/api/vote", {"suggestion_id": 1})[0]
        self.assertEqual(in_use.call_count, 2)
        self.assertEqual(s, 401)

    def test_a_row_without_fast_hash_is_matched_by_its_hash(self):
        k = new_key(A)
        row = keys.lookup(k, "x")
        db.run("UPDATE api_keys SET fast=NULL, hash='another key' WHERE id=?", row["id"])    # the id reused meanwhile
        self.assertIsNone(self.server._in_use(dict(row, fast=None), k))   # not this key: no match by NULL = NULL
        db.run("UPDATE api_keys SET hash=? WHERE id=?", row["hash"], row["id"])
        self.assertIsNotNone(self.server._in_use(dict(row, fast=None), k))   # the same key from before 0.9.2

    def test_a_read_key_on_the_device_channel_is_not_renewed(self):
        k = new_key("", "read")
        db.run("UPDATE api_keys SET last_used=?", time.time() - 3600)
        before = db.one("SELECT last_used FROM api_keys")["last_used"]
        self.as_key(k, "/api/plan")                                          # as an API key: its use
        self.assertGreater(db.one("SELECT last_used FROM api_keys")["last_used"], before)
        db.run("UPDATE api_keys SET last_used=?", before)
        self.call("/api/plan?key=" + k)                                       # as a device key: no use, no identity
        self.assertEqual(db.one("SELECT last_used FROM api_keys")["last_used"], before)

    def test_new_keys_wait_while_the_pepper_is_not_safely_stored(self):
        with mock.patch.object(keys, "key_hash", side_effect=OSError("key pepper not safely on disk yet")):
            self.assertEqual(self.ingress(A, "/api/key", {"name": "Shortcut", "permission": "full"})[0], 503)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys")["n"], 0)                 # no broken key

    def test_a_key_the_database_cannot_store_gives_503(self):
        real = db.run

        def locked(sql, *a):
            if sql.startswith("INSERT INTO api_keys"):
                raise sqlite3.OperationalError("database is locked")
            return real(sql, *a)
        with mock.patch.object(db, "run", side_effect=locked):
            s, r = self.ingress(A, "/api/key", {"name": "Shortcut", "permission": "full"})
        self.assertEqual(s, 503)
        self.assertNotIn("key", r)                                           # never a key that was not stored

    def test_device_confirmation_needs_no_storage(self):
        with mock.patch.object(keys, "lookup", side_effect=OSError(5, "I/O error")), \
                mock.patch.object(keys, "fast_hash", side_effect=OSError(5, "I/O error")):
            code, v = self.ingress(A, "/api/device", {"device": "tab96", "old": "fp_x"})
        self.assertEqual((code, v["key"], v["who"]), (200, None, A))       # no key issued: nothing to read or write
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys")["n"], 0)

    def test_a_locked_database_during_the_key_check_gives_503(self):
        import sqlite3
        k = new_key(A)
        with mock.patch.object(self.server, "_in_use", side_effect=sqlite3.OperationalError("database is locked")):
            self.assertEqual(self.as_key(k, "/api/plan")[0], 503)
            self.assertEqual(self.call("/api/plan?key=" + k)[0], 503)

    def test_a_pepper_that_cannot_be_read_gives_503(self):
        k = new_key(A)
        for case, target in (("lookup", "lookup"), ("use", "_in_use")):
            owner = keys if target == "lookup" else self.server
            with self.subTest(case), mock.patch.object(owner, target, side_effect=OSError(5, "I/O error")):
                self.assertEqual(self.as_key(k, "/api/plan")[0], 503)        # an answer, try again later
        with mock.patch.object(keys, "lookup", side_effect=OSError(5, "I/O error")):
            self.assertEqual(self.as_device(A, "/api/plan")[0], 503)          # a dashboard card's device key too

    def test_f2_read_key_is_refused_before_the_body(self):
        k = new_key("", "read")
        h = {"X-Api-Key": k, "Content-Length": str(150 * 1024 * 1024)}
        s, _r = self.call("/api/import", raw=b"{}", headers=h)
        self.assertEqual(s, 403)                                  # not 413/200: nothing was read

    def test_f6_unknown_keys_are_cheap_and_throttled(self):
        k = new_key(A)
        self.assertEqual(keys.lookup(k, "x")["who"], A)          # first use: stores the fast hash
        with mock.patch.object(keys, "key_hash", side_effect=AssertionError("no slow hash")), \
                mock.patch.object(keys, "_old_hash", side_effect=AssertionError("no PBKDF2")):
            self.assertEqual(keys.lookup(k, "x")["who"], A)
            self.assertIsNone(keys.lookup("fe_" + "y" * 40, "x"))      # every key has its fast hash: no PBKDF2
            self.assertIsNone(keys.lookup("short", "x"))
        keys._fails.clear()
        self.addCleanup(keys._fails.clear)
        for i in range(keys.MAX_FAILS):
            self.assertEqual(self.lan("/api/plan", headers={"X-Api-Key": "fe_wrong%040d" % i})[0], 401)
        # without keys from before 0.9.2 there is no slow hash to guard: still 401 (key gone), never locked out (F18)
        self.assertEqual(self.lan("/api/plan", headers={"X-Api-Key": "fe_wrong_again" + "z" * 30})[0], 401)
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('old', ?, ?, 'full', 1.0)",
               keys._old_hash("fe_oldkey123"), A)
        self.assertEqual(self.lan("/api/plan", headers={"X-Api-Key": "fe_wrong_again" + "z" * 30})[0], 429)
        self.assertEqual(self.lan("/api/plan", headers={"X-Api-Key": k})[0], 200)      # a known key still works

    def test_f40_own_stars_only_for_a_verified_person(self):
        with mock.patch("preferences.my_at", return_value={"1": 5}):
            p = self.from_ha("/api/plan?days=2&who=" + urllib.parse.quote(A))[1]                     # name only sent along
            self.assertFalse(any("my_stars" in t for t in p["days"]))
            p = self.as_device(A, "/api/plan?days=2")[1]                          # confirmed device
            self.assertTrue(any(t.get("my_stars") == {"1": 5} for t in p["days"]))

    def test_new_keys_have_the_fast_hash(self):
        with mock.patch("ha_users.is_ha_admin", return_value=True):
            s, r = self.ingress(A, "/api/key", {"name": "Script", "permission": "full"})
        self.assertEqual(s, 200, r)
        self.assertIsNotNone(db.one("SELECT fast FROM api_keys WHERE fast=?", keys.fast_hash(r["key"])))


if __name__ == "__main__":
    unittest.main()
