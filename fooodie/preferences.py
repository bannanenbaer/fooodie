# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ratings (⭐ after the meal) and preferences per person: allergies/intolerances and “I don't like”.

Health data (allergies) are stored encrypted with AES-256-GCM, which every system can read: a random nonce per entry,
and the person and the kind of entry as associated data, so an entry cannot be moved to another person unnoticed. The
key is only on the VM (preferences.key2 in /data; in the integration in the fooodie folder of the Home Assistant
configuration directory), not in the database – so the NAS backup only
contains unreadable data. Everyone sees only their own entries; the others notice the effect: the AI plan leaves out
matching dishes, and a recipe marks the ingredients and steps somebody must not eat (marks) – without names, and never
the list itself. The entries never go to an AI.
"""
import base64
import collections
import contextlib
import difflib
import errno
import hashlib
import os
import pathlib
import re
import sqlite3
import threading
import time
import unicodedata
from typing import Any

import allergens
import brands
import db as db
import ingredients
import kept
from i18n import _
import runtime

KEY_OLD = runtime.get("FOOODIE_PREFERENCES_KEY", "/data/preferences.key")    # Fernet key up to 0.9.2.8: read to convert
KEY = KEY_OLD + "2"                    # 32 random bytes
KINDS = ("allergy", "dislike")
_SIV, _GCM = "v2s:", "v2g:"            # stored form: prefix + base64(nonce + ciphertext with tag)
_LEGACY = "fernet"                     # the kept Fernet key, only while converting failed
_NOT_ON_DISK = "not on disk"           # marker, with the error to raise: the new key is not safely usable – no writing
_moved = threading.RLock()            # converting, and reading keys + rows together (_snapshot)
try:
    import fcntl
except ImportError:                    # Windows (development): os.rename never replaces a file there
    fcntl = None  # type: ignore[assignment]
_BINARY = getattr(os, "O_BINARY", 0)    # Windows (development): no newline translation in key files
_state = {"moved": False, "durable": None}
_made: list[str] = []                  # folders this process made for the key (their parents decide as well)


def _key():
    """The key; created once, complete or not at all: written and synced to a temporary file first, then given its name
    by _publish (never replacing a key another process uses). A half key is never under the key's name."""
    if not os.path.exists(KEY):
        need = db.one("SELECT COUNT(*) AS n FROM preferences WHERE value LIKE 'v2_:%'")["n"]
        if need:                       # a database without its key (e.g. restored alone): a new key would split them
            raise OSError("preferences.key2 is missing, but %d entries need it – put back the key that belongs to this "
                          "database, or remove those entries (shown as not readable in the sidebar); until then nothing "
                          "new is saved" % need)
        _state["durable"] = None       # a new key: its folder has to be synced (again) before anything depends on it
        _make_folders(os.path.dirname(KEY) or ".", _made)
        tmp = "%s.%d.%d.tmp" % (KEY, os.getpid(), threading.get_ident())
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _BINARY, 0o600)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(os.urandom(32))
                f.flush()
                os.fsync(f.fileno())
            _publish(tmp)
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(tmp)
    k = pathlib.Path(KEY).read_bytes()
    if len(k) != 32:
        raise ValueError("preferences key broken")
    return k


SYNCED, IMPOSSIBLE, FAILED = "synced", "impossible", "failed"


def _sync_dir(path):
    """fsync of the folder, so a new name in it is on disk. SYNCED (also on Windows, which needs none); IMPOSSIBLE where
    the storage cannot do it at all (unreadable folder, EINVAL/ENOTSUP); FAILED for a real error (e.g. EIO)."""
    if fcntl is None:
        return SYNCED
    try:
        fd = os.open(path, os.O_RDONLY)
    except PermissionError:            # folder not readable (e.g. mode 0300)
        return IMPOSSIBLE
    except OSError:
        return FAILED
    try:
        os.fsync(fd)
        return SYNCED
    except OSError as e:               # some network shares cannot sync folders at all
        return IMPOSSIBLE if e.errno in (errno.EINVAL, errno.ENOTSUP, errno.EOPNOTSUPP) else FAILED
    finally:
        os.close(fd)


@contextlib.contextmanager
def _file_lock():
    """All processes on Linux: one at a time. Yields False where the storage has no working flock (e.g. NFS without a
    lock manager); Windows needs none (neither link nor rename ever replaces a file there)."""
    if fcntl is None:
        yield True
        return
    try:
        fd = os.open(KEY + ".lock", os.O_RDWR | os.O_CREAT, 0o600)
    except OSError:                    # lock file not writable: no lock
        fd = None
    locked = False
    try:
        if fd is not None:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                locked = True
            except OSError:            # ENOLCK and the like
                pass
        yield locked
    finally:
        if fd is not None:
            os.close(fd)               # closing releases the lock


def _folders_up(path):
    """The folder and every folder above it, up to the root – of its real path (links resolved first)."""
    path = os.path.realpath(path)
    while True:
        yield path
        parent = os.path.dirname(path)
        if parent == path:
            return
        path = parent


def _sync_key_dirs():
    """The folder that holds the key decides, the folder that holds that one (another process may have made it and
    stopped before syncing) and the folder of each folder this process made for it (FAILED if one of
    them failed – then nothing depends on the key yet and it is tried again; else IMPOSSIBLE if one cannot be synced at
    all; else SYNCED). The other folders above it are synced as far as possible too; a failure there is reported, but
    blocks nothing: they existed before, and a lasting error there would block for good.

    Known limit, accepted on purpose (as for the key pepper in keys._sync_pepper_dir): a folder chain several levels
    deep that another process made, or that this process made before a restart (_made lives in memory only), is not
    decisive beyond the folder holding the key's folder. In the app the key lives directly in /data, which the
    Supervisor makes before the start, so this needs FOOODIE_PREFERENCES_KEY pointing at a new nested folder."""
    own, *above = _folders_up(os.path.dirname(KEY) or ".")
    decisive = [own] + above[:1] + [f for f in above[1:] if any(os.path.dirname(m) == f for m in _made)]
    results = [_sync_dir(f) for f in decisive]
    if FAILED in results:
        return FAILED
    if IMPOSSIBLE not in results:      # only once they are surely on disk: else they stay decisive
        _made.clear()
    others = [_sync_dir(f) for f in above if f not in decisive]          # all of them, as far as possible
    if FAILED in others and not _state.get("above_told"):
        print("A folder above the preferences key could not be synced", flush=True)
        _state["above_told"] = True
    return IMPOSSIBLE if IMPOSSIBLE in results else SYNCED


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


