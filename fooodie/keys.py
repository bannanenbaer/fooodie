# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Hashes of API keys and device keys.

Keys are stored only as a hash: PBKDF2-HMAC-SHA256 with 200 000 iterations and an app-wide random “pepper” as salt.
The pepper is created once, stored in /data with rights 600 and never logged or sent anywhere. Because the salt is the
same for all keys, the hash stays deterministic and a key is found with `WHERE hash=?`.
Every card request checks its key, so computed hashes are kept in a small in-memory cache (bounded, with expiry).
"""
import collections
import hashlib
import os
import secrets
import threading
import time
import runtime

PEPPER_PATH = runtime.get("FOOODIE_KEY_PEPPER", "/data/key_pepper")
ITERATIONS = 200_000
LENGTH = 48                    # 96 hex characters – old SHA-256 hashes (0.7.0) have 64, so they can never match
CACHE_SIZE = 256
CACHE_SECONDS = 600

_lock = threading.Lock()
_pepper = None
_cache: collections.OrderedDict[str, tuple[str, float]] = collections.OrderedDict()        # key -> (hash, time)


def _load_pepper():
    """The app-wide pepper: read it, or create it once. Without a writable /data (tests) it lives in memory only."""
    global _pepper
    if _pepper is not None:
        return _pepper
    try:
        with open(PEPPER_PATH, "rb") as f:
            p = f.read()
        if len(p) >= 32:
            _pepper = p
            return _pepper
    except OSError:
        pass
    p = secrets.token_bytes(32)
    if not (runtime.get("SUPERVISOR_TOKEN") or runtime.get("FOOODIE_KEY_PEPPER")):
        _pepper = p                    # tests/development on a PC: never write into a local /data
        return _pepper
    try:
        os.makedirs(os.path.dirname(PEPPER_PATH) or ".", exist_ok=True)
        fd = os.open(PEPPER_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(p)
    except FileExistsError:            # another thread was faster: use its pepper
        with open(PEPPER_PATH, "rb") as f:
            p = f.read()
    except OSError:
        print("Key pepper could not be stored – API and device keys are only valid until the app restarts", flush=True)
    _pepper = p
    return _pepper


def key_hash(key):
    """Hash of an API or device key as stored in api_keys.hash."""
    key = str(key or "").strip()
    now = time.time()
    with _lock:
        hit = _cache.get(key)
        if hit and now - hit[1] < CACHE_SECONDS:
            _cache.move_to_end(key)
            return hit[0]
        pepper = _load_pepper()
    h = hashlib.pbkdf2_hmac("sha256", key.encode(), pepper, ITERATIONS, LENGTH).hex()
    with _lock:
        _cache[key] = (h, now)
        _cache.move_to_end(key)
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)
    return h


def fast_hash(key):
    """Cheap lookup hash (HMAC-SHA256 with the pepper) – stored next to the slow hash, so a known key needs no PBKDF2
    and an unknown key costs nothing once every stored key has its fast hash (F6/F15/F16)."""
    import hmac
    with _lock:                        # the first pepper is created once, not by two threads at the same time
        pepper = _load_pepper()
    return hmac.new(pepper, b"fooodie-key:" + str(key or "").strip().encode(), hashlib.sha256).hexdigest()


class Throttled(Exception):
    """Too many unknown keys from this address – answer 429 without computing anything."""


MAX_FAILS = 20                 # unknown keys per address within FAIL_WINDOW
FAIL_WINDOW = 600
_fails: dict[str, list[float]] = {}                    # address -> times of unknown keys
_slow = threading.BoundedSemaphore(2)          # at most two PBKDF2 computations for unknown keys at the same time
_PLAUSIBLE = __import__("re").compile(r"[A-Za-z0-9_\-.~+/=]{8,200}")


def _failed(address):
    now = time.time()
    with _lock:
        t = [x for x in _fails.get(address, ()) if now - x < FAIL_WINDOW] + [now]
        _fails[address] = t[-MAX_FAILS:]
        if len(_fails) > 4096:                 # many addresses: forget the oldest
            for a in list(_fails)[:1024]:
                _fails.pop(a, None)


def _throttled(address):
    now = time.time()
    with _lock:
        return len([x for x in _fails.get(address, ()) if now - x < FAIL_WINDOW]) >= MAX_FAILS


def lookup(key, address=""):
    """The api_keys row of an API or device key, or None. Known keys: one cheap HMAC and an index lookup.
    Unknown keys: PBKDF2 only while some stored key has no fast hash yet (keys from before 0.9.2), at most two at a
    time and at most MAX_FAILS per address and 10 minutes -> Throttled."""
    import db
    key = str(key or "").strip()
    if not _PLAUSIBLE.fullmatch(key):
        _failed(address)
        return None
    f = fast_hash(key)
    row = db.one("SELECT * FROM api_keys WHERE fast=?", f)
    if row:
        return row
    if _throttled(address):
        raise Throttled()
    if not db.one("SELECT 1 FROM api_keys WHERE fast IS NULL AND length(hash) = ?", LENGTH * 2):
        _failed(address)
        return None
    if not _slow.acquire(timeout=10):
        raise Throttled()
    try:
        h = key_hash(key)
    finally:
        _slow.release()
    row = db.one("SELECT * FROM api_keys WHERE hash=?", h)
    if not row:
        _failed(address)
        return None
    db.run("UPDATE api_keys SET fast=? WHERE id=?", f, row["id"])       # from now on the cheap way
    row = dict(row)
    row["fast"] = f
    return row


def forget():
    """Empty the cache (after a key was deleted or replaced)."""
    with _lock:
        _cache.clear()


def is_current(stored_hash):
    """True for hashes made by key_hash (False for the SHA-256 hashes of 0.7.0)."""
    return len(str(stored_hash or "")) == LENGTH * 2
