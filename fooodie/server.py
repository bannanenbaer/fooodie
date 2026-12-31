# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fooodie as a Home Assistant app: the HTTP transport around the shared API (api.py).

Runs as a Home Assistant app (port 8098, Ingress sidebar “Fooodie”). The sidebar and dashboard cards talk to it through
Ingress (there the logged-in HA user comes from the Supervisor), cards without Ingress through rest_command with an API
key. This file only decides who is asking (Ingress header, API key) and serves the answer; the API itself is api.py.
Endpoints: see README.md.
"""
import contextlib
import datetime as dt
import fnmatch
import http.client
import io
import glob
import hashlib
import secrets
import tempfile
import json
import os

import keys
import migrate


def _options_load(path="/data/options.json"):
    """Settings of the app as environment variables (before the other modules are imported)."""
    import options
    o = options.read(path)
    if not o:
        return
    pairs = {"FOOODIE_PHONES": ",".join(o.get("notify") or []), "FOOODIE_VOTERS": ",".join(o.get("voters") or []),
             "ADMINS": ",".join(o.get("admins") or []), "OLLAMA_URL": o.get("ollama_url"), "OLLAMA_MODEL": o.get("ollama_model"),
             "GEMINI_KEY": o.get("gemini_key"), "CLAUDE_KEY": o.get("claude_key"), "AI_HA_ENTITY": o.get("ai_ha"),
             "FOOODIE_LIST": o.get("shopping_list"), "FOOODIE_DAYS": str(o.get("days") or 7),
             "FOOODIE_TV_CAST": o.get("tv_cast"), "FOOODIE_TV_ON": o.get("tv_switch_on"),
             "FOOODIE_NAS": o.get("nas_folder"), "FOOODIE_NAS_MODE": o.get("nas_mode"),
             "FOOODIE_NAS_FROM_MB": str(o.get("nas_from_mb") or ""), "FOOODIE_READ_ONLY": ",".join(o.get("read_only") or []),
                 "FOOODIE_ONLY_LISTED_USERS": "true" if o.get("only_listed_users") else "false",
             "FOOODIE_PANTRY": "true" if o.get("pantry") else "false", "FOOODIE_PRINT_SCRIPT": o.get("print_script"),
             "FOOODIE_PRINTER": o.get("printer"), "AI_IMAGES": o.get("ai_images"),
             "IMAGE_SERVER": o.get("image_server"), "IMAGE_SERVER_KIND": o.get("image_server_kind")}
    for k, v in pairs.items():
        if v:
            os.environ[k] = str(v)
    if os.path.isdir("/homeassistant"):
        os.environ.setdefault("OLLAMA_BUSY_FILE", "/homeassistant/.ollama_busy")   # = /config/.ollama_busy in HA


migrate.files()          # data of 0.7.0 and earlier (German file names) – before anything reads /data
_options_load()
migrate.nas(os.environ.get("FOOODIE_NAS"))
import re
import socket
import sys
import sqlite3
import threading
import time
import urllib.parse
from collections.abc import Callable
from typing import TypedDict, cast
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import api
import classify
import filters
import ha
import i18n
import net
import pantry
import plan
import recipe_import
import recipe_search
import reminders
import runtime
import settings
import shopping
import signal
import announce
import timers
import ai
import assist
import pathlib
import db as db
from i18n import _

PORT = int(os.environ.get("PORT", "8098"))
MAX_REQUEST = 200 * 1024 * 1024      # 8 photos/PDFs of 20 MB each as base64 fit, no more
HERE = os.path.dirname(os.path.abspath(__file__))
SUPERVISOR = "172.30.32.2"       # Ingress requests come from here, with the logged-in HA user in the header
HA_CORE = "172.30.32.1"          # HA itself (rest_command of dashboard cards, automations) – other apps in the 172.30.x network are not
# who holds what in memory at the same time; the first two until the request is answered, as its data stays until then
_LARGE = runtime.Slots(3, 2)          # large uploads: at most three, two of them of one person
_MEDIUM = runtime.Slots(12, 3)        # bodies above SMALL_BODY of known callers, a few per person
_ANONYMOUS = runtime.Slots(8, 4)      # bodies of callers without key while they are read, not all for one address
SMALL_BODY = 256 * 1024          # a body up to this size needs no slot – and is all that someone in the sidebar who may only view can send
ASSIST_BODY = 64 * 1024          # a sentence of the voice assistant; it has no key and waits for no slot
SHOPPING_KEY_PATHS = {"/shopping/fill", "/shopping/barcode", "/shopping/descriptions", "/status"}   # key “shopping only”
_PUBLIC_GET = re.compile(r"^(?:/api)?(?:|/index\.html|/card\.js|/status|/languages|/language/[a-z]{2,3}|/image/[\w.]+)$")   # F25


class _HaNames(TypedDict):
    ts: float
    names: tuple[str, ...]
    origins: tuple[str, ...]


_ha_names_cache: _HaNames = {"ts": 0.0, "names": (), "origins": ()}


def _ha_names():
    """Names under which HA can be reached (internal/external address from HA) – for the host check on the direct port."""
    if time.time() - _ha_names_cache["ts"] > 600:
        _ha_names_cache["ts"] = time.time()
        try:
            c = (ha.call("/config", timeout=10) or {}) if ha.available() else {}
            urls = [urllib.parse.urlparse(c.get(k) or "") for k in ("internal_url", "external_url")]
            _ha_names_cache["names"] = tuple(u.hostname or "" for u in urls)
            _ha_names_cache["origins"] = tuple("%s://%s" % (u.scheme, u.netloc.lower()) for u in urls
                                               if u.scheme in ("http", "https") and u.hostname)
        except ha.ERRORS:
            pass
    return _ha_names_cache["names"] + tuple(x.strip() for x in os.environ.get("FOOODIE_HOSTS", "").split(",") if x.strip())


LOCAL_NAMES = ("localhost", "127.0.0.1", "[::1]", "homeassistant", "homeassistant.local")


def _allowed_origins():
    """Origins of our own HA frontend that may read the app's answers (CORS): the addresses HA reports, its usual local
    names and FOOODIE_HOSTS – each as http/https with and without the HA port 8123."""
    _ha_names()
    hosts = [h for h in _ha_names() if h] + list(LOCAL_NAMES)
    res = set(_ha_names_cache["origins"])
    for h in hosts:
        h = h.lower()
        for scheme in ("http", "https"):
            res.update(("%s://%s" % (scheme, h), "%s://%s:8123" % (scheme, h)))
    return res


DEVICE_DAYS = 90                 # a device key nobody used for 90 days is refused (F32); none is issued any more


def device_expired(row):
    """A device key nobody used for DEVICE_DAYS – also while the app runs without a restart. last_used may be up to
    LAST_USED_STEP older than the last use: that much longer, so no key in use goes early."""
    return (row["last_used"] or row["created"] or 0) < time.time() - DEVICE_DAYS * 86400 - LAST_USED_STEP


_PAGES: dict[str, tuple[tuple[int, int], bytes, str]] = {}   # name -> (mtime_ns, size), bytes, ETag
_PAGES_LOCK = threading.Lock()


def _page_bytes(name):
    """A page's bytes and ETag, read from disk only when its time or size changed (an app update)."""
    p = pathlib.Path(HERE, name)
    st = p.stat()
    with _PAGES_LOCK:
        hit = _PAGES.get(name)
        if hit and hit[0] == (st.st_mtime_ns, st.st_size):
            return hit[1], hit[2]
        b = p.read_bytes()
        tag = '"%s"' % hashlib.sha256(b).hexdigest()[:32]
        _PAGES[name] = ((st.st_mtime_ns, st.st_size), b, tag)
        return b, tag