def _publish(tmp):
    """Give the complete temporary key its name unless another process did so already – check and publish as one step
    under the file lock, by hard link or (storage without hard links: FAT, some network shares) by rename. Without a
    working lock no process publishes at all: none could then replace a key another one already uses."""
    with _file_lock() as locked:
        if not locked:
            raise OSError("preferences key cannot be created safely here (no file locks)")
        if os.path.exists(KEY):        # another process was faster: use its key
            return
        try:
            os.link(tmp, KEY)
        except FileExistsError:
            pass
        except OSError as e:
            if not _no_hard_links(e):
                raise
            with contextlib.suppress(FileExistsError):
                os.rename(tmp, KEY)


def _no_hard_links(e):
    """Does this storage refuse hard links for good (FAT, some network shares, AppArmor without link permission)? Then no
    process can publish by hard link there, so a rename under the lock replaces nothing. Anything else (e.g. EIO) is
    not a reason to rename: another process may be linking right now."""
    return isinstance(e, PermissionError) or e.errno in (errno.ENOTSUP, errno.EOPNOTSUPP, errno.ENOSYS)


def _ciphers(k):
    """{prefix: cipher}; the first one encrypts: AES-256-GCM, readable on every system. AES-256-GCM-SIV (test versions
    of 0.9.2.9 wrote it; it needs OpenSSL 3.2) is only read, where the system can, to convert those entries."""
    from cryptography.exceptions import UnsupportedAlgorithm
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    ciphers: dict[str, Any] = {_GCM: AESGCM(k)}
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCMSIV      # cryptography 42 or later
        siv = AESGCMSIV(k)
        siv.encrypt(bytes(12), b"probe", None)      # not empty: some OpenSSL versions refuse that
        ciphers[_SIV] = siv
    except (ImportError, UnsupportedAlgorithm):
        pass
    return ciphers


def _aad(who, kind):
    return b"fooodie-preference\0" + str(who).encode() + b"\0" + str(kind).encode()


PAD = 256                         # every text is encrypted as a multiple of this many bytes: its length tells nothing (F15)
_PADDED = b"\x01"                 # first byte of a padded text (a text typed in never starts with it)


