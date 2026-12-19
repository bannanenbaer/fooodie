# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Hashes of API keys and device keys.

Keys are stored only as hashes:
- `fast`: HMAC-SHA256 with an app-wide random 256-bit “pepper”. A request is checked with it: one HMAC and one index
  lookup. Nobody can make a matching value without the pepper, and the keys themselves are 256-bit random values.
- `hash`: Argon2id (RFC 9106, 64 MiB, 3 passes, 4 lanes) with a random salt per key and the pepper as secret; where the
  library offers no Argon2id, PBKDF2-HMAC-SHA256 with 600 000 iterations. It is computed when a key is made, stores its
  parameters and is computed again only to replace an older form. Hashes of 0.8.0 to 0.9.2.8 (PBKDF2, 200 000
  iterations, the pepper as salt) are still accepted and replaced as soon as a use can upgrade them.
The pepper is created once, stored with rights 600 (/data in the app; in the integration the fooodie folder of
the Home Assistant configuration directory, usually /config/fooodie) and never logged or sent anywhere.
"""
import base64
import contextlib
import errno
import functools
import hashlib
import hmac
import os
import secrets
import threading
import time
import runtime

try:
    import fcntl                       # Linux: file locks between processes
except ImportError:                    # Windows (development)
    fcntl = None  # type: ignore[assignment]

PEPPER_PATH = runtime.get("FOOODIE_KEY_PEPPER", "/data/key_pepper")
OLD_ITERATIONS = 200_000         # hashes of 0.8.0 to 0.9.2.8
LENGTH = 48                      # their 96 hex characters – SHA-256 hashes of 0.7.0 have 64, so they can never match
ARGON2 = {"memory_cost": 64 * 1024, "iterations": 3, "lanes": 4}      # RFC 9106, second recommended option
PBKDF2_ITERATIONS = 600_000
PEPPER_LOCK_WAIT = 10           # seconds at most for the pepper lock (another process making the pepper)

_lock = threading.Lock()
_BINARY = getattr(os, "O_BINARY", 0)    # Windows (development): no newline translation in key files
_pepper = None
_pepper_synced = None             # its folder: None not tried yet, False failed (tried again), True synced
_made: list[str] = []             # folders this process made for the pepper (their parents decide as well)


def _load_pepper():
    """The app-wide pepper: read it, or create it once. Without a writable /data (tests) it lives in memory only."""
    global _pepper
    if _pepper is not None:
        if _pepper_synced is False:    # tried again until its name is surely on disk
            _sync_pepper_dir()
        return _pepper
    stored = bool(runtime.get("SUPERVISOR_TOKEN") or runtime.get("FOOODIE_KEY_PEPPER"))
    try:
        p = _read_pepper()
    except OSError:
        if stored:                     # there, but not readable right now: never replaced – tried again next time
            print("Key pepper cannot be read right now – tried again on the next request", flush=True)
            raise
        p = None
    if p is not None and len(p) >= 32:             # only ever published complete
        _sync_pepper_dir()             # its name may not be on disk yet (another process stopped right after it)
        _pepper = p
        return _pepper
    if not stored:
        if p is not None:
            print("Key pepper too short – a new one is made; API and device keys have to be created again", flush=True)
        _pepper = secrets.token_bytes(32)          # tests/development on a PC: never write into a local /data
        return _pepper
    try:
        _make_folders(os.path.dirname(PEPPER_PATH) or ".", _made)
        p = _create_pepper()
        _sync_pepper_dir()             # its name survives a power loss before any key depends on it
        _pepper = p
    except OSError:
        try:
            now = _read_pepper()
        except OSError:                # there, but not readable right now: never replaced – tried again next time
            print("Key pepper cannot be read right now – tried again on the next request", flush=True)
            raise
        if now is not None and len(now) >= 32:     # made by another process meanwhile
            _sync_pepper_dir()
            _pepper = now
            return _pepper
        print("Key pepper could not be stored – API and device keys work again once its storage is fixed (tried again "
              "on the next request)", flush=True)
        raise                          # never a substitute in memory: keys made with it would fail after a restart
    return _pepper


def _read_pepper():
    """The stored pepper, or None if there is none (other read errors: OSError)."""
    try:
        with open(PEPPER_PATH, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return None


@contextlib.contextmanager
def _pepper_lock():
    """All processes on Linux: one at a time. Yields False without a working lock (lock file not writable, NFS without a
    lock manager); Windows needs none (neither link nor rename ever replaces a file there)."""
    if fcntl is None:
        yield True
        return
    try:
        fd = os.open(PEPPER_PATH + ".lock", os.O_RDWR | os.O_CREAT, 0o600)
    except OSError:
        yield False
        return
    try:
        yield _flock_within(fd, PEPPER_LOCK_WAIT)
    finally:
        os.close(fd)                   # closing releases the lock


def _flock_within(fd, seconds):
    """flock, but waiting at most seconds: a process that stalls holding it never blocks the key checks for good (it
    is held only while a pepper is made). False without a lock: no working flock, or not free in time."""
    end = time.monotonic() + seconds
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            if time.monotonic() >= end:
                print("Key pepper lock not free in time – tried again on the next request", flush=True)
                return False
            time.sleep(0.05)
        except OSError:                # ENOLCK and the like
            return False


def _create_pepper():
    """A new pepper, made the way the preferences key is: written and synced to a temporary file, then – under the file
    lock, after reading again (another process may have made it meanwhile) – given its name without ever replacing one:
    by hard link, or without hard links by rename under the lock. A short (damaged) pepper is kept as key_pepper.short.
    Without hard links and without a lock nothing is stored (OSError). Returns the pepper that has the name."""
    p = secrets.token_bytes(32)
    tmp = "%s.%d.%d.tmp" % (PEPPER_PATH, os.getpid(), threading.get_ident())
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _BINARY, 0o600)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(p)
            f.flush()
            os.fsync(f.fileno())
        with _pepper_lock() as locked:
            if not locked:             # without a lock no process may publish: none could replace another's pepper
                raise OSError("key pepper cannot be stored safely here (no file locks)")
            now = _read_pepper()
            if now is not None and len(now) >= 32:
                return now             # another process was faster
            if now is not None:        # too short (damaged): never used, kept, not deleted
                print("Key pepper too short – a new one is made; API and device keys have to be created again",
                      flush=True)
                if fcntl is None:      # Windows: no lock between processes – a damaged pepper is not replaced
                    raise OSError("damaged pepper cannot be replaced safely without a lock")
                os.replace(PEPPER_PATH, PEPPER_PATH + ".short")
            try:
                _publish_pepper(tmp, locked)
            except FileExistsError:    # another process was faster after all (no lock there, or Windows)
                theirs = _read_pepper()
                if theirs is None or len(theirs) < 32:
                    raise OSError("pepper of another process is damaged") from None
                return theirs
            return p
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        except OSError:                # never hides which pepper has the name
            print("Temporary key pepper file could not be removed", flush=True)


def _publish_pepper(tmp, locked):
    """The complete temporary pepper gets its name, never replacing one (FileExistsError if there is one): by hard link,
    or on storage without hard links by rename under the lock – on Windows rename never replaces."""
    try:
        os.link(tmp, PEPPER_PATH)
    except FileExistsError:
        raise
    except OSError as e:
        if not (locked and _no_hard_links(e)):
            raise
        os.rename(tmp, PEPPER_PATH)


def _no_hard_links(e):
    """Does this storage refuse hard links for good (FAT, some network shares, AppArmor without link permission)? Then no
    process can publish by hard link there, so a rename under the lock replaces nothing. Anything else (e.g. EIO) is
    not a reason to rename: another process may be linking right now."""
    return isinstance(e, PermissionError) or e.errno in (errno.ENOTSUP, errno.EOPNOTSUPP, errno.ENOSYS)


def _sync_pepper_dir():
    """The pepper's name survives a power loss (Linux; Windows has no folder fsync). Its own folder decides, the folder
    that holds it (another process may have made it and stopped before syncing) and the folder of each folder this
    process made for it: a failure there is reported once and tried again on every later
    use (no new keys meanwhile – refusing to check keys would lock everybody out). The other folders above it are
    synced as far as possible too; a failure there is reported, but blocks nothing: they existed before, and a lasting
    error there would block for good.

    Known limit, accepted on purpose: a folder chain several levels deep that another process made, or that this
    process made before a restart (the list of made folders lives in memory only), is not decisive beyond the folder
    holding the pepper's folder. A power loss in that moment could lose the chain. In the app the pepper lives directly
    in /data, which the Supervisor makes before the start, so this needs FOOODIE_KEY_PEPPER pointing at a new nested
    folder. Making every folder up to the root decisive would let a lasting error there block new keys for good."""
    global _pepper_synced
    if fcntl is None:
        _pepper_synced = True
        return
    own, *above = _folders_up(os.path.dirname(PEPPER_PATH) or ".")
    decisive = [own] + above[:1] + [f for f in above[1:] if any(os.path.dirname(m) == f for m in _made)]
    try:
        for folder in decisive:
            _fsync_folder(folder)
    except OSError:
        if _pepper_synced is None:
            print("Folder of the key pepper could not be synced – tried again on the next use", flush=True)
        _pepper_synced = False
        return
    _pepper_synced = True
    _made.clear()
    failed = False
    for folder in (f for f in above if f not in decisive):     # all the others, as far as possible
        try:
            _fsync_folder(folder)
        except PermissionError:        # not readable (e.g. / for a non-root user): cannot be done there, nothing new
            pass
        except OSError:
            failed = True
    if failed:
        print("A folder above the key pepper could not be synced", flush=True)


def _make_folders(folder, made):
    """os.makedirs – and the folders it really made go to made: the folder each one is in has to be synced too."""
    path = os.path.realpath(folder)
    missing = []
    while not os.path.isdir(path):
        missing.append(path)
        parent = os.path.dirname(path)
        if parent == path:
            break
        path = parent
    made.extend(m for m in missing if m not in made)      # before: makedirs may make some and then fail
    os.makedirs(folder, exist_ok=True)


def _fsync_folder(path):
    """fsync of a folder; OSError if it cannot be done – also a folder that cannot be opened for reading (e.g. mode
    0300): its new name is then not known to be on disk."""
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _folders_up(path):
    """The folder and every folder above it, up to the root – of its real path (links resolved first)."""
    path = os.path.realpath(path)
    while True:
        yield path
        parent = os.path.dirname(path)
        if parent == path:
            return
        path = parent


def _b64(b):
    return base64.b64encode(b).decode().rstrip("=")


def _unb64(t):
    return base64.b64decode(t + "=" * (-len(t) % 4))


_kdf = threading.BoundedSemaphore(2)   # at most two slow hashes at once, wherever they come from (64 MiB each)


class Busy(Exception):
    """Both slots for slow hashes are taken and the caller does not wait (an upgrade that can be done next time)."""


@contextlib.contextmanager
def _slot(wait, deadline=None):
    """wait=True: wait for one of the two slots; False: Busy if none is free; seconds: Busy after that long;
    None: no slot (tiny computations). deadline (a time.monotonic() value) instead of seconds: the same end however
    long the caller took to get here."""
    if deadline is not None:
        wait = deadline - time.monotonic()
    if wait is None:
        yield
        return
    if wait is True:
        got = _kdf.acquire()
    elif wait is False:
        got = _kdf.acquire(blocking=False)
    elif wait <= 0:                    # no time left: do not start
        got = False
    else:
        deadline = deadline if deadline is not None else time.monotonic() + wait
        got = _kdf.acquire(timeout=wait)
        if got and time.monotonic() > deadline:    # a slot that came too late: not started after its time
            _kdf.release()
            got = False
    if not got:
        raise Busy()
    try:
        yield
    finally:
        _kdf.release()


def _argon2(key, salt, pepper, m, t, p, length=32, wait=True):
    from cryptography.exceptions import UnsupportedAlgorithm
    try:
        from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
    except ImportError:                # cryptography before 44 (e.g. an older Home Assistant): no Argon2id at all
        raise UnsupportedAlgorithm("Argon2id needs cryptography 44 or later") from None
    with _slot(wait):
        return Argon2id(salt=salt, length=length, iterations=t, lanes=p, memory_cost=m, secret=pepper).derive(key)


def _pbkdf2(key, salt, iterations, length, wait=True, deadline=None):
    with _slot(wait, deadline):
        return hashlib.pbkdf2_hmac("sha256", key, salt, iterations, length)


def key_hash(key, wait=True, new=True):
    """The stored hash of a new API or device key (api_keys.hash), with its parameters. wait=False: Busy instead of
    waiting for a slot. new: a key about to be handed out – not while the pepper's name may still be lost in a power
    loss (OSError; tried again on the next use). An upgrade of an existing key (new=False) may: it depends on the
    pepper already."""
    from cryptography.exceptions import UnsupportedAlgorithm
    key_b = str(key or "").strip().encode()
    with _lock:
        pepper = _load_pepper()
        if new and _pepper_synced is False:
            raise OSError("key pepper not safely on disk yet – please try again later")
    salt = secrets.token_bytes(16)
    m, t, p = ARGON2["memory_cost"], ARGON2["iterations"], ARGON2["lanes"]
    try:
        return "$argon2id$v=19$m=%d,t=%d,p=%d$%s$%s" % (m, t, p, _b64(salt), _b64(_argon2(key_b, salt, pepper, m, t, p, wait=wait)))
    except UnsupportedAlgorithm:          # Argon2id needs OpenSSL 3.2
        h = _pbkdf2(pepper + key_b, salt, PBKDF2_ITERATIONS, 32, wait=wait)
        return "$pbkdf2-sha256$i=%d$%s$%s" % (PBKDF2_ITERATIONS, _b64(salt), _b64(h))


def _old_hash(key, wait=True, deadline=None, pepper=None):
    """PBKDF2 with the pepper as salt, as stored up to 0.9.2.8 (deterministic: found with WHERE hash=?). deadline (a
    time.monotonic() value): the same end through the slot – never a fresh window. pepper: the one the caller already
    has (lookup), so it never waits for the pepper lock again."""
    if pepper is None:
        with _lock:
            pepper = _load_pepper()
    return _pbkdf2(str(key or "").strip().encode(), pepper, OLD_ITERATIONS, LENGTH, wait=wait, deadline=deadline).hex()


@functools.cache
def argon2_available():
    """Can this system compute Argon2id (OpenSSL 3.2 or later)? Asked once; 8 KiB, so it never waits for a slot."""
    from cryptography.exceptions import UnsupportedAlgorithm
    try:
        _argon2(b"probe", bytes(16), b"", 8, 1, 1, wait=None)
        return True
    except UnsupportedAlgorithm:
        return False


def is_current(stored_hash):
    """True for hashes in the form key_hash() makes on this system now (with the parameters as they are now)."""
    m, t, p = ARGON2["memory_cost"], ARGON2["iterations"], ARGON2["lanes"]
    if argon2_available():
        return str(stored_hash or "").startswith("$argon2id$v=19$m=%d,t=%d,p=%d$" % (m, t, p))
    return str(stored_hash or "").startswith("$pbkdf2-sha256$i=%d$" % PBKDF2_ITERATIONS)


def verify(key, stored_hash):
    """Does the key belong to this stored hash? Every form since 0.8.0 – for checks and tests; requests use the fast hash."""
    key = str(key or "").strip()
    stored = str(stored_hash or "")
    with _lock:
        pepper = _load_pepper()
    from cryptography.exceptions import UnsupportedAlgorithm
    parts = stored.split("$")
    try:
        if stored.startswith("$argon2id$v=19$"):
            if len(parts) != 6:        # $argon2id$v=19$m=…,t=…,p=…$salt$hash – nothing more, nothing less
                return False
            params = dict(x.split("=") for x in parts[3].split(","))
            want = _unb64(parts[5])
            got = _argon2(key.encode(), _unb64(parts[4]), pepper, int(params["m"]), int(params["t"]), int(params["p"]),
                          len(want))
        elif stored.startswith("$pbkdf2-sha256$i="):
            if len(parts) != 5:        # $pbkdf2-sha256$i=…$salt$hash
                return False
            want = _unb64(parts[4])
            got = _pbkdf2(pepper + key.encode(), _unb64(parts[3]), int(parts[2][2:]), len(want))
        elif len(stored) == LENGTH * 2:
            want, got = bytes.fromhex(stored), bytes.fromhex(_old_hash(key))
        else:
            return False
    except (ValueError, KeyError, IndexError, OverflowError):    # broken, or a parameter too large to compute:
        return False                                              # matches nothing
    except UnsupportedAlgorithm:       # an Argon2id hash on a system without Argon2id: cannot be computed here
        return False
    return hmac.compare_digest(want, got)


def fast_hash(key):
    """Cheap hash (HMAC-SHA256 with the pepper) that finds and checks a key – stored next to the slow hash, so a request
    needs no slow hash and an unknown key costs nothing once every stored key has its fast hash (F6/F15/F16)."""
    with _lock:                        # the first pepper is created once, not by two threads at the same time
        pepper = _load_pepper()
    return hmac.new(pepper, b"fooodie-key:" + str(key or "").strip().encode(), hashlib.sha256).hexdigest()


class Throttled(Exception):
    """Too many unknown keys from this address – answer 429 without computing anything."""


MAX_FAILS = 20                 # unknown keys per address within FAIL_WINDOW
FAIL_WINDOW = 600
_fails: dict[str, list[float]] = {}                    # address -> times of unknown keys
_slow = threading.BoundedSemaphore(2)          # requests that wait for a slow hash – at most two, never longer than 10 s
_PLAUSIBLE = __import__("re").compile(r"[A-Za-z0-9_\-.~+/=]{8,200}")


def _failed(address, slow=False):
    """slow: the key was looked for with the slow old hash. HA's shared address counts only those: junk keys and
    fast misses cost nothing there, and must not lock every card's old key out (scan review)."""
    if address in SHARED and not slow:
        return
    now = time.time()
    with _lock:
        t = [x for x in _fails.get(address, ()) if now - x < FAIL_WINDOW] + [now]
        _fails[address] = t[-_limit(address):]
        if len(_fails) > 4096:                 # many addresses: forget the oldest
            for a in list(_fails)[:1024]:
                _fails.pop(a, None)