LAST_USED_STEP = 3600      # last_used is written at most once an hour: not a write on every request of a card


def _in_use(row, key, person_only=False, renew=True):
    """The api_keys row of a key just used, as it is now, or None. Read again in one transaction with the presented key
    (its old or – upgraded meanwhile – its new fast hash, never a new key that got the same id): a device key unused for
    DEVICE_DAYS is deleted, not renewed (whichever header brings it); any other is renewed (last_used) – with person_only
    (the device-key channel) only a device key. Without renew only checked (a POST before its body passed every check)."""
    if not row:
        return None
    with db.transaction():             # nobody writes in between
        now = db.one("SELECT * FROM api_keys WHERE id=? AND (fast=? OR (fast IS NULL AND hash=?))",
                     row["id"], keys.fast_hash(key), row["hash"])
        if now and now["permission"] == "person" and device_expired(now):
            db.run("DELETE FROM api_keys WHERE id=?", now["id"])
            now = None
        elif now and renew and (now["permission"] == "person" or not person_only) \
                and time.time() - (now["last_used"] or 0) >= LAST_USED_STEP:
            db.run("UPDATE api_keys SET last_used=? WHERE id=?", time.time(), now["id"])
    if now is None:
        keys.forget()
    return now


def retire_device_keys():
    """Once at start: every device key goes – dashboard cards reach Fooodie through Ingress now (no key needed)."""
    n = db.changed("DELETE FROM api_keys WHERE permission='person'")
    keys.forget()
    if n:
        print("Device keys removed (dashboard cards use Ingress now): %d" % n, flush=True)
    return n


def pdf_images_catch_up():
    """Once at start: recipes from PDFs without a picture get the largest photo of the PDF (did not exist before 1.6.2)."""
    import read
    with runtime.keep_going():
        for j in db.rows("SELECT recipe_id, text FROM imports WHERE status='done' AND recipe_id IS NOT NULL AND " + api.MARKER_SQL):
            r = db.one("SELECT id, image, picture_removed FROM recipes WHERE id=?", j["recipe_id"])
            if not r or r["image"] or r["picture_removed"]:
                continue
            for p in api.upload_paths(j["text"]):
                if os.path.exists(p) and read.is_pdf(p):
                    b = read.pdf_image(p)
                    if b:
                        if recipe_import.image_add(r["id"], pathlib.Path(b).read_bytes()):
                            print(_('Picture from PDF added for recipe %d') % r["id"], flush=True)
                        break


def _backup_folder_ok(nas, folder):
    """The backup folder on the share: no link, and really inside the NAS folder. Else no backup is written (F37)."""
    if os.path.islink(folder) or not os.path.isdir(folder):
        return False
    real, base = os.path.realpath(folder), os.path.realpath(nas)
    return os.path.dirname(real) == base


def _backup_copy(sqlite3, publish):
    """A consistent copy of the database, handed to publish (bytes or an open file). With room on the local disk it is
    made in a file next to the database and streamed from there (the memory holds only a piece); when the disk is
    short of space – exactly when pictures move to the NAS – it is made in memory, as before. Both ways copy with
    SQLite's backup, which stops on a read error: a broken copy is never published (serialize of the database
    itself would fill an unreadable page with zeros and go on)."""
    where = os.path.dirname(os.path.abspath(db.PATH))
    # copies left behind by a stop in the middle (power cut, restart): gone before a new one is made – they hold the
    # same allergies and names as the database and would otherwise fill the disk run after run
    for stale in glob.glob(os.path.join(glob.escape(where), ".backup-*.db")):
        with contextlib.suppress(OSError):
            os.remove(stale)
    size =sum(os.path.getsize(p) for p in (db.PATH, db.PATH + "-wal") if os.path.isfile(p))
    if recipe_import.free_mb(where) * 1024 * 1024 < 2 * size + 64 * 1024 * 1024:
        source, copy = sqlite3.connect(db.PATH), sqlite3.connect(":memory:")
        try:
            source.backup(copy)
            data = copy.serialize()
        finally:
            copy.close()
            source.close()
        publish(data)
        return
    fd, local = tempfile.mkstemp(prefix=".backup-", suffix=".db", dir=where)
    os.close(fd)
    try:
        source, copy = sqlite3.connect(db.PATH), sqlite3.connect(local)
        try:
            source.backup(copy)
        finally:
            copy.close()
            source.close()
        with open(local, "rb") as data:
            publish(data)
    finally:
        os.remove(local)