def _pad(text):
    """The text, then 0x80 and zeros up to a multiple of PAD (ISO/IEC 7816-4), behind the mark _PADDED."""
    b = text.encode()
    size = -(-(len(b) + 2) // PAD) * PAD
    return _PADDED + b + b"\x80" + b"\x00" * (size - len(b) - 2)


def _unpad(raw):
    """-> (text, padded). An entry from before 0.9.3.4 is its text as it is."""
    if raw[:1] != _PADDED:
        return raw.decode(), False
    body = raw[1:].rstrip(b"\x00")
    if not body.endswith(b"\x80"):
        raise ValueError("entry not readable")
    return body[:-1].decode(), True


def _encrypt(ciphers, who, kind, text):
    """Always with a key that is on disk: enter checks for _NOT_ON_DISK first, conversions have their key."""
    prefix, cipher = next(iter(ciphers.items()))
    nonce = os.urandom(12)
    return prefix + base64.b64encode(nonce + cipher.encrypt(nonce, _pad(text), _aad(who, kind))).decode()


def _open(ciphers, who, kind, stored):
    """-> (text, padded) of an entry; ValueError if it is not readable (wrong key, changed, moved to someone else)."""
    from cryptography.exceptions import InvalidTag
    cipher = ciphers.get(str(stored)[:4])
    if cipher is None and _LEGACY in ciphers:       # not converted yet (the conversion failed this time)
        from cryptography.fernet import InvalidToken
        try:
            return ciphers[_LEGACY].decrypt(str(stored).encode()).decode(), False
        except InvalidToken:
            raise ValueError("entry not readable") from None
    if cipher is None:
        raise ValueError("unknown form")
    raw = base64.b64decode(str(stored)[4:], validate=True)
    try:
        return _unpad(cipher.decrypt(raw[:12], raw[12:], _aad(who, kind)))
    except InvalidTag:
        raise ValueError("entry not readable") from None


def _decrypt(ciphers, who, kind, stored):
    """The text of an entry; ValueError if it is not readable (wrong key, changed, moved to someone else)."""
    return _open(ciphers, who, kind, stored)[0]


def _pad_all(ciphers):
    """Entries from before 0.9.3.4 told their exact length: encrypted once more, padded (one transaction). True when
    done; unreadable ones stay as they are."""
    import sqlite3
    n = 0
    try:
        with db.transaction():
            for r in db.rows("SELECT id, who, kind, value FROM preferences"):
                try:
                    text, padded = _open(ciphers, r["who"], r["kind"], r["value"])
                except ValueError:     # changed, moved or another key: stays as it is
                    continue
                if not padded:
                    db.run("UPDATE preferences SET value=? WHERE id=?", _encrypt(ciphers, r["who"], r["kind"], text), r["id"])
                    n += 1
    except (sqlite3.Error, OSError):   # e.g. locked or disk full: rolled back, tried again later (readable meanwhile)
        return False
    if n:
        print("Preferences entries padded to a fixed length: %d" % n, flush=True)
    return True


def _cipher():
    """The ciphers – after moving entries of the old Fernet key over once. If the new key cannot be read or made (broken
    file, full storage), old entries are still read with the old keys and nothing new is saved until it works again."""
    with _moved:
        try:
            ciphers = _ciphers(_key())
        except (OSError, ValueError) as e:
            if not _state.get("key_told"):         # once, not on every request
                print("Preferences key not usable (%s) – old entries are read, nothing new is saved" % e, flush=True)
                _state["key_told"] = True
            old, _current, _waiting = _old_keys()
            ciphers = {_NOT_ON_DISK: e}           # saving fails as before, with the same error
            if old is not None:
                ciphers[_LEGACY] = old
            return ciphers
        _state["key_told"] = False
        if _state["durable"] != SYNCED:            # the key's name survives a power loss before anything depends on it
            _state["durable"] = _sync_key_dirs()
        if not _state["moved"]:        # converting needs a synced folder; until then old entries are read as they are
            _state["moved"] = _move(ciphers, _state["durable"] == SYNCED)
        if not _state.get("siv") and _state["durable"] != FAILED:    # converting writes: not before the key is on disk
            _state["siv"] = _from_siv(ciphers)
        if _state.get("siv") and _state["moved"] and not _state.get("padded") and _state["durable"] != FAILED:
            _state["padded"] = _pad_all(ciphers)
        elif not _state.get("siv") and not _state.get("siv_told") and _SIV in ciphers \
                and db.one("SELECT 1 FROM preferences WHERE value LIKE 'v2s:%' LIMIT 1"):
            print("GCM-SIV preferences entries wait until the key's folder can be synced – tried again later "
                  "(do not move this data to a system without GCM-SIV yet)", flush=True)
            _state["siv_told"] = True
        # FAILED (e.g. EIO): reading works, writing waits until the folder could be synced. IMPOSSIBLE (storage that
        # cannot sync folders at all): writing is allowed – blocking it would mean never saving an allergy there; the
        # key file itself is synced, and the risk exists only right after the key was first made.
        if _state["durable"] == FAILED:
            ciphers[_NOT_ON_DISK] = OSError("preferences key is not safely on disk yet – please try again later")
    return ciphers


def _from_siv(ciphers):
    """Entries test versions of 0.9.2.9 stored with AES-GCM-SIV become AES-GCM (once, in one transaction), so a backup
    can be read on every system. True when done – or when this system cannot read them (then there is nothing to do
    here; planning reports them)."""
    if _SIV not in ciphers:
        return True
    import sqlite3
    n = left = 0
    try:
        with db.transaction():
            for r in db.rows("SELECT id, who, kind, value FROM preferences WHERE value LIKE 'v2s:%'"):
                try:
                    text = _decrypt(ciphers, r["who"], r["kind"], r["value"])
                except ValueError:     # changed, moved or another key: stays as it is, counted
                    left += 1
                    continue
                db.run("UPDATE preferences SET value=? WHERE id=?", _encrypt(ciphers, r["who"], r["kind"], text), r["id"])
                n += 1
    except (sqlite3.Error, OSError):   # e.g. locked or disk full: rolled back, tried again later (readable meanwhile)
        print("GCM-SIV preferences entries could not be converted yet – tried again later", flush=True)
        return False
    # always, also 0 (a backup made after converting): the check before moving the data to a system without GCM-SIV
    print("GCM-SIV preferences entries converted to AES-256-GCM: %d, not readable: %d" % (n, left), flush=True)
    return True


def _kept_keys():
    """The kept old keys: preferences.key.old, then .old.1, .old.2, … in the order they were kept (only the names the
    app writes: ASCII digits). An OSError if the folder cannot be listed (never a list with keys missing)."""
    folder, base = os.path.split(KEY_OLD)
    prefix = base + ".old."
    numbered = sorted((int(n[len(prefix):]), n) for n in os.listdir(folder or ".")
                      if n.startswith(prefix) and n[len(prefix):].isascii() and n[len(prefix):].isdigit())
    return [KEY_OLD + ".old"] + [os.path.join(folder, n) for _, n in numbered]


def _old_keys():
    """The old Fernet keys: (a MultiFernet of all readable ones or None, whether preferences.key itself is one of them,
    waiting). Every name is read directly: a missing one is skipped, a damaged one too; one that cannot be read right now
    – or a folder that cannot be listed – makes waiting True, so converting is tried again later."""
    from cryptography.fernet import Fernet, MultiFernet
    waiting = False
    try:
        names = [KEY_OLD] + _kept_keys()
    except OSError:                    # the folder cannot be listed (e.g. mode 0300): the known names are still read
        print("Old preferences keys cannot be listed – converting is tried again later", flush=True)
        names, waiting = [KEY_OLD, KEY_OLD + ".old"], True
    found, current = [], False
    for name in names:
        try:
            k = pathlib.Path(name).read_bytes()
        except FileNotFoundError:
            if not os.path.lexists(name):
                continue               # really not there
            print("Old preferences key cannot be read – converting is tried again later", flush=True)
            waiting = True             # a link whose target is not there right now: tried again later
            continue
        except OSError:                # cannot be read right now (e.g. EIO): tried again on the next use
            print("Old preferences key cannot be read – converting is tried again later", flush=True)
            waiting = True
            continue
        try:
            found.append(Fernet(k))
        except ValueError:             # damaged for good: its entries cannot be read anyway – they stay as they are
            print("Old preferences key is damaged – entries encrypted with it are skipped", flush=True)
            continue
        current = current or name == KEY_OLD
    return (MultiFernet(found) if found else None), current, waiting


def _free_kept_name(k):
    """Where the old key is kept: preferences.key.old – unless a different key is kept there already (downgrade and a
    second upgrade): then the next free .old.N, so no kept key is ever replaced. The same key again: its own name. A
    taken name counts even if it cannot be read (a link to a key that is not there right now): OSError, nothing moved."""
    kept = [n for n in _kept_keys() if os.path.lexists(n)]
    for n in kept:
        if pathlib.Path(n).read_bytes() == k:
            return n                   # kept already: nothing is lost
    if not kept:
        return KEY_OLD + ".old"
    last = kept[-1].rsplit(".", 1)[1]
    return "%s.old.%d" % (KEY_OLD, int(last) + 1 if last.isdigit() else 1)


def _keep(target, locked):
    """The old key to its free kept name, never replacing a file there: by hard link (FileExistsError if the name was
    taken meanwhile), or – storage without hard links – by rename, but only under the file lock."""
    try:
        os.link(KEY_OLD, target)
    except FileExistsError:
        raise
    except OSError as e:
        if not (locked and _no_hard_links(e)):
            raise
        os.rename(KEY_OLD, target)
    else:
        _drop_old_key()


def _drop_old_key():
    """preferences.key goes once its kept name is surely on disk (folder synced) – else both stay (OSError) and it is
    tried again on the next start."""
    if _sync_dir(os.path.dirname(KEY_OLD) or ".") != SYNCED:
        raise OSError("kept name of the old key not surely on disk")
    os.unlink(KEY_OLD)


def _move(ciphers, durable=True):
    """Entries encrypted with Fernet (up to 0.9.2.8) are encrypted again in one transaction; only then does the old key
    go to preferences.key.old – kept, not deleted, in case a backup from before has to be read. A database from before
    that is restored later is converted with every kept key (after a downgrade and a second upgrade there are several:
    .old, .old.1, …; none is ever replaced)."""
    old, current, waiting = _old_keys()
    _state["waiting"] = waiting        # a kept key not readable right now (not: converting merely deferred)
    if old is None:
        return not waiting
    if waiting:                        # until then the entries of the readable keys are read with them
        ciphers[_LEGACY] = old
        return False
    if not durable:                    # the new key is not safely on disk yet: convert later, read with the old key
        if not _state.get("told"):     # once, not on every request (storage that cannot sync folders at all)
            print("Folder of the preferences key could not be synced – converting is tried again later", flush=True)
            _state["told"] = True
        ciphers[_LEGACY] = old
        return False
    import sqlite3
    from cryptography.fernet import InvalidToken
    try:
        with db.transaction():
            for r in db.rows("SELECT id, who, kind, value FROM preferences WHERE value NOT LIKE 'v2_:%'"):
                try:
                    text = old.decrypt(str(r["value"]).encode()).decode()
                except (InvalidToken, ValueError):     # already unreadable before: stays as it is
                    continue
                db.run("UPDATE preferences SET value=? WHERE id=?", _encrypt(ciphers, r["who"], r["kind"], text), r["id"])
    except (sqlite3.Error, OSError):   # e.g. locked or disk full: rolled back, tried again later
        print("Old preferences entries could not be converted yet – tried again later", flush=True)
        ciphers[_LEGACY] = old         # until then they are read with the kept key: no allergy goes missing
        return False
    if current:
        _keep_old_key()
    return True


def _keep_old_key():
    """preferences.key, converted, goes to its kept name (never replacing one); if that fails it is read again next
    start."""
    try:
        with _file_lock() as locked:   # choose the name and take it as one step (all processes)
            k = pathlib.Path(KEY_OLD).read_bytes()
            target = _free_kept_name(k)
            if not os.path.lexists(target):
                _keep(target, locked)
            elif pathlib.Path(target).read_bytes() == k:   # the very same key is kept there already: one copy is enough
                if os.path.islink(target):     # it would point to nothing: both stay
                    raise OSError("kept name is a link")
                _drop_old_key()        # a copy or a hard link of its own (e.g. left by an interrupted move)
            else:                      # taken by a different key: nothing is replaced or deleted
                raise OSError("name taken")
    except OSError:                    # the entries are moved already; the old key is only read again next start
        print("Old preferences key could not be renamed", flush=True)


def _tables():
    """db.SCHEMA creates the tables when connecting (once, under the lock) – nothing left to do here."""


# the last rating of each open page (person, recipe, day, page) -> its number there. In memory: a request on its way
# does not outlive a restart
_rated: dict[tuple[str, int, str, str], int] = {}
RATED_AT_MOST = 1000
# page -> the highest number forgotten there: up to it, a request may be older than one that was saved
_forgotten: dict[tuple[str, str], int] = {}


def _overtaken(recipe_id: int, who: str, date: str, order: Any) -> bool:
    """Has this page sent a newer rating that was saved already? order: {"page": its name, "number": counted up there –
    no clock, a phone's may be wrong}. Without one (an older card) the last to arrive counts."""
    page, number = (order.get("page"), order.get("number")) if isinstance(order, dict) else (None, None)
    if not isinstance(page, str) or not isinstance(number, int):
        return False
    key = (who, recipe_id, date, page[:40])
    known = _rated.get(key, _forgotten.get((who, page[:40])))
    if known is not None and number <= known:
        return True
    _rated.pop(key, None)                                # the newest one last: the oldest are forgotten first
    _rated[key] = number
    for old in list(_rated)[:-RATED_AT_MOST]:
        last, of_page = _rated.pop(old, 0), (old[0], old[3])
        _forgotten[of_page] = max(last, _forgotten.pop(of_page, last))
    for page_left in list(_forgotten)[:-RATED_AT_MOST]:
        _forgotten.pop(page_left, None)
    return False


def rate(recipe_id, who, date, stars, order=None):
    """Save the stars of a person for a dish on a day (0: take them back). One that arrives after a newer one of the
    same page changes nothing. -> rating(), with the stars stored for the day now. In a transaction (api.py)."""
    _tables()
    stars = int(stars)
    if not 0 <= stars <= 5:
        raise ValueError("1 bis 5 Sterne")
    if not _overtaken(recipe_id, who, date, order):
        _store_stars(recipe_id, who, date, stars)
    return dict(rating(recipe_id, who), stars=my_at(who, date).get(recipe_id, 0))


def _store_stars(recipe_id: int, who: str, date: str, stars: int) -> None:
    if stars == 0:
        db.run("DELETE FROM ratings WHERE recipe_id=? AND who=? AND date=?", recipe_id, who, date)
    else:
        db.run("INSERT OR REPLACE INTO ratings VALUES (?,?,?,?,?)", recipe_id, who, date, stars, time.time())


def rating(recipe_id, who=None):
    """Average, number of ratings, and the last one of this person with its day (changed or taken back there)."""
    _tables()
    r = db.one("SELECT AVG(stars) s, COUNT(*) n FROM ratings WHERE recipe_id=?", recipe_id)
    mine = who and db.one("SELECT stars, date FROM ratings WHERE recipe_id=? AND who=? ORDER BY ts DESC, rowid DESC LIMIT 1", recipe_id, who)
    return {"average": round(r["s"], 1) if r["s"] else None, "count": r["n"],
            "mine": {"stars": mine["stars"], "date": mine["date"]} if mine else None}


def sections():
    """recipe_id -> average (for the recipe list and the AI plan)"""
    _tables()
    return {r["recipe_id"]: round(r["s"], 1) for r in db.rows("SELECT recipe_id, AVG(stars) s FROM ratings GROUP BY recipe_id")}


def my_at(who, date):
    _tables()
    return {r["recipe_id"]: r["stars"] for r in db.rows("SELECT recipe_id, stars FROM ratings WHERE who=? AND date=?", who, date)}


# ---------------------------------------------------------------- preferences (encrypted)
def _norm(t):
    """Small letters without accents (“plátano” is “platano”, F62), digits and single spaces; the same in card.js (_myNorm)."""
    return _norm_lines((t or "").replace("\n", "")).strip()


_ACCENTS = re.compile("[\u00a8\u00af\u00b4\u00b8\u02d8-\u02dd]")


def _norm_lines(t):
    """_norm for several lines at once."""
    # (“ﬁ” as one character, from a PDF, is “fi”; an accent of its own, “M&M´s”, goes: NFKD would make a space of it)
    t = unicodedata.normalize("NFKD", _ACCENTS.sub("", unicodedata.normalize("NFC", t).lower()))
    for a, b in (("ß", "ss"), ("œ", "oe"), ("æ", "ae")):
        t = t.replace(a, b)
    return re.sub(r" {2,}", " ", re.sub(r"[^a-z0-9 \n]", "", t))              # (“Creme - fraiche” is “Creme fraiche”)


def _stem(t):
    """The start of a word that is looked for; a single one shorter for each accent, as other languages write it
    without (“Champiñón”, “Champignons”), but not under 5 letters: “plat” of “plátano” is a French plate. Same: card.js, _myStem."""
    accents = len(re.findall(r"[\u0300-\u036f]", re.sub(r"(?<=[aou])\u0308", "", unicodedata.normalize("NFD", (t or "").lower()))))
    t = _norm(t)
    return t[:max(4, min(len(t) - 2, len(t) if " " in t else max(5, len(t) - 2 - accents)))] if len(t) > 4 else t


class _Own(str):
    """A free text as its stem; full: the whole of it (the steps look at both, allergens.word_in_step)."""
    full: str


def _matcher(value):
    """A common allergen (any language) -> its allergens.Group with all its ingredient words; free text -> its stem."""
    own = _Own(_stem(value))
    own.full = _norm(value)
    return allergens.group(value) or own


def _matchers(value):
    """_matcher(value), and for a product brand (“Nutella”) also the names the recipes show instead of it (brands.plain)."""
    res = [_matcher(value)]
    if not isinstance(res[0], allergens.Group):
        for name in brands.products(value):
            own = _Own(_norm(name))            # whole: Fooodie wrote it there itself
            own.full = _norm(name)
            res.append(own)
    return res


_own_food = kept.Kept(4_000_000)      # steps made ready for own words: the plan asks for the same ones for every day


def _step_text(step):
    """A step in its parts (allergens.step_parts), and as a whole for an entry of several words, to look for one's own words in, one
    per line: other characters as a space, and left out as in _norm (“E-120” is “e120” there; “|” keeps the two apart).
    Pots (“Töpfen”) are written out: without the dots they would read like Topfen, the curd cheese."""
    def make():
        whole = allergens.POTS.sub("toepfen", unicodedata.normalize("NFC", step))
        parts = "\n".join(allergens.step_parts(whole)) + "\n"
        spaced = _norm_lines(re.sub(r"[^\w\n]|_", " ", parts + whole.replace("\n", " ")))
        left_out = _norm_lines(parts + whole.replace("\n", ""))
        return allergens.own_food(spaced.replace("\n", " |\n") + " |\n| " + left_out.replace("\n", "\n| "))
    return _own_food.get(step, len(step), make)


_hung_words = kept.Kept(4_000_000)


def _hung(text):
    """The hanging words of a line or step (allergens.hung) -> {the word: {the last words whose end it shares}}, as _norm writes them."""
    def make():
        res: dict[str, set[str]] = {}
        for word, last in allergens.hung(text):
            res.setdefault(_norm(word), set()).add(_norm(last))
        return res
    return _hung_words.get(text, lambda res: len(text) + 400 * sum(map(len, res.values())), make)


def _in_hung(own, words):
    """Whether an own word is meant by a hanging one: “Himbeeren” in “Him- und Brombeeren” – it starts with “him”, and the last word
    has the rest of it (its stem, at least four letters: “Rote” is not in “Rot- oder Weißkohl”). words: _hung() of the text. Same: card.js, _myHung."""
    full = getattr(own, "full", "")
    return any(full[i:max(len(own), i + 4)] in last for i in range(2, len(full) - 3) for last in words.get(full[:i], ()))


def enter(who, kind, value):
    _tables()
    if kind not in KINDS:
        raise ValueError(_('Type must be allergie or mag_nicht.'))
    value = str(value or "").strip()[:60]
    if len(_norm(value)) < 3:
        raise ValueError(_('Please at least 3 letters (e.g. “nuts”, “coriander”).'))
    with _moved:                       # looked up, counted and added as one: many at once cannot pass the limit (F70)
        return _enter(who, kind, value)


def _enter(who, kind, value):
    # the rows and whether an old key is unreadable right now: one state
    c, rows = _snapshot("SELECT * FROM preferences WHERE who=? ORDER BY kind, id", who)
    waiting = not _state["moved"] and _state.get("waiting")
    if _NOT_ON_DISK in c:              # key not readable right now: never checked against a list missing entries
        raise c[_NOT_ON_DISK]
    mine = _entries(c, rows, who)
    same = [e["id"] for e in mine if e["kind"] == kind and _norm(e["value"]) == _norm(value)]
    if same:                           # there already
        return same[0]
    shown = {e["id"] for e in mine}
    if waiting and any(r["kind"] == kind and r["id"] not in shown and not str(r["value"]).startswith((_SIV, _GCM))
                       for r in rows):
        # an old entry whose key cannot be read right now may be the same: tried again later (a row that no readable
        # key opens is damaged for good and blocks nothing)
        raise OSError("old entries cannot be checked right now – tried again later")
    if sum(1 for e in mine if e["kind"] == kind) >= MAX_PER_KIND:     # every plan view decrypts all entries
        raise ValueError(_('At most %d entries per list.') % MAX_PER_KIND)
    vid = db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,?)", who, kind,
                _encrypt(c, who, kind, value), time.time())       # the key the list was checked with
    return vid


