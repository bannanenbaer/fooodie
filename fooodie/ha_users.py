# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Home Assistant users: who is an administrator in HA (only they may change Fooodie's settings).

HA only tells this over its WebSocket API (config/auth/list). A tiny client using the standard library is enough for one
request; the result is cached for a minute. Ingress tells us the HA user id of the person (X-Remote-User-Id).
"""
import base64
import json
import os
import socket
import ssl
import struct
import threading
import time
import urllib.parse

import ha

URL = os.environ.get("HA_WS", "http://supervisor/core/websocket")
# HA directly (not via the Supervisor): there a person's login applies – for “who am I” of the dashboard cards
CORE_WS = [x for x in os.environ.get("HA_WS_CORE", "http://homeassistant:8123/api/websocket https://homeassistant:8123/api/websocket").split() if x]
_cache = {"ts": 0.0, "user": None}
_lock = threading.Lock()


class _WS:
    def __init__(self, url, timeout=10):
        u = urllib.parse.urlparse(url)
        tls = u.scheme in ("https", "wss")
        self.s = socket.create_connection((u.hostname, u.port or (443 if tls else 80)), timeout=timeout)
        if tls:                                   # HA with its own certificate on 8123 (internal, the name does not match)
            ctx = ssl.create_default_context()
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            self.s = ctx.wrap_socket(self.s)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(("GET %s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (u.path or "/", u.hostname, key)).encode())
        buffer = b""
        while b"\r\n\r\n" not in buffer:
            d = self.s.recv(4096)
            if not d:
                raise ConnectionError("WebSocket handshake failed")
            buffer += d
        header, self.rest = buffer.split(b"\r\n\r\n", 1)
        if b" 101 " not in header.split(b"\r\n", 1)[0]:
            raise ConnectionError("WebSocket refused: %r" % header[:80])

    def _read(self, n):
        while len(self.rest) < n:
            d = self.s.recv(65536)
            if not d:
                raise ConnectionError("WebSocket closed")
            self.rest += d
        d, self.rest = self.rest[:n], self.rest[n:]
        return d

    def send(self, obj, opcode=1):
        data = json.dumps(obj).encode() if opcode == 1 else obj
        mask = os.urandom(4)
        n = len(data)
        header = bytearray([0x80 | opcode])
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            header += bytes([0x80 | 127]) + struct.pack(">Q", n)
        self.s.sendall(bytes(header) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def receive(self):
        parts = b""
        while True:
            a, b = self._read(2)
            fin, opcode, n = a & 0x80, a & 0x0F, b & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b & 0x80 else None
            d = self._read(n)
            if mask:
                d = bytes(x ^ mask[i % 4] for i, x in enumerate(d))
            if opcode == 9:                       # ping -> pong
                self.send(d, opcode=10)
                continue
            if opcode == 8:
                raise ConnectionError("WebSocket closed by HA")
            parts += d
            if fin:
                return json.loads(parts.decode())

    def to(self):
        try:
            self.s.close()
        except OSError:
            pass


def _user_load():
    ws = _WS(URL)
    try:
        ws.receive()                                   # auth_required
        ws.send({"type": "auth", "access_token": ha._token()})
        if ws.receive().get("type") != "auth_ok":
            raise PermissionError("HA refused the token")
        ws.send({"id": 1, "type": "config/auth/list"})
        while True:
            m = ws.receive()
            if m.get("id") == 1:
                if not m.get("success"):
                    raise PermissionError(str(m.get("error")))
                return m.get("result") or []
    finally:
        ws.to()


def user():
    """HA users [{id, name, is_admin …}] or None if HA does not tell."""
    with _lock:
        if _cache["user"] is not None and time.time() - _cache["ts"] < 60:
            return _cache["user"]
        if not ha.available():
            return None
        try:
            items = _user_load()
        except Exception as e:  # noqa: BLE001
            print("HA users not readable: %s" % e, flush=True)
            items = None
        _cache.update(ts=time.time(), user=items)
        return items


def _admin(u):
    return bool(u.get("is_admin") or u.get("is_owner") or "system-admin" in (u.get("group_ids") or []))


def admins():
    """Names of the real people with administrator rights in HA."""
    return sorted(u.get("name") for u in (user() or []) if u.get("name") and _admin(u) and not u.get("system_generated"))


def is_ha_admin(user_id, name=None):
    """True/False – or None if HA does not tell (then the app's admin list decides)."""
    items = user()
    if items is None or not (user_id or name):
        return None
    for u in items:
        if (user_id and u.get("id") == user_id) or (not user_id and name and u.get("name") == name):
            return _admin(u)
    return False


def people():
    """Real people in HA (no system users) – for the choice in the setup."""
    return sorted(u.get("name") for u in (user() or []) if u.get("name") and not u.get("system_generated") and u.get("is_active", True))


_token_error = []          # times of failed token checks (slows down guessing, protects against the HA IP ban)


_JWT_CHARS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-")


def who_off_token(token):
    """Name of the HA person this access token belongs to (the dashboard card sends the one of its login) – or None.
    HA checks the token itself; the app does not store it and only uses it for this one question."""
    token = str(token or "").strip()
    parts = token.split(".")
    if not token or len(token) > 4000 or len(parts) != 3 or not all(p and set(p) <= _JWT_CHARS for p in parts):
        return None                                  # no HA access token (JWT) – do not even try it with HA
    now = time.time()
    _token_error[:] = [t for t in _token_error if now - t < 600]
    if len(_token_error) >= 5:
        return None                                  # zu viele Fehlversuche in 10 Minuten
    name = _who_off_token(token)
    if not name:
        _token_error.append(now)
    return name


def _who_off_token(token):
    for url in CORE_WS:
        try:
            ws = _WS(url, timeout=8)
        except Exception:  # noqa: BLE001 – next address (http/https)
            continue
        try:
            ws.receive()                                   # auth_required
            ws.send({"type": "auth", "access_token": token})
            if ws.receive().get("type") != "auth_ok":
                return None                                  # token invalid/expired
            ws.send({"id": 1, "type": "auth/current_user"})
            while True:
                m = ws.receive()
                if m.get("id") == 1:
                    u = m.get("result") or {}
                    return u.get("name") if m.get("success") and u.get("name") and not u.get("system_generated") else None
        except Exception as e:  # noqa: BLE001
            print("HA login check failed: %s" % e, flush=True)
            return None
        finally:
            ws.to()
    print("HA login check: HA not reachable (%s)" % " / ".join(CORE_WS), flush=True)
    return None


def run(item_id, run_id):
    """Did the request really come from a run of the voice automation `item_id`? The app trusts nothing sent along,
    but looks for the trace with the id `run_id` (context.id) – only HA itself can create it.
    -> None (no such run) or {"user_id": HA user who spoke – None for speakers}."""
    run_id = str(run_id or "").strip()
    if not run_id or not item_id or not ha.available():
        return None
    ws = _WS(URL)
    try:
        ws.receive()
        ws.send({"type": "auth", "access_token": ha._token()})
        if ws.receive().get("type") != "auth_ok":
            return None
        no = [0]

        def question(m):
            no[0] += 1
            ws.send(dict(m, id=no[0]))
            while True:
                a = ws.receive()
                if a.get("id") == no[0]:
                    return a.get("result") if a.get("success") else None

        runs = question({"type": "trace/list", "domain": "automation", "item_id": item_id}) or []
        runs = sorted(runs, key=lambda t: (t.get("timestamp") or {}).get("start") or "", reverse=True)[:5]
        for t in runs:
            d = question({"type": "trace/get", "domain": "automation", "item_id": item_id, "run_id": t.get("run_id")}) or {}
            if (d.get("context") or {}).get("id") != run_id:
                continue
            for step, entries in (d.get("trace") or {}).items():
                if not step.startswith("trigger"):
                    continue
                for e in entries or []:
                    ui = (((e.get("changed_variables") or {}).get("trigger") or {}).get("user_input") or {})
                    return {"user_id": ((ui.get("context") or {}).get("user_id")) or None}
            return {"user_id": None}
        return None
    except Exception as e:  # noqa: BLE001
        print("Voice assistant: run not readable: %s" % e, flush=True)
        return None
    finally:
        ws.to()