def _backup(nas, backup_dir, sqlite3):
    """Today's database copy into the backup folder of the share (the last 7 are kept). The folder is made and opened
    once, without following a link anywhere on the way, in the NAS folder as trusted when the setting was taken in:
    the copy and the cleanup stay in it, even if someone swaps the backup folder or the NAS folder itself for a link
    (F37, scan 2026-12-19 F31). Where the system cannot open folders (Windows: tests) its path is checked."""
    name = "fooodie-%s.db" % dt.date.today().isoformat()
    try:
        folder = recipe_import.open_nas("backup", nas, readable=True, make=True)
    except OSError:                  # a part of the way is a link (or gone): no backup
        return
    try:
        if folder is None:
            os.makedirs(backup_dir, exist_ok=True)
            if not _backup_folder_ok(nas, backup_dir):
                return
        names = os.listdir(backup_dir if folder is None else folder)
        target = os.path.join(backup_dir, name)
        if name in names and recipe_import.regular_file(target, folder):
            return                       # today's copy exists – a link at its name (even a dangling one) does not count
        # put on the share by write_safely: a link that someone planted at a name there is replaced, never followed (F37)
        _backup_copy(sqlite3, lambda data: recipe_import.write_safely(target, data, 0o600, folder))   # allergies, names
        for old in sorted(n for n in set(names) | {name} if fnmatch.fnmatch(n, "fooodie-*.db"))[:-7]:
            if folder is None:
                os.remove(os.path.join(backup_dir, old))
            else:
                os.remove(old, dir_fd=folder)
        print(_('Database backup to the NAS: %s') % os.path.join(backup_dir, name), flush=True)
    finally:
        if folder is not None:
            os.close(folder)


def _changed(path):
    """When a picture was last changed, for the order only – of a link itself (a dangling one, or a picture removed
    meanwhile, must not stop the others)."""
    try:
        return os.lstat(path).st_mtime
    except OSError:
        return 0.0


def _pictures_to_nas():
    """Space on the VM runs low: its pictures go to the share."""
    if not recipe_import.nas_needed() or not os.path.isdir(recipe_import.IMAGES):
        return
    target = recipe_import.write_folder()
    if len(recipe_import.distinct_folders([target, recipe_import.IMAGES])) == 1:
        return                          # the same folder, maybe spelled another way: nothing to move
    n = 0
    # both folders opened once without following a link on the way (F18): every picture is read, written and removed in
    # them – the picture folder may be set to one on the share, too, and be swapped for a link meanwhile (Copilot on #204)
    with contextlib.ExitStack() as opened:
        def folder_of(d):
            fd = recipe_import.target_folder(d)
            if fd is not None:
                opened.callback(os.close, fd)
            return fd
        source, folder = folder_of(recipe_import.IMAGES), folder_of(target)
        for f in sorted(glob.glob(os.path.join(recipe_import.IMAGES, "*.jpg")), key=_changed):
            with recipe_import.PICTURES:       # one picture at a time: a merge or an upload waits only for it
                if not recipe_import.regular_file(f, source):
                    continue
                # never shutil.move: its copy follows a link planted at the target name on the share
                recipe_import.write_safely(os.path.join(target, os.path.basename(f)), recipe_import.read_regular(f, folder=source),
                                           folder=folder)
                # only after it is written into that very folder
                os.remove(f) if source is None else os.remove(os.path.basename(f), dir_fd=source)
            time.sleep(0.001)            # lets a waiting merge or upload in (the lock is not fair)
            n += 1
    if n:
        print(_('Storage low: %d images moved to the NAS (%s)') % (n, target), flush=True)


def nas_care():
    """Hourly, besides clearing up after a power failure: (1) if space on the VM runs low, move pictures to the NAS; (2) once a day a backup of the
    database to the NAS (the last 7 are kept). The database itself stays on the VM – SQLite on a network share
    can break when the connection drops."""
    import sqlite3
    while True:
        with runtime.keep_going():          # what a power failure left behind, also without a NAS
            if os.path.isdir(recipe_import.IMAGES) and not os.path.islink(recipe_import.IMAGES):
                recipe_import.left_overs_away(recipe_import.IMAGES)
        with runtime.keep_going():          # NAS gone right now: try again next hour
            nas = (os.environ.get("FOOODIE_NAS") or "").strip()
            if nas and os.path.isdir(nas):
                with runtime.keep_going():      # (the backup comes in any case)
                    _pictures_to_nas()
                with runtime.keep_going():
                    images = recipe_import.nas_images()
                    if images and os.path.isdir(images):
                        recipe_import.left_overs_away(images)
                _backup(nas, os.path.join(nas, "backup"), sqlite3)
        time.sleep(3600)


KEEP_ALIVE = 15                   # seconds an idle kept-alive connection may wait for its next request
HEADER_TIME = 45                  # request line and headers in all, the wait on a kept connection included (F19)
MAX_CONNECTIONS = 200             # open connections at once; more are closed right away (F19)
PER_ADDRESS = 20                  # open connections of one address (the sidebar's Supervisor excepted) – so many
#                                   are kept free for Home Assistant Core besides
SUPERVISOR_RESERVE = 20           # slots only the sidebar (Supervisor) may take
BODY_TIME = 120                   # seconds for a whole body: a client sending one byte at a time loses its slot (F14)
KEYLESS_TIME = 20                 # … and for one of a caller without a key
BODY_IDLE = 20                    # … in which nothing at all may arrive: a phone that lost its connection holds no slot
HEADER_BYTES = 64 * 1024          # request line and headers in all (the parser alone keeps 100 lines of 64 KB, F30)
JSON_ITEMS = 200_000              # commas, brackets and braces of one JSON body (F7)


def json_items(raw):
    """How many values a JSON body can at most make, counted without parsing it: every value but the first follows a
    comma or opens a list or object. "[{},{},...]" made 24 times its size in objects (scan 2026-12-19 F7)."""
    return raw.count(b",") + raw.count(b"[") + raw.count(b"{")


class _HeaderReader:
    """rfile while the request line and headers are read: at most `left` bytes in all, then the parser's own
    “line too long” answer (431). Only readline is used there."""

    def __init__(self, raw, left):
        self.raw, self.left = raw, left

    def readline(self, size=-1):
        if self.left <= 0:
            raise http.client.LineTooLong("request headers")
        line = self.raw.readline(self.left if size < 0 else min(size, self.left))
        self.left -= len(line)
        return line