def delete(who, vid, unreadable=False):
    """unreadable: removed from the sidebar's "not readable" list – only while it still cannot be read. An entry whose
    key came back in the meantime stays, and the answer's lists show it to the owner again."""
    _tables()
    if not unreadable:
        db.run("DELETE FROM preferences WHERE id=? AND who=?", int(vid), who)
        return
    with _moved:                       # read and delete as one state: no conversion or key change in between
        c, rows = _snapshot("SELECT * FROM preferences WHERE id=? AND who=?", int(vid), who)
        if rows and not _entries(c, rows, who):
            # only the row as it was checked: saved again meanwhile (new value) or gone, it stays as it is
            db.run("DELETE FROM preferences WHERE id=? AND who=? AND value=?", int(vid), who, rows[0]["value"])


MAX_PER_KIND = 100


def _snapshot(sql, *a):
    """The ciphers and the rows, read together: no conversion can change the rows' form in between. Old Fernet rows
    after the conversion (an old database put back while the app runs): converted too, if a kept key reads them – one
    that none reads costs only reading the small key files, never a new conversion."""
    with _moved:
        c = _cipher()
        rows = db.rows(sql, *a)
        legacy = [r for r in rows if not str(r["value"]).startswith((_SIV, _GCM))]
        again = False
        if _state["moved"] and _LEGACY not in c and legacy and _readable(legacy):
            _state["moved"] = False
            again = True
        if _state.get("siv") and _readable_siv(c, rows):   # GCM-SIV entries put back while running: converted too
            _state["siv"] = False
            again = True
        if _GCM not in c and any(str(r["value"]).startswith(_GCM) for r in rows):    # converted by another process
            again = True               # while this one had no new key: read the key again
        if again:
            c = _cipher()
            rows = db.rows(sql, *a)
        return c, rows


