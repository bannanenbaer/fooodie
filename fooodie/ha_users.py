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
import struct
import threading
import time
import urllib.parse
from typing import Any, TypedDict

import ha
import runtime

URL = runtime.get("HA_WS", "http://supervisor/core/websocket")


class _UserCache(TypedDict):
    ts: float
    user: list[dict[str, Any]] | None


_cache: _UserCache = {"ts": 0.0, "user": None}
_lock = threading.Lock()


class _WS:
    def __init__(self, url, timeout=10):
        u = urllib.parse.urlparse(url)
        if u.scheme not in ("http", "ws") or u.hostname not in ("supervisor", "127.0.0.1", "localhost"):   # localhost: tests
            # only the Supervisor's internal proxy, authenticated with the app's own Supervisor token – no person's login
            # is ever sent anywhere, so there is no unverified TLS connection to worry about
            raise ValueError("Only the Supervisor WebSocket is supported: %s" % url)
        self.s = socket.create_connection((u.hostname, u.port or 80), timeout=timeout)
        try:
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
        except OSError:                 # refused or broken off: the socket does not stay open
            self.s.close()
            raise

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
    if ha.bridge is not None:                          # integration: Home Assistant's own user list, in-process
        return ha.bridge.users()
    ws = _WS(URL)
    try:
        ws.receive()                                   # auth_required
        ws.send({"type": "auth", "access_token": ha.token()})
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
        except ha.ERRORS as e:
            print("HA users not readable: %s" % e, flush=True)
            items = None
        _cache.update({"ts": time.time(), "user": items})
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


RUN_AGE = 120                  # a voice run counts only shortly after it started …
_used_runs: dict[str, float] = {}      # … and only once (F8): run id -> time
# … and never one that began before this Fooodie started: the used ones above are only in memory, so after a restart a
# run of the last two minutes could be used a second time (F21)
STARTED = time.time()
_runs_lock = threading.Lock()


def _run_fresh(trace):
    """True if the run started at most RUN_AGE seconds ago – and not before this Fooodie started (F21)."""
    import datetime as dt
    try:
        start = dt.datetime.fromisoformat(str((trace.get("timestamp") or {}).get("start") or "").replace("Z", "+00:00"))
    except ValueError:
        return False
    if start.tzinfo is None:
        start = start.replace(tzinfo=dt.timezone.utc)
    return abs(time.time() - start.timestamp()) <= RUN_AGE and start.timestamp() >= STARTED


def _use_run(run_id):
    """Mark a run id as used -> False if it was used before."""
    now = time.time()
    with _runs_lock:
        for k in [k for k, t in _used_runs.items() if now - t > 2 * RUN_AGE]:
            del _used_runs[k]
        if run_id in _used_runs:
            return False
        _used_runs[run_id] = now
        return True


def run(item_id, run_id):
    """Did the request really come from a run of the voice automation `item_id`? The app trusts nothing sent along,
    but looks for the trace with the id `run_id` (context.id) – only HA itself can create it. A run counts once and only
    within RUN_AGE seconds, so another HA user cannot replay someone else's run (F8).
    Only a conversation trigger counts, and the run also tells what was said (its intent and slots), so a request
    cannot borrow a run for another command.
    -> None (no such run) or {"user_id": HA user who spoke – None for speakers, "intent", "slots", "device"}."""
    run_id = str(run_id or "").strip()
    if not run_id or not item_id or not ha.available():
        return None
    with _runs_lock:
        if run_id in _used_runs:
            return None
    ws = _WS(URL)
    try:
        ws.receive()
        ws.send({"type": "auth", "access_token": ha.token()})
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
            if not _run_fresh(t) or not _use_run(run_id):
                return None
            for step, entries in (d.get("trace") or {}).items():
                if not step.startswith("trigger"):
                    continue
                for e in entries or []:
                    trig = (e.get("changed_variables") or {}).get("trigger") or {}
                    if trig.get("platform") != "conversation":
                        return None        # started by hand (automation.trigger) or otherwise: nobody spoke (F4, F23)
                    ui = trig.get("user_input") or {}
                    return {"user_id": ((ui.get("context") or {}).get("user_id")) or None,
                            "intent": str(trig.get("id") or ""), "slots": dict(trig.get("slots") or {}),
                            "device": str(trig.get("satellite_id") or trig.get("device_id") or "")}
            return None                    # no trigger step: no sentence was recognised in this run
        return None
    except ha.ERRORS as e:
        print("Voice assistant: run not readable: %s" % e, flush=True)
        return None
    finally:
        ws.to()