class Handler(BaseHTTPRequestHandler):
    raw_requestline: bytes              # set by the stdlib before parse_request (not in its type stubs)
    timeout = 120                 # do not keep hanging connections open forever (F24)
    server_version = "fooodie/1"
    # keep-alive: one connection serves several requests (fewer connection setups, mostly on direct access). Every answer
    # carries its length; a request whose body was not read closes its connection – its bytes are no next request
    protocol_version = "HTTP/1.1"
    _late = False                 # this connection was cut (_cut): nothing more of it is run

    def version_string(self):
        """The Server header of every answer (refusals too): the app's name only, not the Python version behind it."""
        return self.server_version

    def handle_expect_100(self):
        """“Expect: 100-continue”: the invitation waits for Fooodie's own checks (host, key, size, upload gate) – sent
        right before the body is read (_continue); a refused request gets its final answer instead (RFC 9110 10.1.1)."""
        self._expect = True
        return True

    def _continue(self):
        if getattr(self, "_expect", False):
            self._expect = False
            self.send_response_only(100)
            self.end_headers()

    def _body(self, n, known=True):
        """n bytes of the body within BODY_TIME (not known: KEYLESS_TIME) in all (each read waits at most what is left): a
        client that sends a byte now and then no longer keeps an upload slot for ever. Too slow: what came so far –
        the caller sees it is short and closes the connection. So does a client that sends nothing for BODY_IDLE."""
        end = time.monotonic() + (BODY_TIME if known else min(BODY_TIME, KEYLESS_TIME))
        parts, got = [], 0
        try:
            while got < n:
                left = end - time.monotonic()
                if left <= 0:
                    break
                self.connection.settimeout(min(self.timeout, BODY_IDLE, left))
                chunk = self.rfile.read1(min(n - got, 256 * 1024))
                if not chunk:
                    break
                parts.append(chunk)
                got += len(chunk)
        except (TimeoutError, OSError):
            pass
        finally:
            self.connection.settimeout(self.timeout)
        return b"".join(parts)

    def handle_one_request(self):
        if self._late:                              # cut while the last request was answered
            self.close_connection = True
            return
        if getattr(self, "_served", False):         # waiting for the next request on a kept connection: not for long
            self.connection.settimeout(KEEP_ALIVE)
        self._served = True
        self._unread = False
        self._expect = False
        # one deadline for request line and headers: the timeout above is per read, and a client that sends one byte
        # in time for each would hold this thread for ever (F19)
        self._headers_watch = threading.Timer(HEADER_TIME, self._cut)
        self._headers_watch.daemon = True
        self._headers_watch.start()
        raw, self.rfile = self.rfile, cast(io.BufferedIOBase, _HeaderReader(self.rfile, HEADER_BYTES))
        self._raw_rfile = raw
        self._waits(True)
        try:
            super().handle_one_request()
        finally:
            self._waits(False)
            self._headers_watch.cancel()
            self.rfile = raw

    def _waits(self, on):
        """Whether this connection waits for its client: one of Home Assistant Core's address may then be closed in favour
        of a new one (Server._make_room)."""
        waits = getattr(self.server, "waits", None) if self._ip() == HA_CORE else None
        if waits:
            waits(self.connection, self._cut if on else None)

    def _cut_off(self):
        """Waits for its client no more -> whether it was closed for another one before that: then nothing of it is run."""
        self._waits(False)
        self.close_connection = self.close_connection or self._late
        return self._late

    def _cut(self):
        self._late = True                            # set first: the parser may still hand on what it read so far
        try:
            self.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def parse_request(self):
        self.connection.settimeout(self.timeout)    # a request has begun: the usual time for its headers and body
        ok = super().parse_request()
        self.rfile = getattr(self, "_raw_rfile", self.rfile)     # headers read: the body comes from the connection (F30)
        self._headers_watch.cancel()                # the headers are in: the body has its own limits
        if self._late:
            # cut at the deadline: the end of the stream looked like the end of the headers – nothing of it is run
            self.close_connection = True
            return False
        if not ok:
            return False
        if self.request_version == "HTTP/0.9":
            # no client of the app speaks HTTP/0.9, and Python 3.13+ reads no headers for it (no header map below). A
            # request line cut at the header limit gets that limit's 431 here, as the header read gives it on 3.12
            cut = len(self.raw_requestline) >= HEADER_BYTES and not self.raw_requestline.endswith(b"\n")
            self.send_error(431 if cut else 400, "Request line too long" if cut else "HTTP/0.9 is not supported")
            self.close_connection = True
            return False
        lengths = {v.strip() for v in self.headers.get_all("Content-Length") or []}
        if len(lengths) > 1:                          # where does the body end? No answer to that (RFC 9112 6.3)
            self.send_error(400, "Conflicting Content-Length")
            self.close_connection = True
            return False
        length = next(iter(lengths), "0")
        # any Transfer-Encoding (even empty) or a length that is no plain number: this body is not read – close after it.
        # A broken header line ends the parser's header map early (later Content-Length unseen): close after it as well
        self._unread = bool(getattr(self.headers, "defects", None)) or self.headers.get_all("Transfer-Encoding") is not None \
            or re.fullmatch(r"0+", length) is None
        return True

    def send_error(self, code, message=None, explain=None):
        # an HTTP/0.9 request (no version, or a line cut at the header limit) gets an answer without a status line
        # from the stdlib: every error here has one
        if self.request_version == "HTTP/0.9":
            self.request_version = "HTTP/1.0"
        super().send_error(code, message, explain)

    def _close_if_unread(self):
        """A body that was not read (refused before reading, chunked, bad length) ends the connection after this answer."""
        if getattr(self, "_unread", False):
            self.send_header("Connection", "close")
            self.close_connection = True

    def log_message(self, fmt, *a):
        if os.environ.get("FOOODIE_LOG"):
            super().log_message(fmt, *a)

    def _page(self, name, field_type):
        """panel.html / card.js: read again only when the file changed; a browser that has this version gets a 304."""
        b, tag = _page_bytes(name)
        raw = self.headers.get("If-None-Match") or ""
        asked = {t.strip().removeprefix("W/") for t in raw.split(",")}
        if raw.strip() == "*" or tag in asked:            # "*" alone: any version of the page (RFC 9110 13.1.2)
            self.send_response(304)
            self.send_header("ETag", tag)
            self.send_header("Cache-Control", "no-cache")      # no Content-Length: it would have to be the page's
            self._close_if_unread()
            return self.end_headers()
        self._header(200, field_type, len(b), etag=tag)
        return self.wfile.write(b)

    def _header(self, code, field_type, length, etag=None):
        self.send_response(code)
        self.send_header("Content-Type", field_type)
        if code != 204:                              # a 204 has no body and no length (RFC 9110 8.6)
            self.send_header("Content-Length", str(length))
        if etag:
            self.send_header("ETag", etag)
        origin = self._cors_origin()      # only our own HA frontend, no foreign web page (F26)
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "max-age=86400" if field_type.startswith("image/") else "no-cache")
        self._close_if_unread()
        self.end_headers()

    def _cors_origin(self):
        """Value for Access-Control-Allow-Origin: an entry of our own allowed list – never the value from the request."""
        o = (self.headers.get("Origin") or "").strip().lower().rstrip("/")
        if not o:
            return None
        try:
            oh = (urllib.parse.urlparse(o).hostname or "").lower()
            hh = (self.headers.get("Host") or "").lower()
            hh = hh[1:].split("]")[0] if hh.startswith("[") else hh.rsplit(":", 1)[0]
        except ValueError:
            return None
        if not oh or oh != hh:
            return None
        return next((a for a in sorted(_allowed_origins()) if a == o), None)

    def _renewed(self, k, raw, renew=True):
        """The key row as it is now, renewed – only a request it may make counts as its use (or ends an expired device
        key). None once the answer is sent (key gone or expired meanwhile: 401; storage not readable: 503)."""
        try:
            k = _in_use(k, raw, renew=renew)
        except (OSError, sqlite3.Error):
            self._json({"error": _("Keys cannot be checked right now (storage not readable) – please try again in a moment.")}, 503)
            return None
        if not k:
            self._json({"error": _('Invalid API key.')}, 401)
        return k or None

    def _json(self, o, code=200):
        if code >= 400 and getattr(self, "_quiet", False) and isinstance(o, dict):
            # a card through rest_command: Home Assistant writes the whole payload (device key, nonce) into its log for every
            # answer >= 400 – the card gets 200 with the error and its code instead
            # key_header: did the device key arrive in the header? Only if not may the card fall back to its old YAML –
            # a refusal of a key that did arrive (no access) never moves the key into the address or the payload
            o, code = dict(o, failed=code, key_header=getattr(self, "_header_key", False)), 200
        if getattr(self, "_key_gone", False) and isinstance(o, dict):
            o = dict(o, key_gone=True)      # the card's device key expired or was deleted: the card forgets it
        b = json.dumps(o, ensure_ascii=False).encode()
        self._header(code, "application/json; charset=utf-8", len(b))
        self.wfile.write(b)

    def do_OPTIONS(self):
        self._header(204, "text/plain", 0)

    def do_GET(self):
        self._go("GET")

    def do_POST(self):
        with getattr(self.server, "writing", contextlib.nullcontext)() as refused:
            if refused:                    # on a connection kept open: nothing new is begun any more
                self.close_connection = True
                self._header(503, "text/plain", 0)
                return
            self._go("POST")

    def _go(self, method):
        """One request; the slot its body holds is free again once it is answered."""
        self._slot = None
        if self._cut_off():                # the request is there: answered whatever comes meanwhile
            return
        try:
            self._answer(method)
        finally:
            if self._slot:
                gate, who = self._slot
                gate.release(who)

    def _answer(self, method):
        self._key_gone = False             # the handler serves several requests of one connection
        u = urllib.parse.urlparse(self.path)
        u = u._replace(path=migrate.legacy_path(u.path))          # scripts/automations written for 0.7.0
        q = migrate.legacy_fields({k: v[-1] for k, v in urllib.parse.parse_qs(u.query).items()})
        i18n.apply(self.headers.get("X-Language") or q.get("lang") or (self.headers.get("Accept-Language") or "")[:2])
        data = {}
        ip = self.client_address[0]
        header_key = (self.headers.get("X-Fooodie-Key") or "").strip()      # device key of a card, via the rest_command header
        self._header_key = bool(header_key)
        self._quiet = ip == HA_CORE and (bool(header_key) or "key" in q or bool(self.headers.get("X-Fooodie-Card")))
        # only the Supervisor (Ingress) is trusted by its address: other apps in the host network reach us from
        # HA Core's address too (F14) – they get the host check and, without a key, no family data
        if ip != SUPERVISOR and not net.host_local(self.headers.get("Host")) \
                and not net.host_local(self.headers.get("Host"), _ha_names()):
            return self._json({"error": _("Unknown server name.")}, 403)
        internal = ip in (SUPERVISOR, HA_CORE)
        # API keys (for shortcuts, scripts …): “X-Api-Key: …” or “Authorization: Bearer …” – act as the stored person.
        # Careful: the sidebar (Supervisor) and HA itself send their own “Authorization” – that is not an
        # API key of the app. “Bearer” therefore only counts from outside the HA-internal network (172.30.x).
        raw = (self.headers.get("X-Api-Key") or ("" if internal else re.sub(r"^Bearer\s*", "", self.headers.get("Authorization") or ""))).strip()
        k = None
        if raw:          # looked up once, before anything is read (F2, F6, F15)
            try:
                k = keys.lookup(raw, ip)
            except keys.Throttled:
                return self._json({"error": _("Too many invalid keys – please wait a few minutes.")}, 429)
            except (OSError, sqlite3.Error):    # pepper not readable, database locked: tried again next time
                return self._json({"error": _("Keys cannot be checked right now (storage not readable) – please try again in a moment.")}, 503)
            if not k:
                return self._json({"error": _('Invalid API key.')}, 401)
            if k["permission"] == "shopping" and u.path.rstrip("/").removeprefix("/api") not in SHOPPING_KEY_PATHS:
                return self._json({"error": _("This API key may only fill the shopping list and scan barcodes.")}, 403)
            if method == "POST" and k["permission"] not in ("full", "person", "shopping"):
                return self._json({"error": _('This API key may only read.')}, 403)
            k = self._renewed(k, raw, renew=method != "POST")     # a POST counts once its body passed every check
            if k is None:
                return
        local_test = ip == "127.0.0.1" and os.environ.get("FOOODIE_LOCAL_TEST")
        if method == "POST":
            # check first, then read (F24): from the home network without a key do not even accept it; large bodies only for uploads
            if not internal and not k and not local_test and settings.value("home_network_write") == "only_with_key":
                return self._json({"error": _("Changes from the home network need an API key (setting home_network_write).")}, 403)
            if not internal and not k:          # without a key: JSON only and only from our own page (no foreign web page)
                if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
                    return self._json({"error": _("JSON only.")}, 415)
                if self.headers.get("Origin") and not self._cors_origin():
                    return self._json({"error": _("Foreign origin.")}, 403)
            raw_length = (self.headers.get("Content-Length") or "0").strip()
            # digits only: “+5”, “5_0”, “²” are no length (RFC 9110 8.6); 15 at most, far above any limit, so int() never fails
            if not re.fullmatch(r"[0-9]{1,15}", raw_length):
                return self._json({"error": _("Invalid length.")}, 400)
            n = int(raw_length)
            sidebar = self.headers.get("X-Remote-User-Display-Name") if ip == SUPERVISOR else None
            # a card through rest_command (HA Core): its device key in the header names the person – looked up now, so
            # the body limit follows who it is; HA Core without a key is an unknown caller like any other (F19)
            device = None
            if ip == HA_CORE and not k and header_key:
                try:
                    device = _in_use(keys.lookup(header_key, ip), header_key, person_only=True, renew=False)
                    if device and device["permission"] != "person":
                        device = None       # only a card's device key names a person here (as the later identity step)
                except keys.Throttled:
                    return self._json({"error": _("Too many invalid keys – please wait a few minutes.")}, 429)
                except (OSError, sqlite3.Error):
                    return self._json({"error": _("Keys cannot be checked right now (storage not readable) – please try again in a moment.")}, 503)
            # large uploads only for someone who may change things: a key, a card's device key or a sidebar user whose
            # person may plan (F2) – a device key of someone who may only view is no writer (F25)
            person = (k.get("who") or "") if k else (device or {}).get("who") if device else sidebar
            access = plan.access(person) if (k or device or sidebar) else None
            writer = access == "full"
            # (locked: api.handle says so)
            if sidebar and not plan.locked() \
                    and api.shut_out(api.Caller(sidebar, self.headers.get("X-Remote-User-Id")), u.path):
                # shut out: refused before anything is read
                return self._json({"error": _('No access to Fooodie – please ask an admin.'), "code": "no_access"}, 403)
            known = bool(k or device or (internal and ip != HA_CORE))
            spoken = ip == HA_CORE and not known and re.fullmatch(r"(?:/api)?/assist/?", u.path) is not None
            limit = ASSIST_BODY if spoken else SMALL_BODY if sidebar and not writer else 4 * 1024 * 1024
            if re.search(r"/(?:import|recipe/\d+/image)$", u.path.rstrip("/")):
                limit = MAX_REQUEST if writer else limit
            if n > limit:
                if said := plan.locked():       # the card takes its saved plans away when it hears this
                    return self._json({"code": "locked", "error": said}, 503)
                return self._json({"error": _('Request too large.')}, 413)
            if n:
                large = n > 4 * 1024 * 1024
                gate = (_LARGE if large else _MEDIUM if known and n > SMALL_BODY else None if known or spoken
                        else _ANONYMOUS)                                    # unknown callers: few bodies at a time
                holder = (self.headers.get("X-Remote-User-Id") or "" if ip == SUPERVISOR else "") or person or ip
                if gate is not None and not gate.acquire(holder):
                    return self._json({"error": _("Large uploads are already running – please try again in a moment.")
                                       if large else _("Too many requests at once – please try again in a moment.")}, 503)
                self._slot = (gate, holder) if gate is not None else None
                try:
                    self._continue()                  # every check passed: now the client may send its body
                    self._waits(not known)            # (a slow body without a key gives way to a new connection)
                    body = self._body(n, known)
                    if self._cut_off():
                        return
                    # read in full: the connection may serve the next request (not with a chunked body besides, and
                    # not after a broken header line – a framing header behind it was never seen)
                    self._unread = len(body) != n or self.headers.get_all("Transfer-Encoding") is not None \
                        or bool(getattr(self.headers, "defects", None))
                    if len(body) != n:              # too slow or gone: the connection is closed (_unread)
                        return self._json({"error": _("The upload took too long.")}, 408)
                    if json_items(body) > JSON_ITEMS:  # far more values than any request has: never built (F7)
                        raise ValueError("too many JSON values")
                    data = json.loads(body.decode() or "{}")
                    del body                          # (not twice in memory while the request is answered)
                except (ValueError, RecursionError):  # RecursionError: "[[[[...]]]]" nested deeper than the parser goes
                    return self._json({"error": _('Not valid JSON.')}, 400)
                finally:
                    if gate is _ANONYMOUS:            # held for the reading only: what follows is refused at once
                        gate.release(holder)
                        self._slot = None
            try:
                if isinstance(data, str):      # rest_command sometimes sends JSON as text
                    # the same limit for the text inside: "\u002c" and "\u007b" only become commas and braces here
                    if json_items(data.encode()) > JSON_ITEMS:
                        raise ValueError("too many JSON values")
                    data = json.loads(data or "{}")
            except (ValueError, RecursionError):    # nested too deep, as above
                return self._json({"error": _('Not valid JSON.')}, 400)
            if not isinstance(data, dict):     # every POST sends an object: anything else is refused before the key counts
                return self._json({"error": _('Not valid JSON.')}, 400)
            data = migrate.legacy_fields(data)
            # a card through rest_command – older cards still send a device key, nonce, login token or old key along:
            # its errors stay quiet, so Home Assistant does not write that payload into its log
            if ip == HA_CORE and any(x in data for x in ("key", "nonce", "ha_token", "old")):
                self._quiet = True
            if k:
                k = self._renewed(k, raw)
                if k is None:
                    return
        self._ingress_who = None
        self._ingress_id = None
        self._safe_who = None
        self._read = False
        self._api_key = k is not None and k["permission"] in ("full", "shopping")
        if ip == SUPERVISOR and self.headers.get("X-Remote-User-Display-Name"):
            self._ingress_who = self.headers.get("X-Remote-User-Display-Name")
            self._ingress_id = self.headers.get("X-Remote-User-Id")
            data["who"] = self._ingress_who          # in the sidebar only the real HA user counts
        if k:                          # renewed by _in_use
            data["who"] = k["who"] if k["permission"] in ("full", "person", "shopping") else ""
            self._read = k["permission"] == "read"
            q["who"] = data["who"]
            self._safe_who = data["who"] or None
        # device (card), also when reading: best in the header X-Fooodie-Key (rest_command), older cards in the query/body
        pk = header_key or q.pop("key", None) or data.get("key")
        q.pop("key", None)
        if pk and not self._safe_who and not self._ingress_who:
            try:
                d = _in_use(keys.lookup(pk, ip), pk, person_only=True)
            except keys.Throttled:
                return self._json({"error": _("Too many invalid keys – please wait a few minutes.")}, 429)
            except (OSError, sqlite3.Error):    # pepper not readable, database locked: tried again next time
                return self._json({"error": _("Keys cannot be checked right now (storage not readable) – please try again in a moment.")}, 503)
            self._key_gone = not d
            if d and d["permission"] == "person":
                data["who"] = q["who"] = self._safe_who = d["who"]
        data.pop("key", None)
        # other apps, HA Core's address and the home network without any key: only the page, pictures and texts –
        # no family data (F25, F14); dashboard cards read through Ingress or with an API key in the rest_command
        if ip != SUPERVISOR and not k and not self._safe_who and not local_test and method == "GET" \
                and not _PUBLIC_GET.match(migrate.legacy_path(u.path).rstrip("/")):
            return self._json({"error": _("Reading from the home network only with an API key or a confirmed device.")}, 401)
        self._safe_who = self._safe_who or self._ingress_who
        c = self._caller()
        code, res = api.handle(c, method, u.path, q, data, own=self._own)
        if isinstance(res, tuple) and res[0] == "file":
            return self._page(res[1], res[2])
        if isinstance(res, dict) and u.path.rstrip("/") in ("/status", "/api/status", "/device", "/api/device"):
            res = dict(res, key_header=bool(header_key and self._safe_who))      # the card may stop sending its key in the payload
        if isinstance(res, dict) and "voters" in res and u.path.rstrip("/") in ("", "/api", "/status", "/api/status") \
                and ip != SUPERVISOR and not k and not self._safe_who and not local_test:
            # the status without any key (other apps, HA Core's address, the home network): nothing of the family
            res = api.status_bare(res)
        if isinstance(res, tuple) and res[0] == "image":
            try:
                b = recipe_import.read_picture(res[1])      # no link swapped in after the check (F4)
            except OSError:
                return self._json({"error": "not found"}, 404)
            self._header(200, "image/jpeg", len(b))
            return self.wfile.write(b)
        return self._json(res, code)

    def _caller(self):
        return api.Caller(getattr(self, "_ingress_who", None), getattr(self, "_ingress_id", None), getattr(self, "_safe_who", None),
                          read=getattr(self, "_read", False), from_ha=self._ip() in (HA_CORE, "127.0.0.1"),
                          api_key=getattr(self, "_api_key", False))

    def _ip(self):
        return getattr(self, "client_address", ("",))[0]

    def _own(self, c, method, p, q, d):
        """Routes only the app has (the integration knows the HA user of every request): the retired device confirmation
        and API keys. -> answer, or None for everything else."""
        if p == "/device" and method == "POST":
            # device keys are retired (cards use Ingress): no key is issued and nothing is stored – an older card
            # simply keeps none
            return {"key": None, "who": c.sidebar_who or None}
        if p.startswith("/key"):
            return self._keys(c, method, p, d)
        return None

    def _api(self, method, p, q, d):
        """Route one request (path without /api) for the person of this request."""
        return api.route(self._caller(), method, p, q, d, own=self._own)

    def _keys(self, c, method, p, d):
        """Managing API keys: admins only, and only from the sidebar (the HA user is known for sure there)."""
        if not c.sidebar_who:
            raise plan.Error(_('API keys can only be managed in the Fooodie sidebar.'))
        api.configure_check(c)          # API keys: HA administrators only (F18)
        if p == "/key" and method == "POST":
            name = str(d.get("name") or "").strip()[:60]
            permission = d.get("permission") if d.get("permission") in ("full", "shopping") else "read"
            as_person = c.sidebar_who          # a key only acts as the person who creates it
            if not name:
                raise plan.Error(_('Please give the key a name (what is it for?).'))
            if permission == "full":
                plan.check_who(as_person)
            keep = as_person if permission in ("full", "shopping") else ""
            raw = "fe_" + secrets.token_urlsafe(32)
            try:
                hashed, fast = keys.key_hash(raw), keys.fast_hash(raw)
                db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES (?,?,?,?,?,?)",
                       name, hashed, keep, permission, time.time(), fast)
            except (OSError, sqlite3.Error) as e:      # pepper not safely stored or database not writable: no key handed out
                raise plan.Unavailable(_("Keys cannot be checked right now (storage not readable) – please try again in a moment.")) from e
            return {"key": raw, "name": name, "permission": permission, "as_person": keep or None}
        if p == "/key/away" and method == "POST":
            db.run("DELETE FROM api_keys WHERE id=?", int(d.get("id") or 0))
            keys.forget()
            return {"ok": True}
        return {"key": db.rows("SELECT id, name, who, permission, created, last_used FROM api_keys ORDER BY created DESC")}