def _readable_siv(c, rows):
    """Is one of these rows a GCM-SIV entry this system reads (unreadable ones never start a conversion)?"""
    for r in rows:
        if str(r["value"]).startswith(_SIV) and _SIV in c:
            try:
                _decrypt(c, r["who"], r["kind"], r["value"])
                return True
            except ValueError:
                continue
    return False


def _readable(rows):
    """Does one of the kept old keys read one of these rows?"""
    from cryptography.fernet import InvalidToken
    old, _current, _waiting = _old_keys()
    for r in rows:
        try:
            if old is not None and old.decrypt(str(r["value"]).encode()):
                return True
        except (InvalidToken, ValueError):
            continue
    return False


def owned(who):
    _tables()
    c, rows = _snapshot("SELECT * FROM preferences WHERE who=? ORDER BY kind, id", who)
    return _entries(c, rows, who)


def listing(who):
    """The sidebar's lists, from one read: owned (readable) and unreadable – [{id, kind}] of entries that cannot be
    read here (missing or other key, changed), shown without their text so the owner can remove them and enter them
    again (the only way out when the key is lost). An entry is never in both."""
    _tables()
    c, rows = _snapshot("SELECT * FROM preferences WHERE who=? ORDER BY kind, id", who)
    owned_ = _entries(c, rows, who)
    shown = {e["id"] for e in owned_}
    return {"owned": owned_, "unreadable": [{"id": r["id"], "kind": r["kind"] if r["kind"] in KINDS else "allergy"}      # an unknown
                                             for r in rows if r["id"] not in shown]}    # kind stops the planning, too: shown there