SHARED = {"172.30.32.1"}           # Home Assistant itself: every card through rest_command comes from this one address
SHARED_MAX_FAILS = 200             # its own, larger budget: shared by every card and by host-network apps


def _limit(address):
    return SHARED_MAX_FAILS if address in SHARED else MAX_FAILS


def _throttled(address):
    """Too many unknown keys from this address? HA's shared address gets a larger budget: a few wrong keys there must
    not lock every card's old key out, but endless ones (any host-network app) must not keep both slow-hash slots
    busy forever either (F17, scan 2026-12-19 F17). Known keys are found by their fast hash and never asked here."""
    now = time.time()
    with _lock:
        return len([x for x in _fails.get(address, ()) if now - x < FAIL_WINDOW]) >= _limit(address)


def lookup(key, address=""):
    """The api_keys row of an API or device key, or None. Known keys: one HMAC and one index lookup. Keys from before
    0.9.2 without a fast hash: found by the old PBKDF2 (at most two at a time, at most MAX_FAILS unknown keys per address
    and 10 minutes -> Throttled). Older forms are replaced when a slot is free; otherwise next time."""
    import db
    key = str(key or "").strip()
    if not _PLAUSIBLE.fullmatch(key):
        _failed(address)
        return None
    f = fast_hash(key)
    row = db.one("SELECT * FROM api_keys WHERE fast=?", f)
    if row is None:
        # the limit only guards the slow old hash: without keys from before 0.9.2 an unknown key costs one lookup and
        # gets "key gone" – a limit there would let anyone at HA's shared address lock every card out of
        # re-confirming (F18)
        legacy = db.one("SELECT 1 FROM api_keys WHERE fast IS NULL AND length(hash) = ?", LENGTH * 2)
        if legacy and _throttled(address):
            return _upgraded_or_throttled(f)    # upgraded by another request meanwhile: no slow hash, no 429
        if legacy:
            deadline = time.monotonic() + 10    # waits at most 10 s in all for its slots, then 429 (the old hash
            #                                     itself takes a fraction of a second and is not started after that)
            if not _slow.acquire(timeout=10):
                return _upgraded_or_throttled(f)
            try:
                old = _old_hash(key, deadline=deadline, pepper=_pepper)    # loaded by fast_hash above
            except Busy:
                return _upgraded_or_throttled(f)
            finally:
                _slow.release()
            row = db.one("SELECT * FROM api_keys WHERE hash=? AND fast IS NULL", old)
        row = row or db.one("SELECT * FROM api_keys WHERE fast=?", f)    # upgraded by another request meanwhile
        if not row:
            _failed(address, slow=bool(legacy))     # with legacy keys every miss here ran the slow hash
            return None
    from cryptography.exceptions import InternalError
    try:
        current = is_current(row["hash"])
    except (MemoryError, InternalError):           # the Argon2id probe failed: the key is valid, upgraded another time
        return _as_now(row, f)
    if row.get("fast") == f and current:
        return row
    if not _slow.acquire(blocking=False):
        return _as_now(row, f)         # busy: the key is valid (if still there), its hash is replaced next time
    try:
        new_hash = key_hash(key, wait=False, new=False)     # a known key never waits for a slow hash
    except Busy:
        return _as_now(row, f)
    except (MemoryError, InternalError):           # e.g. not enough memory for 64 MiB: the key is valid, try next time
        print("Key hash could not be upgraded (not enough memory?) – tried again on the next use", flush=True)
        return _as_now(row, f)
    finally:
        _slow.release()
    import sqlite3
    try:
        with db.transaction():         # compare and set: only the row that was found – not a key that got its id meanwhile
            db.run("UPDATE api_keys SET fast=?, hash=? WHERE id=? AND hash=? AND fast IS ?",
                   f, new_hash, row["id"], row["hash"], row.get("fast"))
    except sqlite3.Error:              # e.g. disk full or locked: rolled back, the key is valid, upgraded next time
        print("Key hash could not be stored – tried again on the next use", flush=True)
    return _as_now(row, f)


def _upgraded_or_throttled(f):
    """No slot for the old hash in time: the row, if another request upgraded this key meanwhile; else 429."""
    import db
    row = db.one("SELECT * FROM api_keys WHERE fast=?", f)
    if row is None:
        raise Throttled()
    return row


def _as_now(row, f):
    """The row as it is now – None if it was deleted or replaced meanwhile (also when a second request upgraded it)."""
    import db
    now = db.one("SELECT * FROM api_keys WHERE id=?", row["id"])
    if now and (now["fast"] == f or now["hash"] == row["hash"]):
        return now
    return None


def forget():
    """Kept for the callers that drop a key: there is no cache of keys any more – every request looks the row up."""