STOP_TIME = 8               # seconds a change may still take when the app is stopped


class Server(ThreadingHTTPServer):
    def __init__(self, *a, **kw):
        self._slots = threading.BoundedSemaphore(MAX_CONNECTIONS)
        self._per_address: dict[str, int] = {}
        # HA Core's connections waiting for their client, oldest first, with what cuts each
        self._waiting: dict[socket.socket, Callable[[], None]] = {}
        self._closed_early: set[socket.socket] = set()          # … closed for a new one: their slot is free already
        self._count = threading.Lock()
        self._writes = 0                    # requests that change something, being answered now
        self._stopping = False
        super().__init__(*a, **kw)

    @contextlib.contextmanager
    def writing(self):
        """Around a request that changes something -> whether it is refused, because the app is stopping."""
        with self._count:
            self._writes += 1
        try:
            yield self._stopping
        finally:
            with self._count:
                self._writes -= 1

    def stop(self, *_signal):
        """Home Assistant stops the app (SIGTERM; killed about 10 s later): no new changes; serve() then ends."""
        self._stopping = True
        announce.ending()              # the speakers get their volume back while the rest of the work ends
        threading.Thread(target=self.shutdown, daemon=True).start()        # (not from the thread that serves)

    def serve(self):
        """Serve until stop(). A change under way, e.g. of the shopping list, may finish – as long as there is time. The
        jobs in the background that write the list are waited for, too, and begin no other one (its lock is kept). So is
        a recipe import; one that takes longer is marked as interrupted at the next start."""
        self.serve_forever()
        api.imports_stop()
        end = time.monotonic() + STOP_TIME
        while self._writes and time.monotonic() < end:
            time.sleep(0.1)
        shopping.FILL_LOCK.acquire(timeout=max(0, end - time.monotonic()))
        api.imports_wait(max(0, end - time.monotonic()))

    def _take(self, address):
        """A connection slot. The sidebar (Supervisor) has its own reserve; any other address at most PER_ADDRESS
        connections and never the reserve – one caller cannot lock the sidebar and the cards out. Home Assistant Core
        (voice assistant, automations) has PER_ADDRESS slots nobody else gets, not even the sidebar."""
        with self._count:
            here, core = self._per_address.get(address, 0), self._per_address.get(HA_CORE, 0)
            others = sum(self._per_address.values()) - core - self._per_address.get(SUPERVISOR, 0)
            if address == HA_CORE:
                if here >= PER_ADDRESS and not self._make_room():
                    return False
            elif sum(self._per_address.values()) - core >= MAX_CONNECTIONS - PER_ADDRESS:
                return False
            elif address != SUPERVISOR and (here >= PER_ADDRESS
                                            or others >= MAX_CONNECTIONS - SUPERVISOR_RESERVE - PER_ADDRESS):
                return False
            if not self._slots.acquire(blocking=False):
                return False
            self._per_address[address] = self._per_address.get(address, 0) + 1
            return True

    def _make_room(self):
        """Other apps in the host network share Home Assistant Core's address: when it has no slot left, its connection that
        waits longest for its client is closed, so idle ones never shut the voice assistant out. Under _count."""
        old = next(iter(self._waiting), None)
        if old is None:
            return False
        cut = self._waiting.pop(old)
        self._closed_early.add(old)
        self._free(HA_CORE)
        cut()                            # (marks it late: half a request is not run, see parse_request)
        return True

    def waits(self, connection, cut):
        """A connection of Home Assistant Core's address waits for its client (cut: closes it), or not any more (None)."""
        with self._count:
            self._waiting.pop(connection, None)
            if cut and connection not in self._closed_early:
                self._waiting[connection] = cut

    def _free(self, address):
        self._per_address[address] -= 1
        if not self._per_address[address]:
            del self._per_address[address]
        self._slots.release()

    def _give(self, address, connection=None):
        with self._count:
            self._waiting.pop(connection, None)
            if connection in self._closed_early:        # its slot went to the one it was closed for
                self._closed_early.discard(connection)
                return
            self._free(address)

    def process_request(self, request, client_address):
        """One thread per connection, but not without limit: beyond the limits a connection is closed at once."""
        address = str(client_address[0]) if client_address else ""
        if not self._take(address):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._give(address)         # no thread started: its slot is free again
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._give(str(client_address[0]) if client_address else "", request)

    def handle_error(self, request, client_address):
        """A client that hung up (closed page, rest_command timeout) is no error worth a traceback in the log."""
        import sys
        if isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, TimeoutError)):
            return
        super().handle_error(request, client_address)