def _entries(c, rows, who):
    """The readable entries of rows (read with ciphers c), each with the words the card highlights."""
    res = []
    for r in rows:
        try:
            e = {"id": r["id"], "kind": r["kind"], "value": _decrypt(c, who, r["kind"], r["value"])}
        except ValueError:             # key gone/broken or entry changed: not shown
            continue
        g = allergens.group(e["value"])
        if g:
            e["match"] = g.spec()        # the card highlights with the same words as the plan
        else:
            if r["kind"] == "allergy":
                e["tools"] = allergens.NOT_FOOD
            also = brands.products(e["value"])
            if also:                     # a brand: the names the recipes show instead of it
                e["also"] = also
        res.append(e)
    return res


def planning_entries():
    """Internal, for planning: [(who, kind, stem or allergens.Group)] – never leaves the server. An allergy that cannot
    be read raises ValueError: planning without it could put the very dish on the plan (fail safe, Codex); a dislike
    that cannot be read is only left out."""
    _tables()
    if not db.one("SELECT 1 FROM preferences LIMIT 1"):
        return []                      # nothing entered: plan without touching any key
    c, rows = _snapshot("SELECT who, kind, value FROM preferences")     # converts old entries first
    res, unreadable = [], 0
    for r in rows:
        try:
            res += [(r["who"], r["kind"], m) for m in _matchers(_decrypt(c, r["who"], r["kind"], r["value"]))]
        except ValueError:             # key gone/broken, entry changed, or a test version's GCM-SIV entry where it cannot be read
            if r["kind"] != "dislike":
                raise
            unreadable += 1
    if unreadable:
        print("%d preference entries cannot be read here – the plan does not consider them; "
              "put the key file back, or remove the entries shown as not readable "
              "and enter them again" % unreadable, flush=True)
    return res


def _recipe_texts(recipe):
    parts = set()
    for z in recipe.get("ingredients") or []:
        parts.add(_norm(z))
        for t in ingredients.split(z):
            parts.add(_norm(t["liquid_of"] or t["name"]))        # “Lake der Cornichons” is a pickle here
    return parts


_groups_found = kept.Kept(4_000_000)      # recipe text -> {(kind, allergen group): found?}; own words are quick, and nobody's business
CHECK_MAX = 200_000         # characters of all steps the check reads (a real recipe: some 10,000)


def hits(recipe, entries=None):
    """-> {"allergy": {who…}, "dislike": {who…}} for a recipe

    Allergen groups look at the whole ingredient lines, like the card – the parsed names drop words that matter
    (“Buchweizenmehl” -> “weizenmehl”, “Kokosmilch” stays but “Sojamilch” -> “milch”).
    An allergy looks at the steps, too: “50 g Erdnüsse zerstoßen” may be written only there. Steps longer than CHECK_MAX are
    not read (F18): then the dish suits nobody with an allergy – never “nothing found”."""
    res: dict[str, set[str]] = {"allergy": set(), "dislike": set()}
    lines = list(map(str, recipe.get("ingredients") or []))
    steps = [str(s) for s in recipe.get("steps") or []]
    unread = sum(map(len, steps)) > CHECK_MAX
    entries = entries if entries is not None else planning_entries()
    own = any(not isinstance(m, allergens.Group) for _who, _kind, m in entries)
    texts = _recipe_texts(recipe) if own else set()
    # looked up once and not for every entry: those of a crafted recipe are too many to be remembered
    hung_lines = [z for z in map(_hung, map(str, lines)) if z] if own else []
    hung_steps = [z for z in map(_hung, steps) if z] if own and not unread else []

    # a heading names what is made, like a step (“Für den Kuchen”); with nothing below it, it counts as an ingredient
    parts = ingredients.named_parts(lines)
    made = [z for z, part in zip(lines, parts, strict=True) if part]
    eaten = [z for z, part in zip(lines, parts, strict=True) if not part]

    def found(kind, m, group):
        if any(map(m.in_step, made)) or any(map(m.hits, eaten)) if group else any(m in t for t in texts):
            return True
        if not group and any(_in_hung(m, z) for z in hung_lines):
            return True
        if kind != "allergy" or unread:
            return kind == "allergy"
        if group:
            return any(m.in_step(s) for s in steps)
        return any(_in_hung(m, z) for z in hung_steps) or any(allergens.word_in_food(m, _step_text(s), getattr(m, "full", "")) for s in steps)

    # the plan asks for the same recipe on every day and in every open card (F34)
    known = _groups_found.get((tuple(map(str, lines)), tuple(steps)), sum(map(len, steps)) + sum(len(str(z)) for z in lines), dict)
    for who, kind, m in entries:
        if not isinstance(m, allergens.Group):
            yes = found(kind, m, False)
        elif (kind, m) in known:
            yes = known[kind, m]
        else:
            yes = known[kind, m] = found(kind, m, True)
        if yes:
            res[kind].add(who)
    return res


