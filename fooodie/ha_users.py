"""Home Assistant users: who is an administrator in HA (only they may change Fooodie's settings).

HA only tells this over its WebSocket API (config/auth/list). A tiny client using the standard library is enough for one
request; the result is cached for a minute. Ingress tells us the HA user id of the person (X-Remote-User-Id).
"""
import base64
import json
import os
import re
import socket
import ssl
import struct
import threading
import time
import urllib.parse

import ha

URL = os.environ.get("HA_WS", "http://supervisor/core/websocket")
# HA direkt (nicht über den Supervisor): dort gilt die Anmeldung einer Person – für „wer bin ich“ der Dashboard-Karten
CORE_WS = [x for x in os.environ.get("HA_WS_CORE", "http://homeassistant:8123/api/websocket https://homeassistant:8123/api/websocket").split() if x]
_cache = {"ts": 0.0, "user": None}
_lock = threading.Lock()


class _WS:
    def __init__(self, url, timeout=10):
        u = urllib.parse.urlparse(url)
        tls = u.scheme in ("https", "wss")
        self.s = socket.create_connection((u.hostname, u.port or (443 if tls else 80)), timeout=timeout)
        if tls:                                   # HA mit eigenem Zertifikat auf 8123 (intern, Name passt nicht)
            ctx = ssl.create_default_context()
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
    """HA-Benutzer [{id, name, is_admin …}] oder None, wenn HA sie nicht verrät."""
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
    """Namen der echten Personen mit Administratorrechten in HA."""
    return sorted(u.get("name") for u in (user() or []) if u.get("name") and _admin(u) and not u.get("system_generated"))


def is_ha_admin(user_id, name=None):
    """True/False – oder None, wenn HA es nicht verrät (dann entscheidet die Admin-Liste der App)."""
    items = user()
    if items is None or not (user_id or name):
        return None
    for u in items:
        if (user_id and u.get("id") == user_id) or (not user_id and name and u.get("name") == name):
            return _admin(u)
    return False


def people():
    """Echte Personen in HA (keine System-Benutzer) – für die Auswahl in der Einrichtung."""
    return sorted(u.get("name") for u in (user() or []) if u.get("name") and not u.get("system_generated") and u.get("is_active", True))


_token_error = []          # Zeitpunkte fehlgeschlagener Token-Prüfungen (bremst Durchprobieren, schützt vor HA-IP-Sperre)


def who_off_token(token):
    """Name der HA-Person, der dieses Zugangs-Token gehört (die Dashboard-Karte schickt das ihrer Anmeldung) – oder None.
    HA prüft das Token selbst; die App speichert es nicht und nutzt es nur für diese eine Frage."""
    token = str(token or "").strip()
    if not token or len(token) > 4000 or not re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", token):
        return None                                  # kein HA-Zugangs-Token (JWT) – gar nicht erst bei HA probieren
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
        except Exception:  # noqa: BLE001 – nächste Adresse (http/https)
            continue
        try:
            ws.receive()                                   # auth_required
            ws.send({"type": "auth", "access_token": token})
            if ws.receive().get("type") != "auth_ok":
                return None                                  # Token ungültig/abgelaufen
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
    """Kam die Anfrage wirklich aus einem Lauf der Sprach-Automation `item_id`? Die App vertraut keiner mitgeschickten Angabe,
    sondern sucht den Ablauf (Trace) mit der Kennung `lauf_id` (context.id) – den kann nur HA selbst anlegen.
    -> None (kein solcher Lauf) oder {"user_id": HA-Benutzer, der gesprochen hat – None bei Lautsprechern}."""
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