def _assist_refresh():
    """Write the voice assistant automation again on every start (the one of 0.7.0 still used German field names)."""
    with runtime.keep_going():            # HA not ready yet: stays as it is until the next start or switch
        assist.setup(True, ai=False)
        print("Voice assistant automation updated", flush=True)


def main():
    # The import browser runs as pwuser: it must not be able to read the database, settings and keys under /data
    if os.name == "posix" and os.geteuid() == 0 and os.path.isdir("/data"):
        try:
            os.chmod("/data", 0o700)
        except OSError:
            pass
    db.con()
    pantry.setup()
    # interrupted in the middle of an import (e.g. crash on a huge picture): do not try again
    db.run("UPDATE imports SET status='error', error='Interrupted (app restarted)' WHERE status='running'")
    for j in db.rows("SELECT id FROM imports WHERE status='waiting' ORDER BY id"):
        api.import_queue.put(j["id"])            # continue after a restart
    ai.own_lock_cleanup()
    retire_device_keys()
    recipe_import.trust_nas()                    # the NAS folder's real path, taken in at start (F18)
    threading.Thread(target=pdf_images_catch_up, daemon=True).start()
    threading.Thread(target=api.step_images_catch_up, daemon=True).start()
    threading.Thread(target=api.groups_catch_up, daemon=True).start()
    threading.Thread(target=nas_care, daemon=True).start()
    if ha.available():
        threading.Thread(target=reminders.run, args=(lambda n, t, x, z: api.message(n, t, x, z), api.open_shopping_list,
                                                    api.ticked_shopping_list), daemon=True).start()
    threading.Thread(target=api.import_worker, daemon=True).start()
    # kitchen timers ring even with no card open
    threading.Thread(target=timers.loop, args=(announce.rung,), kwargs={"ended": announce.is_ending},
                     daemon=True).start()
    if ha.available() and settings.value("voice_assistant") == "on":
        threading.Thread(target=_assist_refresh, daemon=True).start()
    classify.rules_catch_up()
    classify.recheck()
    threading.Thread(target=classify.background, daemon=True).start()
    threading.Thread(target=filters.background, daemon=True).start()
    recipe_search.import_recipe = lambda url, who: api.import_trigger(url, who, auto=True)
    recipe_search.report = api.search_report
    plan.SEARCH = recipe_search.launch
    print(_('fooodie running on port %d') % PORT, flush=True)
    srv = Server(("0.0.0.0", PORT), Handler)
    signal.signal(signal.SIGTERM, srv.stop)
    srv.serve()  # inside the app container: Supervisor/HA reach it on the internal network


def run():
    """The app until it is stopped – then it ends at once, not held up by announcements still being spoken (Python would
    wait for their threads): the speakers get their volume back at once, also in the middle of a sentence."""
    main()
    announce.stop(5)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    run()