_ENTRIES = "SELECT id, who, kind, value FROM preferences ORDER BY id"


def _state_of(rows: list[Any]) -> str:
    return hashlib.sha256(repr([(row["id"], row["kind"], row["value"]) for row in rows]).encode()).hexdigest()[:16]


def _with_partly(entries: str) -> str:
    """The state of the entries, and of the recipes that were read only in part: which, compared by now or not, and their
    text (imported again with the same gaps, or completed: an open view must show the list the notice is about)."""
    rows = db.rows("SELECT id, read_partly, compared_at, ingredients, steps FROM recipes "
                   "WHERE read_partly IS NOT NULL ORDER BY id")
    return hashlib.sha256(repr([entries, rows]).encode()).hexdigest()[:16]


def state() -> str:
    """Changes with every entry added or removed, and when a recipe was read in part or compared with its original. Says
    nothing else about them: whoever keeps a recipe with its marks (the card) sees by it that they are old. "" if the
    store cannot be read."""
    try:
        _tables()
        return _with_partly(_state_of(db.rows(_ENTRIES)))
    except sqlite3.Error:
        return ""


def _allergies() -> tuple[list[Any], bool, str]:
    """-> (what somebody in the family must not eat, all of it readable?, the state of just these entries). Unlike
    planning_entries the readable ones count even when others cannot be read: a mark more helps, and the view says that
    something is missing."""
    try:
        _tables()
        cipher, found = None, db.rows(_ENTRIES)
        if any(row["kind"] != "dislike" for row in found):       # without an allergy no key is needed
            cipher, found = _snapshot(_ENTRIES)
    except (ImportError, OSError, ValueError, sqlite3.Error):
        return [], False, ""
    entries: list[Any] = []
    whole = True
    for row in found:
        if row["kind"] == "dislike":           # one whose kind is missing (damaged) counts, as in plan.allergy_entries
            continue
        try:
            entries += _matchers(_decrypt(cipher, row["who"], row["kind"], row["value"]))
        except ValueError:
            whole = False
    return entries, whole, _state_of(found)


# (state, language, recipe) -> places: a long recipe takes seconds, and is opened again and again
_marks_found = kept.Kept(400_000)


def marks(recipe: dict[str, Any]) -> dict[str, Any]:
    """Where a recipe as shown (api._recipe_shown) names what somebody in the family must not eat, for every view and
    every device: only the places, never who or what. -> {ingredients, steps, info: the lines, shown steps and lines
    below them; more: it does not suit everyone, but no place can be named; unknown: not everything could be checked –
    to be said, not to look as if all were well; checked: there are allergies at all; state}"""
    entries, whole, now = _allergies()
    # before the places are looked for, which can take seconds: compared meanwhile, the card asks again
    shown_state = _with_partly(now) if now else state()
    steps = [str(step) for step in recipe["steps"]]
    unread = bool(entries) and sum(map(len, steps)) > CHECK_MAX
    shown_fields = ("ingredients", "steps", "view_steps", "view_origin", "view_tips", "view_info")
    text = repr([recipe[field] for field in shown_fields] + [unread])

    def look() -> dict[str, Any]:
        return _places(recipe, steps, entries, unread)
    # kept only if every entry could be read: what was found without some is not the answer once others are there
    # the language of the device: some words for an ingredient are only known in one
    key = (now, ingredients.list_language(), hashlib.sha256(text.encode("utf-8", "surrogatepass")).digest())
    places = _marks_found.get(key, _held, look) if whole else look()
    return {**places, "unknown": unread or not whole, "checked": bool(entries) or not whole, "state": shown_state}


def _held(places: dict[str, Any]) -> int:
    """What kept places weigh, in characters: some ten for each number."""
    return 10 * sum(len(places[part]) for part in ingredients.MARKED_PARTS)


def _line_names(line: str, part: bool, entries: list[Any]) -> bool:
    """An ingredient line or heading names one of the entries. part: a heading with ingredients below it."""
    texts, hung = _recipe_texts({"ingredients": [line]}), _hung(line)
    return any((entry.in_step(line) if part else entry.hits(line)) if isinstance(entry, allergens.Group)
               else any(entry in text for text in texts) or _in_hung(entry, hung) for entry in entries)


def _step_names(step: str, entries: list[Any]) -> bool:
    """A step, tip or info line names one of the entries."""
    return any(entry.in_step(step) if isinstance(entry, allergens.Group)
               else _in_hung(entry, _hung(step))
               or allergens.word_in_food(entry, _step_text(step), getattr(entry, "full", "")) for entry in entries)


def marks_or_unknown(recipe: dict[str, Any]) -> dict[str, Any]:
    """marks() for a recipe from the database, shown by the card, printed or read out: a check that fails is no reason
    to show nothing, and not to be passed over either."""
    # an import that read only a part of it: the allergen may be in the rest, whoever is allergic to what
    partly = {"read_partly": recipe["read_partly"]} if recipe.get("read_partly") else {}
    with runtime.keep_going():
        found = {**marks({**ingredients.view_fields(recipe["steps"], db.step_keep(recipe)), **recipe}), **partly}
        now = db.recipe(recipe["id"]) or {}
        # changed or compared since this recipe was read: its state is not the one of now, the card asks again
        same = all(now.get(field) == recipe.get(field) for field in ("ingredients", "steps", "read_partly"))
        return found if same else {**found, "state": ""}
    return {"unknown": True, **partly}


