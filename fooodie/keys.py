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
_cache = collections.OrderedDict()        # key -> (hash, time)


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


def forget():
    """Empty the cache (after a key was deleted or replaced)."""
    with _lock:
        _cache.clear()


def is_current(stored_hash):
    """True for hashes made by key_hash (False for the SHA-256 hashes of 0.7.0)."""
    return len(str(stored_hash or "")) == LENGTH * 2
