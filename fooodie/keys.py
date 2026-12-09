# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Hashes of API keys and device keys.

Keys are stored only as hashes:
- `fast`: HMAC-SHA256 with an app-wide random “pepper” – finds the row with one index lookup.
- `hash`: Argon2id (RFC 9106, 64 MiB, 3 passes, 4 lanes) with a random salt per key and the pepper as secret, checked
  after the lookup; where the library offers no Argon2id, PBKDF2-HMAC-SHA256 with 600 000 iterations.
  Both store their parameters, so they can be raised later. Hashes of 0.8.0 to 0.9.2.8 (PBKDF2, 200 000 iterations,
  the pepper as salt) are still accepted and replaced as soon as a use can upgrade them.
The pepper is created once, stored with rights 600 (/data in the app, /config/fooodie in the integration) and never logged or sent anywhere.
Every card request checks its key, so checked keys are kept in a small in-memory cache (bounded, with expiry).
"""
import base64
import collections
import hashlib
import hmac
import os
import secrets
import threading
import time
import runtime

PEPPER_PATH = runtime.get("FOOODIE_KEY_PEPPER", "/data/key_pepper")
OLD_ITERATIONS = 200_000         # hashes of 0.8.0 to 0.9.2.8
LENGTH = 48                      # their 96 hex characters – SHA-256 hashes of 0.7.0 have 64, so they can never match
ARGON2 = {"memory_cost": 64 * 1024, "iterations": 3, "lanes": 4}      # RFC 9106, second recommended option
PBKDF2_ITERATIONS = 600_000
CACHE_SIZE = 256
CACHE_SECONDS = 600

_lock = threading.Lock()
_pepper = None
_cache: collections.OrderedDict[tuple[str, str], float] = collections.OrderedDict()   # (key, stored hash) -> checked at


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
        p = None
    stored = bool(runtime.get("SUPERVISOR_TOKEN") or runtime.get("FOOODIE_KEY_PEPPER"))
    if p is not None:                  # too short (damaged): never used; kept as key_pepper.short, a new one is made
        print("Key pepper too short – a new one is made; API and device keys have to be created again", flush=True)
        if stored:
            try:
                os.replace(PEPPER_PATH, PEPPER_PATH + ".short")
            except OSError:
                print("Key pepper could not be stored – API and device keys are only valid until the app restarts",
                      flush=True)
    p = secrets.token_bytes(32)
    if not stored:
        _pepper = p                    # tests/development on a PC: never write into a local /data
        return _pepper
    try:
        os.makedirs(os.path.dirname(PEPPER_PATH) or ".", exist_ok=True)
        fd = os.open(PEPPER_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(p)
    except FileExistsError:            # another thread was faster: use its pepper
        with open(PEPPER_PATH, "rb") as f:
            theirs = f.read()
        if len(theirs) >= 32:
            p = theirs
    except OSError:
        print("Key pepper could not be stored – API and device keys are only valid until the app restarts", flush=True)
    _pepper = p
    return _pepper


def _b64(b):
    return base64.b64encode(b).decode().rstrip("=")


def _unb64(t):
    return base64.b64decode(t + "=" * (-len(t) % 4))


_kdf = threading.BoundedSemaphore(2)   # at most two slow hashes at once, wherever they come from (64 MiB each)


def _argon2(key, salt, pepper, m, t, p, length=32):
    from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
    with _kdf:
        return Argon2id(salt=salt, length=length, iterations=t, lanes=p, memory_cost=m, secret=pepper).derive(key)


def _pbkdf2(key, salt, iterations, length):
    with _kdf:
        return hashlib.pbkdf2_hmac("sha256", key, salt, iterations, length)


def key_hash(key):
    """The stored hash of a new API or device key (api_keys.hash), with its parameters."""
    from cryptography.exceptions import UnsupportedAlgorithm
    key_b = str(key or "").strip().encode()
    with _lock:
        pepper = _load_pepper()
    salt = secrets.token_bytes(16)
    m, t, p = ARGON2["memory_cost"], ARGON2["iterations"], ARGON2["lanes"]
    try:
        return "$argon2id$v=19$m=%d,t=%d,p=%d$%s$%s" % (m, t, p, _b64(salt), _b64(_argon2(key_b, salt, pepper, m, t, p)))
    except UnsupportedAlgorithm:          # Argon2id needs OpenSSL 3.2
        h = _pbkdf2(pepper + key_b, salt, PBKDF2_ITERATIONS, 32)
        return "$pbkdf2-sha256$i=%d$%s$%s" % (PBKDF2_ITERATIONS, _b64(salt), _b64(h))


def _old_hash(key):
    """PBKDF2 with the pepper as salt, as stored up to 0.9.2.8 (deterministic: found with WHERE hash=?)."""
    with _lock:
        pepper = _load_pepper()
    return _pbkdf2(str(key or "").strip().encode(), pepper, OLD_ITERATIONS, LENGTH).hex()


def is_current(stored_hash):
    """True for hashes in the form key_hash() makes now (with their parameters as they are now)."""
    m, t, p = ARGON2["memory_cost"], ARGON2["iterations"], ARGON2["lanes"]
    return str(stored_hash or "").startswith(("$argon2id$v=19$m=%d,t=%d,p=%d$" % (m, t, p),
                                                "$pbkdf2-sha256$i=%d$" % PBKDF2_ITERATIONS))


def verify(key, stored_hash):
    """Does the key belong to this stored hash? Every form since 0.8.0; checked keys are cached."""
    key = str(key or "").strip()
    stored = str(stored_hash or "")
    now = time.time()
    with _lock:
        hit = _cache.get((key, stored))
        if hit and now - hit < CACHE_SECONDS:
            _cache.move_to_end((key, stored))
            return True
        pepper = _load_pepper()
    from cryptography.exceptions import UnsupportedAlgorithm
    parts = stored.split("$")
    try:
        if stored.startswith("$argon2id$v=19$"):
            params = dict(x.split("=") for x in parts[3].split(","))
            want = _unb64(parts[5])
            got = _argon2(key.encode(), _unb64(parts[4]), pepper, int(params["m"]), int(params["t"]), int(params["p"]),
                          len(want))
        elif stored.startswith("$pbkdf2-sha256$i="):
            want = _unb64(parts[4])
            got = _pbkdf2(pepper + key.encode(), _unb64(parts[3]), int(parts[2][2:]), len(want))
        elif len(stored) == LENGTH * 2:
            want, got = bytes.fromhex(stored), bytes.fromhex(_old_hash(key))
        else:
            return False
    except (ValueError, KeyError, IndexError):    # a broken stored hash matches nothing
        return False
    except UnsupportedAlgorithm:       # an Argon2id hash on a system without Argon2id (backup moved): create the key again
        print("API or device key cannot be checked here (no Argon2id) – please create it again", flush=True)
        return False
    if not hmac.compare_digest(want, got):
        return False
    _remember(key, stored)
    return True


def fast_hash(key):
    """Cheap lookup hash (HMAC-SHA256 with the pepper) – stored next to the slow hash, so a known key needs no PBKDF2
    and an unknown key costs nothing once every stored key has its fast hash (F6/F15/F16)."""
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
    """The api_keys row of an API or device key, or None. Known keys: one cheap HMAC, an index lookup and the check of
    the stored hash (cached). Unknown keys: the old PBKDF2 only while some stored key has no fast hash yet (keys from
    before 0.9.2), at most two slow computations at a time and at most MAX_FAILS per address and 10 minutes -> Throttled."""
    import db
    key = str(key or "").strip()
    if not _PLAUSIBLE.fullmatch(key):
        _failed(address)
        return None
    f = fast_hash(key)
    row = db.one("SELECT * FROM api_keys WHERE fast=?", f)
    if row is None:
        if _throttled(address):
            raise Throttled()
        if not db.one("SELECT 1 FROM api_keys WHERE fast IS NULL AND length(hash) = ?", LENGTH * 2):
            _failed(address)
            return None
        if not _slow.acquire(timeout=10):
            raise Throttled()
        try:
            row = db.one("SELECT * FROM api_keys WHERE hash=?", _old_hash(key))
        finally:
            _slow.release()
        if not row:
            _failed(address)
            return None
    elif not _checked(key, row["hash"]):
        if not _slow.acquire(timeout=10):
            raise Throttled()
        try:
            ok = verify(key, row["hash"])
        finally:
            _slow.release()
        if not ok:
            _failed(address)
            return None
    row = dict(row)
    if row.get("fast") != f or not is_current(row["hash"]):        # from now on the cheap way, with the current hash
        if not _slow.acquire(timeout=10):
            return row                 # busy: the key is valid, it is upgraded next time
        old_fast, old_hash = row.get("fast"), row["hash"]
        try:
            new_hash = key_hash(key)
        finally:
            _slow.release()
        with db.transaction():         # only the row that was checked – not a new key that got its id meanwhile
            if not db.one("SELECT 1 FROM api_keys WHERE id=? AND hash=? AND fast IS ?", row["id"], old_hash, old_fast):
                return None            # deleted or replaced meanwhile: this key is no longer valid
            db.run("UPDATE api_keys SET fast=?, hash=? WHERE id=?", f, new_hash, row["id"])
        row["fast"], row["hash"] = f, new_hash
        _remember(key, new_hash)
    return row


def _checked(key, stored):
    with _lock:
        hit = _cache.get((key, str(stored or "")))
        return bool(hit and time.time() - hit < CACHE_SECONDS)


def _remember(key, stored):
    with _lock:
        _cache[(key, stored)] = time.time()
        _cache.move_to_end((key, stored))
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)


def forget():
    """Empty the cache (after a key was deleted or replaced)."""
    with _lock:
        _cache.clear()