def _places(recipe: dict[str, Any], steps: list[str], entries: list[Any], unread: bool) -> dict[str, Any]:
    """The places for marks(): entries are what somebody must not eat, unread: the steps are too long to be looked at."""
    places: dict[str, Any] = {part: [] for part in ingredients.MARKED_PARTS}
    if entries:
        lines = list(map(str, recipe["ingredients"]))
        parts = ingredients.named_parts(lines)
        places["ingredients"] = [i for i, line in enumerate(lines) if _line_names(line, parts[i], entries)]
    if entries and not unread:
        origin = recipe["view_origin"]
        places["info"] = [i for i, line in enumerate(recipe["view_info"]) if _step_names(line, entries)]
        shown = {i for i, (step, tips) in enumerate(zip(recipe["view_steps"], recipe["view_tips"], strict=True))
                 if any(_step_names(text, entries) for text in (step, *tips))}
        for stored, step in enumerate(steps):   # a long step is shown in parts: found only in the whole, all count
            if places["info"] and stored == origin[-1]:     # (cut from the last step: the line below it has the mark)
                continue
            if _step_names(step, entries) and not any(origin[i] == stored for i in shown):
                shown |= {i for i, belongs in enumerate(origin) if belongs == stored}
        places["steps"] = sorted(shown)
    # the plan's own check has the last word: what it finds and no place shows is said for the whole dish
    found = not unread and bool(hits(recipe, [("", "allergy", entry) for entry in entries])["allergy"])
    return {**places, "more": found and not any(places.values())}


# ---------------------------------------------------------------- duplicate recipes
def _title_norm(t):
    t = _norm(t)
    t = re.sub(r"\b(rezept|einfach|schnell|lecker|klassisch|omas?|selbstgemacht|selbstgemachte|und|mit|der|die|das)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip()


DUPLICATES_SECONDS = 20         # one search for duplicates; 1,000 ordinary recipes take about a second


def duplicates():
    return duplicate_search()[0]


def _with_source_text(pairs):
    for p in pairs:
        for side in ("a", "b"):
            p[side]["source_text"] = db.source_stored(p[side]["source"])   # a text source still shows, not “no source”
            p[side]["source"] = db.source_web(p[side]["source"])           # the link value only (None for a text source)
    return pairs


def duplicate_search():
    """Find similar recipes: same source or a very similar title (or the same ingredients) -> (pairs, all compared?). It ends after
    DUPLICATES_SECONDS: some thousand crafted titles would take hours (F48)."""
    end = time.monotonic() + DUPLICATES_SECONDS
    rz = db.rows("SELECT id, title, source, image, ingredients FROM recipes WHERE status='ok' ORDER BY id")
    pairs: list[dict[str, Any]] = []
    bits: dict[tuple[str, int], int] = {}            # “the second a” -> its bit: the letters two titles share are counted at once
    for r in rz:
        r["name"], r["letters"], count = _title_norm(r["title"]), 0, collections.Counter[str]()
        for x in r["name"]:
            count[x] += 1
            r["letters"] |= 1 << bits.setdefault((x, count[x]), len(bits))
    for i, a in enumerate(rz):
        for b in rz[i + 1:]:
            if time.monotonic() > end:
                return _with_source_text(pairs), False
            reason = None
            if a["source"] and a["source"] == b["source"]:
                reason = _('same source')
            else:
                least = 0.7 if a["ingredients"] == b["ingredients"] else 0.88
                both = len(a["name"]) + len(b["name"])
                if both and 2.0 * (a["letters"] & b["letters"]).bit_count() / both < least:
                    continue                          # too few letters in common for any order of them
                q = difflib.SequenceMatcher(None, a["name"], b["name"]).ratio()
                if q >= 0.88:
                    reason = _('almost the same title')
                elif q >= least:
                    reason = _('same ingredients')
            if reason:
                pairs.append({"a": {"id": a["id"], "title": a["title"], "source": a["source"], "image": a["image"]},
                              "b": {"id": b["id"], "title": b["title"], "source": b["source"], "image": b["image"]}, "reason": reason})
    return _with_source_text(pairs), True


def merge(keep, away):
    """Move everything from “away” to “keep” (plan, notes, ratings, shopping), then delete “away” – inside the caller's
    transaction: every reference as one, a job in between sees one recipe or the other (Codex 11)."""
    _tables()
    keep, away = int(keep), int(away)
    if keep == away:
        raise ValueError(_('The same recipe twice.'))
    # read inside it: one of them deleted for good at the same moment must not take the other's references along
    a, b = db.one("SELECT * FROM recipes WHERE id=?", keep), db.one("SELECT * FROM recipes WHERE id=?", away)
    if not a or not b:
        raise ValueError(_('Recipe does not exist.'))
    import shopping
    held = shopping.meals_held(away)
    db.run("UPDATE suggestions SET recipe_id=? WHERE recipe_id=?", keep, away)
    db.run("UPDATE courses SET recipe_id=? WHERE recipe_id=?", keep, away)      # menus too (scan 2026-12-19 F24)
    db.run("UPDATE OR IGNORE comments SET recipe_id=? WHERE recipe_id=?", keep, away)
    db.run("UPDATE OR IGNORE ratings SET recipe_id=? WHERE recipe_id=?", keep, away)
    # the shopping marks of the day too – held back fresh things and what was left out as at home, not only
    # “taken over” (Codex 11); one keep already has for that day and name stays, away's copy goes
    for table in ("shopped", "fresh_later", "left_out"):
        db.run("UPDATE OR IGNORE %s SET recipe_id=? WHERE recipe_id=?" % table, keep, away)
        db.run("DELETE FROM %s WHERE recipe_id=?" % table, away)
    shopping.held_follow({(d, keep if key == away else key, lang) for d, key, lang in held}, away, keep)
    old = "%d:" % away            # “everything at home” names the day's dish first (plan.meals_of)
    db.run("UPDATE home_days SET what=? || substr(what, ?) WHERE substr(what, 1, ?)=?", "%d:" % keep, len(old) + 1, len(old), old)
    db.run("UPDATE imports SET recipe_id=? WHERE recipe_id=?", keep, away)
    db.run("UPDATE learn_log SET recipe_id=? WHERE recipe_id=?", keep, away)       # what was learned about it
    # its filters go: they were judged by away's own ingredients (vegetarian, without nuts …) – keep is judged by its own
    db.run("DELETE FROM recipe_tags WHERE recipe_id=?", away)
    # preparation reminders already sent name the recipe (reminders.prepare): not a second time
    db.run("UPDATE OR IGNORE reminded SET kind=replace(kind, ?, ?) WHERE kind LIKE ?", " %d " % away, " %d " % keep,
           "prep ____-__-__ %d %%" % away)
    if not a["source"] and b["source"]:
        db.run("UPDATE recipes SET source=? WHERE id=?", b["source"], keep)
    db.run("DELETE FROM ratings WHERE recipe_id=?", away)
    db.run("DELETE FROM recipes WHERE id=?", away)
