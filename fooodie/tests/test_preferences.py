# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ratings, allergies/“I don't like” (encrypted) and duplicate recipes (1.14.0)."""
import base64
import contextlib
import datetime as dt
import importlib.util
import errno
import os
import shutil
import pathlib
import tempfile
import unittest
from unittest import mock

import db as db
import plan
import preferences

CRYPTO = importlib.util.find_spec("cryptography") is not None

B, S, W = "Alex Example", "Sam Example", "Kim Example"


def recipe(title, ingr, source=None):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."], "source": source})


REAL_LINK = os.link


def link(src, dst):
    """A hard link – or, where the temporary folder cannot hard link (e.g. a sandbox or exFAT), a copy under the new name
    that behaves the same for these tests: the hard-link code is tested on every system, not only where links work
    (an external review measured 99.98 % coverage on such a system)."""
    try:
        return REAL_LINK(src, dst)
    except OSError as e:
        if not preferences._no_hard_links(e):
            raise
    # created at once and only if new (FileExistsError as a link gives), with the source's mode (0600 stays 0600)
    fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), os.stat(src).st_mode & 0o777)
    with os.fdopen(fd, "wb") as f, open(src, "rb") as s:
        f.write(s.read())
    return None


def told(said):
    """Everything printed (a test checks that a message was among it, not that nothing followed it)."""
    return " | ".join(str(c[0][0]) for c in said.call_args_list)


class Rating(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_stars(self):
        r = recipe("Gulasch", ["1 kg Rind"])
        preferences.rate(r, B, "2026-11-18", 5)
        preferences.rate(r, S, "2026-11-18", 3)
        self.assertEqual(preferences.rating(r), {"average": 4.0, "count": 2, "mine": None})
        preferences.rate(r, B, "2026-11-18", 0)                 # withdraw
        self.assertEqual(preferences.sections(), {r: 3.0})
        with self.assertRaises(ValueError):
            preferences.rate(r, B, "2026-11-18", 7)

    def test_duplicates_and_merge(self):
        a = recipe("Omas Gulasch", ["1 kg Rind"], "https://x.de/gulasch")
        b = recipe("Gulasch – schnell und einfach", ["1 kg Rind"], "https://x.de/gulasch")
        c = recipe("Linsensuppe", ["Linsen"])
        p = preferences.duplicates()
        self.assertEqual([(x["a"]["id"], x["b"]["id"], x["reason"]) for x in p], [(a, b, "gleiche Quelle")])
        d = (plan.today() + dt.timedelta(days=2)).isoformat()
        plan.suggest(d, b, B)
        preferences.rate(b, S, "2026-11-01", 4)
        preferences.merge(a, b)
        self.assertEqual(plan.winner_recipe(d), a)
        self.assertEqual(preferences.sections(), {a: 4.0})
        self.assertIsNone(db.one("SELECT 1 FROM recipes WHERE id=?", b))
        self.assertTrue(db.one("SELECT 1 FROM recipes WHERE id=?", c))


@unittest.skipUnless(CRYPTO, "cryptography fehlt")
class Preferences(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.k = mock.patch.object(preferences, "KEY", os.path.join(tempfile.mkdtemp(), "v.key"))
        self.k.start()

    def tearDown(self):
        self.k.stop()

    def test_encrypted_and_only_own(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        preferences.enter(W, "dislike", "Koriander")
        raw = db.rows("SELECT value FROM preferences")
        self.assertFalse(any("nüsse" in r["value"].lower() or "korian" in r["value"].lower() for r in raw))
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertEqual(preferences.owned(B), [])
        with self.assertRaises(ValueError):
            preferences.enter(S, "allergy", "x")

    def test_hits(self):
        preferences.enter(S, "allergy", "Nüsse")
        t = preferences.hits({"ingredients": ["100 g gehackte Walnüsse", "1 Apfel"]})
        self.assertEqual(t["allergy"], {S})
        self.assertEqual(preferences.hits({"ingredients": ["1 Apfel"]})["allergy"], set())

    def test_ai_plan_lets_allergy_away(self):
        nut = recipe("Nusskuchen", ["200 g Haselnüsse", "3 Eier"])
        recipe("Linsensuppe", ["250 g Linsen", "1 Zwiebel"])
        recipe("Kartoffelsuppe", ["1 kg Kartoffeln", "1 Zwiebel"])
        preferences.enter(W, "allergy", "Haselnuss")
        start = (plan.today() + dt.timedelta(days=30)).isoformat()
        info = plan.ai_plan(B, start, 2)
        self.assertNotIn(nut, [t["recipe_id"] for t in info["days"]])
        u = plan.overview(start, 2)
        self.assertTrue(all(not v.get("fits_not") for t in u["days"] for v in t["suggestions"]))



@unittest.skipUnless(CRYPTO, "cryptography fehlt")
class Encryption(unittest.TestCase):
    """AES-256-GCM-SIV per entry, the person and kind as associated data, moving the Fernet entries of 0.9.2.8."""

    def setUp(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        old = os.path.join(self.dir, "preferences.key")
        p = mock.patch.multiple(preferences, KEY_OLD=old, KEY=old + "2")
        p.start()
        self.addCleanup(p.stop)
        s = mock.patch.dict(preferences._state, {"moved": False, "durable": None, "told": False, "key_told": False, "siv": False, "above_told": False,
                                                 "siv_told": False, "waiting": False})
        s.start()
        self.addCleanup(s.stop)
        made = mock.patch.object(preferences, "_made", [])
        made.start()
        self.addCleanup(made.stop)
        links = mock.patch.object(os, "link", link)          # the same on every file system (see link)
        links.start()
        self.addCleanup(links.stop)

    def old_entry(self, who, kind, text):
        from cryptography.fernet import Fernet
        if not os.path.exists(preferences.KEY_OLD):
            with open(preferences.KEY_OLD, "wb") as f:
                f.write(Fernet.generate_key())
        with open(preferences.KEY_OLD, "rb") as f:
            token = Fernet(f.read()).encrypt(text.encode()).decode()
        return db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,1.0)", who, kind, token)

    def test_new_key_and_form(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        with open(preferences.KEY, "rb") as f:
            self.assertEqual(len(f.read()), 32)
        if os.name == "posix":
            self.assertEqual(os.stat(preferences.KEY).st_mode & 0o777, 0o600)
        value = db.one("SELECT value FROM preferences")["value"]
        self.assertTrue(value.startswith(("v2s:", "v2g:")))
        preferences.enter(S, "allergy", "Sellerie")                         # the same person and kind
        a, b = (r["value"] for r in db.rows("SELECT value FROM preferences"))
        self.assertNotEqual(base64.b64decode(a[4:])[:12], base64.b64decode(b[4:])[:12])     # a new nonce every time
        self.assertEqual(sorted(e["value"] for e in preferences.owned(S)), ["Haselnüsse", "Sellerie"])

    def test_gcm_where_gcm_siv_is_missing(self):
        from cryptography.exceptions import UnsupportedAlgorithm
        from cryptography.hazmat.primitives.ciphers import aead
        with mock.patch.object(aead, "AESGCMSIV", side_effect=UnsupportedAlgorithm("no"), create=True):
            preferences.enter(S, "allergy", "Haselnüsse")
            self.assertTrue(db.one("SELECT value FROM preferences")["value"].startswith("v2g:"))
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])     # GCM stays readable

    def siv_entry(self, who, kind, text):
        """An entry as test versions of 0.9.2.9 stored it: AES-256-GCM-SIV."""
        from cryptography.exceptions import UnsupportedAlgorithm
        from cryptography.hazmat.primitives.ciphers import aead
        try:                                                                # asked of the library, not of the app
            siv = aead.AESGCMSIV(preferences._key())
            siv.encrypt(bytes(12), b"probe", None)
        except (AttributeError, UnsupportedAlgorithm):
            self.skipTest("this system has no GCM-SIV (OpenSSL < 3.2)")
        nonce = os.urandom(12)
        value = "v2s:" + base64.b64encode(nonce + siv.encrypt(nonce, text.encode(), preferences._aad(who, kind))).decode()
        return db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,1.0)", who, kind, value)

    def test_new_entries_are_aes_gcm_everywhere(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        self.assertTrue(db.one("SELECT value FROM preferences")["value"].startswith("v2g:"))   # even with GCM-SIV

    def test_gcm_siv_entries_of_a_test_version_become_aes_gcm(self):
        self.siv_entry(S, "allergy", "Haselnüsse")
        with mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertIn("GCM-SIV preferences entries converted to AES-256-GCM: 1, not readable: 0", told(said))   # README
        self.assertTrue(db.one("SELECT value FROM preferences")["value"].startswith("v2g:"))   # converted once
        self.assertTrue(preferences._state["siv"])

    def test_a_backup_converted_before_is_reported_too(self):
        self.siv_entry(S, "allergy", "Haselnüsse")                          # (skipped where GCM-SIV is missing)
        db.run("DELETE FROM preferences")
        preferences.enter(S, "allergy", "Haselnüsse")                       # only AES-GCM entries
        with mock.patch.dict(preferences._state, {"siv": False}), mock.patch("builtins.print") as said:
            preferences.owned(S)                                            # the first read after a restart
        self.assertIn("GCM-SIV preferences entries converted to AES-256-GCM: 0, not readable: 0", told(said))   # nothing left

    def test_gcm_siv_entries_that_cannot_be_converted_yet(self):
        self.siv_entry(S, "allergy", "Haselnüsse")
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?, 'dislike', 'v2s:AAAA', 1.0)", W)   # broken
        with mock.patch.object(preferences, "_encrypt", side_effect=OSError("disk full")), \
                mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # readable meanwhile
        self.assertIn("tried again later", told(said))
        self.assertFalse(preferences._state["siv"])
        with mock.patch("builtins.print") as said:
            preferences.owned(S)                                            # works now
        self.assertIn("converted to AES-256-GCM: 1, not readable: 1", told(said))   # the broken one is counted
        self.assertEqual([r["value"][:4] for r in db.rows("SELECT value FROM preferences ORDER BY id")],
                         ["v2g:", "v2s:"])                                  # the broken one stays as it is

    def test_gcm_siv_entries_put_back_while_running_are_converted_too(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        self.assertTrue(preferences._state["siv"])
        self.siv_entry(W, "dislike", "Koriander")                          # a test version's backup put back
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Koriander"])
        self.assertTrue(all(r["value"].startswith("v2g:") for r in db.rows("SELECT value FROM preferences")))
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?, 'dislike', 'v2s:AAAA', 1.0)", W)   # broken
        with mock.patch.object(preferences, "_from_siv", wraps=preferences._from_siv) as convert, \
                mock.patch("builtins.print"):
            preferences.owned(W)
            preferences.planning_entries()
        convert.assert_not_called()                                         # unreadable: no conversion each time

    def test_gcm_siv_entries_wait_while_the_keys_folder_is_not_synced(self):
        self.siv_entry(S, "allergy", "Haselnüsse")
        with mock.patch.object(preferences, "_sync_key_dirs", return_value=preferences.FAILED), \
                mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # read as they are
            preferences.owned(S)
        self.assertEqual([c[0][0][:40] for c in said.call_args_list], ["GCM-SIV preferences entries wait until t"])   # once
        self.assertTrue(db.one("SELECT value FROM preferences")["value"].startswith("v2s:"))   # not converted yet
        self.assertFalse(preferences._state["siv"])
        preferences.owned(S)                                                # synced now: converted
        self.assertTrue(db.one("SELECT value FROM preferences")["value"].startswith("v2g:"))

    def test_gcm_siv_entries_on_a_system_without_gcm_siv_are_reported(self):
        from cryptography.exceptions import UnsupportedAlgorithm
        from cryptography.hazmat.primitives.ciphers import aead
        self.siv_entry(S, "allergy", "Haselnüsse")                         # from a test version …
        with mock.patch.object(aead, "AESGCMSIV", side_effect=UnsupportedAlgorithm("no")), \
                mock.patch("builtins.print"):                               # … restored on a system without it
            self.assertRaises(ValueError, preferences.planning_entries)    # an allergy not readable: no plan (Codex 1)
        self.assertTrue(preferences._state["siv"])                          # nothing to do here: not tried again

    def test_failed_commit_leaves_no_open_transaction(self):
        import sqlite3
        real = db.con()

        class Failing:
            def __init__(self, rolled_back):
                self.rolled_back = rolled_back

            @property
            def in_transaction(self):
                return real.in_transaction

            def execute(self, sql, *a):
                if sql == "COMMIT":
                    if self.rolled_back:                                    # SQLite rolled back on its own
                        real.execute("ROLLBACK")
                    raise sqlite3.OperationalError("disk I/O error")
                return real.execute(sql, *a)
        for rolled_back in (False, True):
            with self.subTest(rolled_back=rolled_back), mock.patch.object(db, "con", return_value=Failing(rolled_back)), \
                    self.assertRaisesRegex(sqlite3.OperationalError, "disk I/O"):
                with db.transaction():
                    db.run("INSERT INTO preferences (who, kind, value, ts) VALUES ('x', 'allergy', 'v', 1.0)")
            self.assertFalse(real.in_transaction)
            self.assertIsNone(db.one("SELECT 1 FROM preferences WHERE who='x'"))
        with db.transaction():                                              # the next one works
            db.run("INSERT INTO preferences (who, kind, value, ts) VALUES ('x', 'allergy', 'v', 1.0)")
        self.assertIsNotNone(db.one("SELECT 1 FROM preferences WHERE who='x'"))

    def test_gcm_where_gcm_siv_is_missing_in_the_library(self):
        import builtins
        real = builtins.__import__

        def without_siv(name, *a, **kw):
            fromlist = kw.get("fromlist") or (a[2] if len(a) > 2 else ())
            if name.endswith("ciphers.aead") and "AESGCMSIV" in (fromlist or ()):
                raise ImportError("cannot import name 'AESGCMSIV'")          # cryptography before 42
            return real(name, *a, **kw)
        with mock.patch.object(builtins, "__import__", side_effect=without_siv):
            self.assertEqual(list(preferences._ciphers(bytes(32))), [preferences._GCM])

    def test_changed_or_moved_entries_are_refused(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        row = db.one("SELECT id, value FROM preferences")
        for name, sql, args in (
                ("moved to another person", "UPDATE preferences SET who=? WHERE id=?", (W, row["id"])),
                ("other kind", "UPDATE preferences SET who=?, kind='dislike' WHERE id=?", (S, row["id"])),
                ("changed ciphertext", "UPDATE preferences SET kind='allergy', value=? WHERE id=?",
                 (row["value"][:-6] + ("AAAAAA" if row["value"][-6:] != "AAAAAA" else "BBBBBB"), row["id"])),
                ("unknown form", "UPDATE preferences SET value='v9x:AAAA' WHERE id=?", (row["id"],)),
                ("not base64", "UPDATE preferences SET value='v2g:***' WHERE id=?", (row["id"],))):
            with self.subTest(name):
                db.run(sql, *args)
                self.assertEqual(preferences.owned(S), [])
                self.assertEqual(preferences.owned(W), [])
                if name == "other kind":           # a dislike that cannot be read: only left out
                    with mock.patch("builtins.print") as said:
                        self.assertEqual(preferences.planning_entries(), [])
                    self.assertIn("put the key file back, or remove the entries", str(said.call_args))      # both ways out
                else:                              # an allergy: planning stops (fail safe, Codex 1)
                    self.assertRaises(ValueError, preferences.planning_entries)

    def test_broken_key_is_refused(self):
        with open(preferences.KEY, "wb") as f:
            f.write(b"short")
        with self.assertRaises(ValueError):
            preferences.enter(S, "allergy", "Haselnüsse")

    def test_key_created_by_another_process(self):
        real = os.link

        def raced(src, dst):
            with open(dst, "wb") as f:
                f.write(b"k" * 32)
            return real(src, dst)
        with mock.patch.object(preferences.os, "link", side_effect=raced):
            preferences.enter(S, "allergy", "Haselnüsse")
        with open(preferences.KEY, "rb") as f:
            self.assertEqual(f.read(), b"k" * 32)
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # written with the winning key
        self.assertEqual(os.listdir(os.path.dirname(preferences.KEY)).count(os.path.basename(preferences.KEY)), 1)
        self.assertFalse([n for n in os.listdir(os.path.dirname(preferences.KEY)) if n.endswith(".tmp")])

    def test_key_is_complete_or_not_there(self):
        with mock.patch.object(preferences.os, "fsync", side_effect=OSError("disk full")), self.assertRaises(OSError):
            preferences.enter(S, "allergy", "Haselnüsse")
        self.assertFalse(os.path.exists(preferences.KEY))                   # no empty key left behind
        self.assertFalse([n for n in os.listdir(os.path.dirname(preferences.KEY)) if n.endswith(".tmp")])
        preferences.enter(S, "allergy", "Haselnüsse")
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])

    def test_key_on_storage_without_hard_links(self):
        with mock.patch.object(preferences.os, "link", side_effect=PermissionError("no hard links")):
            preferences.enter(S, "allergy", "Haselnüsse")
        with open(preferences.KEY, "rb") as f:
            self.assertEqual(len(f.read()), 32)
        self.assertFalse([n for n in os.listdir(os.path.dirname(preferences.KEY)) if n.endswith(".tmp")])
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])

    def test_without_hard_links_another_process_was_faster(self):
        real, done = os.fsync, []

        def theirs_meanwhile(fd):                                           # while this one writes its own key
            if not done:                                                    # once: a later fsync restores nothing
                done.append(1)
                with open(preferences.KEY, "wb") as f:
                    f.write(b"k" * 32)
            return real(fd)
        with mock.patch.object(preferences.os, "fsync", side_effect=theirs_meanwhile), \
                mock.patch.object(preferences.os, "link", side_effect=PermissionError("no hard links")) as link:
            preferences.enter(S, "allergy", "Haselnüsse")
        link.assert_not_called()                                            # found under the lock: not replaced
        with open(preferences.KEY, "rb") as f:
            self.assertEqual(f.read(), b"k" * 32)
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # saved with the winning key

    def test_old_key_not_readable_right_now_is_tried_again(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        real = pathlib.Path.read_bytes

        def locked(path):
            if str(path) == preferences.KEY_OLD:
                raise PermissionError("locked")
            return real(path)
        with mock.patch.object(pathlib.Path, "read_bytes", locked), mock.patch("builtins.print") as said:
            preferences.enter(W, "allergy", "Sellerie")
            self.assertEqual(preferences.owned(S), [])                      # not converted yet, new entries work
            self.assertEqual([e["value"] for e in preferences.owned(W)], ["Sellerie"])
        self.assertIn("tried again later", told(said))
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # readable again: converted now

    def test_without_hard_links_a_failed_key_is_never_under_its_name(self):
        with mock.patch.object(preferences.os, "link", side_effect=PermissionError("no hard links")), \
                mock.patch.object(preferences.os, "fsync", side_effect=OSError("disk full")), self.assertRaises(OSError):
            preferences.enter(S, "allergy", "Haselnüsse")
        self.assertFalse(os.path.exists(preferences.KEY))
        self.assertFalse([n for n in os.listdir(os.path.dirname(preferences.KEY)) if n.endswith(".tmp")])

    def test_without_hard_links_a_published_key_is_never_replaced(self):
        locked = []

        class Fcntl:
            LOCK_EX = 2

            @staticmethod
            def flock(fd, op):
                locked.append(op)
                with open(preferences.KEY, "wb") as f:                     # another process published its key first
                    f.write(b"k" * 32)
        for name, fake in (("posix", Fcntl), ("windows", None)):
            with self.subTest(name):
                if os.path.exists(preferences.KEY):
                    os.unlink(preferences.KEY)

                def theirs_first(src, dst, fake=fake):
                    if fake is None:
                        with open(dst, "wb") as f:
                            f.write(b"k" * 32)
                    raise PermissionError("no hard links")
                def rename_like_windows(src, dst, real=os.rename):
                    if os.path.exists(dst):
                        raise FileExistsError(dst)                          # Windows never replaces in a rename
                    return real(src, dst)
                rename = rename_like_windows if fake is None else os.rename
                with mock.patch.object(preferences, "fcntl", fake), mock.patch.object(preferences, "_sync_dir"), \
                        mock.patch.object(preferences.os, "link", side_effect=theirs_first), \
                        mock.patch.object(preferences.os, "rename", side_effect=rename):
                    self.assertEqual(preferences._key(), b"k" * 32)               # theirs, not replaced
                self.assertFalse([n for n in os.listdir(os.path.dirname(preferences.KEY)) if n.endswith(".tmp")])
        self.assertEqual(locked, [2])

    def test_without_hard_links_under_the_lock(self):
        class Fcntl:
            LOCK_EX = 2

            @staticmethod
            def flock(fd, op):
                pass
        with mock.patch.object(preferences, "fcntl", Fcntl), mock.patch.object(preferences, "_sync_dir"), \
                mock.patch.object(preferences.os, "link", side_effect=PermissionError("no hard links")):
            self.assertEqual(len(preferences._key()), 32)

    def test_folder_is_synced_before_anything_depends_on_the_key(self):
        with mock.patch.object(preferences, "_sync_key_dirs", return_value=preferences.SYNCED) as sync:
            preferences.owned(S)
            preferences.owned(S)                                            # once per start, not per request
        sync.assert_called_once_with()

    def test_until_the_folder_is_synced_reading_works_and_writing_waits(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        with mock.patch.object(preferences, "_sync_key_dirs", return_value=preferences.FAILED) as sync, \
                mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # read with the old key
            self.assertEqual([e[0] for e in preferences.planning_entries()], [S])
            with self.assertRaisesRegex(OSError, "not safely on disk"):
                preferences.enter(W, "allergy", "Sellerie")                 # nothing new with an unsaved key
        self.assertGreaterEqual(sync.call_count, 3)                         # tried again every time
        self.assertIn("tried again later", said.call_args_list[0][0][0])
        self.assertFalse(db.one("SELECT value FROM preferences")["value"].startswith("v2"))    # not converted yet
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertTrue(db.one("SELECT value FROM preferences")["value"].startswith("v2"))     # now it is
        preferences.enter(W, "allergy", "Sellerie")
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Sellerie"])

    def test_without_old_entries_the_sync_is_tried_again_too(self):
        with mock.patch.object(preferences, "_sync_key_dirs", return_value=preferences.FAILED), self.assertRaises(OSError):
            preferences.enter(S, "allergy", "Haselnüsse")
        self.assertTrue(preferences._state["moved"])                        # nothing to convert …
        with mock.patch.object(preferences, "_sync_key_dirs", return_value=preferences.SYNCED) as sync:
            preferences.enter(S, "allergy", "Haselnüsse")                   # … and still tried again
            preferences.enter(S, "allergy", "Sellerie")
        sync.assert_called_once()
        self.assertEqual(sorted(e["value"] for e in preferences.owned(S)), ["Haselnüsse", "Sellerie"])

    def test_storage_that_cannot_sync_folders(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        with mock.patch.object(preferences, "_sync_dir", return_value=preferences.IMPOSSIBLE), \
                mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # read with the old key
            preferences.enter(W, "allergy", "Sellerie")                     # new entries work
            preferences.owned(S)
        self.assertEqual(sum("GCM-SIV" not in c[0][0] for c in said.call_args_list), 1)   # told once, not on every request
        self.assertFalse(db.one("SELECT value FROM preferences WHERE who=?", S)["value"].startswith("v2"))
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Sellerie"])

    def test_without_working_file_locks_no_key_is_published(self):
        class Fcntl:
            LOCK_EX = 2

            @staticmethod
            def flock(fd, op):
                raise OSError(37, "No locks available")                     # NFS without a lock manager
        real = os.open

        def no_lock_file(path, *a, **kw):
            if str(path).endswith(".lock"):
                raise PermissionError("stale lock file of another user")
            return real(path, *a, **kw)
        for case, patch in (("flock fails", contextlib.nullcontext()),
                            ("lock file not writable", mock.patch.object(preferences.os, "open", no_lock_file))):
            with self.subTest(case), mock.patch.object(preferences, "fcntl", Fcntl), patch, \
                    mock.patch.object(preferences.os, "link") as link, mock.patch.object(preferences.os, "rename") as rename, \
                    self.assertRaisesRegex(OSError, "cannot be created safely"):
                preferences._key()
            link.assert_not_called()                                        # no process publishes without a lock
            rename.assert_not_called()
            self.assertFalse(os.path.exists(preferences.KEY))
            self.assertFalse([n for n in os.listdir(os.path.dirname(preferences.KEY)) if n.endswith(".tmp")])

    def test_sync_dir(self):
        import errno

        class Fcntl:
            LOCK_EX = 2
        with mock.patch.object(preferences, "fcntl", None), mock.patch.object(preferences.os, "open") as opened:
            self.assertEqual(preferences._sync_dir("/data"), preferences.SYNCED)    # Windows: needs none
        opened.assert_not_called()
        for error, durable in ((None, preferences.SYNCED), (OSError(errno.EINVAL, "not supported"), preferences.IMPOSSIBLE),
                               (OSError(errno.EIO, "I/O error"), preferences.FAILED)):
            with self.subTest(error=error), mock.patch.object(preferences, "fcntl", Fcntl), \
                    mock.patch.object(preferences.os, "open", return_value=7) as opened, \
                    mock.patch.object(preferences.os, "fsync", side_effect=error) as synced, \
                    mock.patch.object(preferences.os, "close") as closed:
                self.assertEqual(preferences._sync_dir("/data"), durable)
            opened.assert_called_once_with("/data", os.O_RDONLY)
            synced.assert_called_once_with(7)
            closed.assert_called_once_with(7)
        for error, durable in ((PermissionError("mode 0300"), preferences.IMPOSSIBLE),
                               (OSError(errno.EIO, "I/O error"), preferences.FAILED)):
            with self.subTest(open_error=error), mock.patch.object(preferences, "fcntl", Fcntl), \
                    mock.patch.object(preferences.os, "open", side_effect=error), \
                    mock.patch.object(preferences.os, "close") as closed:
                self.assertEqual(preferences._sync_dir("/data"), durable)   # unreadable: cannot be done here
            closed.assert_not_called()

    def test_a_new_key_is_synced_again(self):
        with mock.patch.object(preferences, "_sync_key_dirs", return_value=preferences.SYNCED) as sync:
            preferences.owned(S)
            os.unlink(preferences.KEY)                                      # gone while the app runs
            preferences.owned(S)
            preferences.owned(S)
        self.assertEqual(sync.call_count, 2)                                # once per key

    def test_conversion_that_cannot_be_written_is_tried_again(self):
        import sqlite3
        self.old_entry(S, "allergy", "Haselnüsse")
        real = db.run

        def locked(sql, *a):
            if sql.startswith("UPDATE preferences SET value"):
                raise sqlite3.OperationalError("database is locked")
            return real(sql, *a)
        with mock.patch.object(db, "run", side_effect=locked), mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # read with the kept key
            self.assertEqual([e[0] for e in preferences.planning_entries()], [S])          # no allergy goes missing
            preferences.enter(W, "allergy", "Sellerie")                     # new entries still work
        self.assertIn("tried again later", said.call_args_list[0][0][0])
        self.assertTrue(os.path.exists(preferences.KEY_OLD))                # the old key stays until it is done
        self.assertFalse(db.one("SELECT value FROM preferences WHERE who=?", S)["value"].startswith("v2"))
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # converted on a later call
        self.assertTrue(db.one("SELECT value FROM preferences WHERE who=?", S)["value"].startswith("v2"))
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Sellerie"])
        self.assertFalse(os.path.exists(preferences.KEY_OLD))

    def test_entry_unreadable_with_the_kept_key(self):
        from cryptography.fernet import Fernet
        ciphers = dict(preferences._ciphers(bytes(32)), fernet=Fernet(Fernet.generate_key()))
        with self.assertRaisesRegex(ValueError, "not readable"):
            preferences._decrypt(ciphers, S, "allergy", "gAAAAAbroken")

    def test_planning_without_entries_touches_no_key(self):
        self.assertEqual(preferences.planning_entries(), [])
        self.assertFalse(os.path.exists(preferences.KEY))

    def test_unreadable_old_key_is_skipped(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        with open(preferences.KEY_OLD, "wb") as f:
            f.write(b"broken")
        with mock.patch("builtins.print") as said:
            preferences.enter(W, "allergy", "Sellerie")
        self.assertIn("damaged", told(said))
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Sellerie"])
        self.assertRaises(ValueError, preferences.planning_entries)          # S's allergy not readable: no plan

    def test_old_entries_are_moved_once(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        self.old_entry(W, "dislike", "Koriander")
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?, 'dislike', 'broken', 1.0)", B)
        with open(preferences.KEY_OLD, "rb") as f:
            old_key = f.read()
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertEqual(sorted(e[0] for e in preferences.planning_entries()), sorted([S, W]))
        values = [r["value"] for r in db.rows("SELECT value FROM preferences ORDER BY id")]
        self.assertTrue(all(v.startswith(("v2s:", "v2g:")) for v in values[:2]))
        self.assertEqual(values[2], "broken")                                 # unreadable before: left as it is
        self.assertFalse(os.path.exists(preferences.KEY_OLD))
        with open(preferences.KEY_OLD + ".old", "rb") as f:
            self.assertEqual(f.read(), old_key)                               # kept, not deleted

    def test_planning_first_after_the_update(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        self.assertEqual(preferences.planning_entries(), [(S, "allergy", preferences._stem("Haselnüsse"))])

    def test_restored_old_database_uses_the_kept_key(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        preferences.owned(S)                                                  # converted, key kept as .old
        self.old_entry_with(preferences.KEY_OLD + ".old", W, "dislike", "Koriander")    # an old backup restored
        preferences._state["moved"] = False                                   # as after the restart
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Koriander"])
        self.assertTrue(os.path.exists(preferences.KEY_OLD + ".old"))        # kept again
        self.assertFalse(os.path.exists(preferences.KEY_OLD))

    def test_a_second_upgrade_keeps_every_old_key(self):
        self.old_entry(S, "allergy", "Haselnüsse")                            # key A
        preferences.owned(S)                                                  # converted, A kept as .old
        with open(preferences.KEY_OLD + ".old", "rb") as f:
            a = f.read()
        self.old_entry(W, "dislike", "Koriander")                             # downgrade: the old version made key B
        with open(preferences.KEY_OLD, "rb") as f:
            b = f.read()
        preferences._state["moved"] = False                                   # second upgrade
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Koriander"])
        self.assertFalse(os.path.exists(preferences.KEY_OLD))
        with open(preferences.KEY_OLD + ".old", "rb") as f:
            self.assertEqual(f.read(), a)                                     # A not replaced
        with open(preferences.KEY_OLD + ".old.1", "rb") as f:
            self.assertEqual(f.read(), b)                                     # B kept next to it
        self.old_entry_with(preferences.KEY_OLD + ".old", S, "dislike", "Sellerie")      # backups with A …
        self.old_entry_with(preferences.KEY_OLD + ".old.1", S, "like", "Pilze")          # … and with B restored
        preferences._state["moved"] = False
        self.assertEqual(sorted(e["value"] for e in preferences.owned(S)), ["Haselnüsse", "Pilze", "Sellerie"])
        self.assertEqual(sorted(os.path.basename(n) for n in preferences._kept_keys() if os.path.exists(n)),
                         ["preferences.key.old", "preferences.key.old.1"])

    def test_the_same_old_key_again_is_kept_once(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        preferences.owned(S)
        shutil.copyfile(preferences.KEY_OLD + ".old", preferences.KEY_OLD)     # the same key back (restored)
        preferences._state["moved"] = False
        preferences.owned(S)
        self.assertFalse(os.path.exists(preferences.KEY_OLD))
        self.assertFalse(os.path.exists(preferences.KEY_OLD + ".old.1"))     # no second copy of the same key

    def test_kept_keys_in_their_order(self):
        for n in (".old.10", ".old.2", ".old.x"):
            open(preferences.KEY_OLD + n, "wb").close()
        self.assertEqual([os.path.basename(n) for n in preferences._kept_keys()],
                         ["preferences.key.old", "preferences.key.old.2", "preferences.key.old.10"])
        self.assertEqual(os.path.basename(preferences._free_kept_name(b"new")), "preferences.key.old.11")

    def test_a_damaged_kept_key_does_not_stop_the_others(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        with open(preferences.KEY_OLD + ".old", "wb") as f:
            f.write(b"broken")
        with mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertIn("damaged", said.call_args_list[0][0][0])
        with open(preferences.KEY_OLD + ".old", "rb") as f:
            self.assertEqual(f.read(), b"broken")                             # not replaced either
        self.assertTrue(os.path.exists(preferences.KEY_OLD + ".old.1"))

    def test_an_unreadable_kept_key_hides_no_entry_of_a_readable_one(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        with open(preferences.KEY_OLD + ".old", "wb") as f:
            f.write(b"another kept key")
        real = pathlib.Path.read_bytes

        def not_now(path):
            if str(path).endswith(".old"):
                raise PermissionError("not readable right now")
            return real(path)
        with mock.patch.object(pathlib.Path, "read_bytes", not_now), mock.patch("builtins.print"):
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
            self.assertEqual([e[0] for e in preferences.planning_entries()], [S])
        self.assertFalse(db.one("SELECT value FROM preferences")["value"].startswith("v2"))    # waits for that key
        self.assertTrue(os.path.exists(preferences.KEY_OLD))

    def test_no_kept_key_and_a_folder_that_cannot_be_listed(self):
        with mock.patch.object(preferences.os, "listdir", side_effect=PermissionError("not readable")),                 mock.patch("builtins.print"):
            self.assertFalse(preferences._move({}))                          # tried again later

    def test_kept_keys_that_cannot_be_listed_are_waited_for(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        with mock.patch.object(preferences.os, "listdir", side_effect=PermissionError("not readable")), \
                mock.patch("builtins.print") as said:
            preferences.owned(S)
            self.assertEqual([e[0] for e in preferences.planning_entries()], [S])   # still read by its known name
        self.assertIn("cannot be listed", said.call_args_list[0][0][0])
        self.assertTrue(os.path.exists(preferences.KEY_OLD))                 # nothing deleted, nothing renamed
        self.assertFalse(db.one("SELECT value FROM preferences")["value"].startswith("v2"))
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # tried again: converted

    def test_a_name_taken_meanwhile_by_another_key_is_left_alone(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        with mock.patch.object(preferences, "_free_kept_name", return_value=preferences.KEY_OLD + ".old"):
            with open(preferences.KEY_OLD + ".old", "wb") as f:
                f.write(b"a different key")
            with mock.patch("builtins.print") as said:
                preferences.owned(S)
        self.assertIn("could not be renamed", told(said))
        self.assertTrue(os.path.exists(preferences.KEY_OLD))                 # not deleted
        with open(preferences.KEY_OLD + ".old", "rb") as f:
            self.assertEqual(f.read(), b"a different key")                    # not replaced

    def test_keeping_the_old_key_never_replaces_a_file(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        target = preferences.KEY_OLD + ".old"

        real = os.link

        def taken_meanwhile(src, dst):
            if dst != target:
                return real(src, dst)                                         # the new key: as always
            with open(dst, "wb") as f:
                f.write(b"another kept key")
            raise FileExistsError(dst)
        with mock.patch.object(preferences.os, "link", side_effect=taken_meanwhile), mock.patch("builtins.print") as said:
            preferences.owned(S)
        self.assertIn("could not be renamed", told(said))
        self.assertTrue(os.path.exists(preferences.KEY_OLD))
        with open(target, "rb") as f:
            self.assertEqual(f.read(), b"another kept key")                   # not replaced

    def test_keeping_the_old_key_without_hard_links(self):
        for locked, kept in ((True, True), (False, False)):
            with self.subTest(locked=locked):
                for n in (preferences.KEY_OLD + ".old", preferences.KEY):
                    with contextlib.suppress(FileNotFoundError):
                        os.unlink(n)
                preferences._state.update(moved=False, durable=None)
                self.old_entry(S, "allergy", "Haselnüsse")

                @contextlib.contextmanager
                def lock(locked=locked):
                    yield locked
                with mock.patch.object(preferences.os, "link", side_effect=PermissionError("no hard links")), \
                        mock.patch.object(preferences, "_publish", side_effect=lambda tmp: os.rename(tmp, preferences.KEY)), \
                        mock.patch.object(preferences, "_file_lock", lock), mock.patch("builtins.print"):
                    preferences.owned(S)
                self.assertEqual(os.path.exists(preferences.KEY_OLD + ".old"), kept)     # rename only under the lock
                self.assertEqual(os.path.exists(preferences.KEY_OLD), not kept)
                db.run("DELETE FROM preferences")

    def test_old_entries_readable_with_a_broken_new_key(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        with open(preferences.KEY, "wb") as f:
            f.write(b"short")                                                 # the new key is damaged
        with mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
            self.assertEqual([e[0] for e in preferences.planning_entries()], [S])   # still kept out of the plan
            with self.assertRaisesRegex(ValueError, "broken"):
                preferences.enter(W, "allergy", "Sellerie")                   # nothing new is saved
        self.assertEqual(sum("not usable" in c[0][0] for c in said.call_args_list), 1)    # told once
        self.assertTrue(os.path.exists(preferences.KEY_OLD))                 # nothing converted or moved
        os.unlink(preferences.KEY)                                            # repaired: works again
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertFalse(preferences._state["key_told"])

    def test_nothing_is_entered_while_the_key_cannot_be_read(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        gone = ({preferences._NOT_ON_DISK: OSError("not readable right now")}, [])     # the list would look empty
        with mock.patch.object(preferences, "_snapshot", return_value=gone):
            self.assertRaises(OSError, preferences.enter, S, "allergy", "Haselnüsse")
        self.assertEqual(db.one("SELECT COUNT(*) AS n FROM preferences")["n"], 1)       # never twice
        self.assertEqual(preferences.enter(S, "allergy", "haselnüsse"), db.one("SELECT id FROM preferences")["id"])

    def test_an_entry_is_never_in_both_lists(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        real, reads = preferences._snapshot, []

        def counted(*a):
            reads.append(a)
            return real(*a)
        with mock.patch.object(preferences, "_snapshot", side_effect=counted):
            listed = preferences.listing(S)
        self.assertEqual(len(reads), 1)                                      # both lists from one read
        self.assertEqual(([e["value"] for e in listed["owned"]], listed["unreadable"]), (["Haselnüsse"], []))

    def test_a_database_without_its_key_saves_nothing_new(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        os.unlink(preferences.KEY)                                           # the database put back without its key
        with mock.patch.dict(preferences._state, {"moved": False, "durable": None, "key_told": False}), \
                mock.patch("builtins.print") as said:
            self.assertRaises(OSError, preferences.enter, W, "allergy", "Sellerie")
            self.assertEqual(preferences.owned(S), [])                       # not readable without it
        self.assertIn("preferences.key2 is missing, but 1 entries need it", told(said))
        self.assertFalse(os.path.exists(preferences.KEY))                    # no new key that would split them
        lost = preferences.listing(S)["unreadable"]                         # shown without text, to be removed
        self.assertEqual(lost, [{"id": db.one("SELECT id FROM preferences")["id"], "kind": "allergy"}])
        self.assertEqual(preferences.listing(W), {"owned": [], "unreadable": []})
        preferences.delete(S, lost[0]["id"], unreadable=True)                 # deleting still works …
        preferences.enter(W, "allergy", "Sellerie")                          # … and then a new key is made
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Sellerie"])

    def test_the_not_readable_remove_keeps_an_entry_that_is_readable_again(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        vid = db.one("SELECT id FROM preferences")["id"]
        os.rename(preferences.KEY, preferences.KEY + ".away")               # key gone for a while: listed as not readable
        with mock.patch.dict(preferences._state, {"moved": False, "durable": None, "key_told": False}),                 mock.patch("builtins.print"):
            self.assertEqual(preferences.listing(S)["unreadable"], [{"id": vid, "kind": "allergy"}])
        os.rename(preferences.KEY + ".away", preferences.KEY)               # back before the owner clicks Remove
        with mock.patch.dict(preferences._state, {"moved": False, "durable": None, "key_told": False}):
            preferences.delete(S, vid, unreadable=True)
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])     # kept, shown again
            preferences.delete(W, vid)                                       # never someone else's
            self.assertEqual(len(preferences.owned(S)), 1)
            preferences.delete(S, vid)                                       # the normal Remove deletes it
            self.assertEqual(preferences.owned(S), [])

    def test_the_not_readable_remove_deletes_only_the_row_it_checked(self):
        preferences.enter(S, "allergy", "Haselnüsse")
        row = db.one("SELECT * FROM preferences")
        checked = dict(row, value="an older ciphertext")                     # saved again after the check
        with mock.patch.object(preferences, "_snapshot", return_value=(None, [checked])), \
                mock.patch.object(preferences, "_entries", return_value=[]):
            preferences.delete(S, row["id"], unreadable=True)
            self.assertEqual(db.one("SELECT COUNT(*) n FROM preferences")["n"], 1)      # kept: not the row it checked
        with mock.patch.object(preferences, "_snapshot", return_value=(None, [])):
            preferences.delete(S, row["id"], unreadable=True)                # gone meanwhile: nothing to do
        with mock.patch.object(preferences, "_snapshot", return_value=(None, [row])), \
                mock.patch.object(preferences, "_entries", return_value=[]):
            preferences.delete(S, row["id"], unreadable=True)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM preferences")["n"], 0)          # the checked row: deleted

    def test_a_broken_new_key_without_old_keys(self):
        with open(preferences.KEY, "wb") as f:
            f.write(b"short")
        with mock.patch("builtins.print"):
            self.assertEqual(preferences.owned(S), [])
            self.assertEqual(preferences._cipher(), {preferences._NOT_ON_DISK: mock.ANY})

    def test_only_names_the_app_writes_count_as_kept_keys(self):
        for n in (".old.2", ".old.²", ".old.٣"):                   # 2, superscript two, Arabic-Indic three
            open(preferences.KEY_OLD + n, "wb").close()
        self.assertEqual([os.path.basename(n) for n in preferences._kept_keys()],
                         ["preferences.key.old", "preferences.key.old.2"])

    def test_a_listed_key_that_cannot_be_read_keeps_converting_pending(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        preferences.owned(S)                                                  # converted, the key kept as .old
        self.old_entry_with(preferences.KEY_OLD + ".old", W, "dislike", "Koriander")    # a backup restored
        preferences._state["moved"] = False
        real = pathlib.Path.read_bytes

        def io_error(path):
            if str(path).endswith(".old"):
                raise OSError(5, "I/O error")                                 # listed, but not readable right now
            return real(path)
        with mock.patch.object(pathlib.Path, "read_bytes", io_error), mock.patch("builtins.print") as said:
            preferences.owned(W)
        self.assertIn("cannot be read", said.call_args_list[0][0][0])
        self.assertFalse(preferences._state["moved"])                         # not done: tried again
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Koriander"])     # storage back: converted
        self.assertTrue(all(r["value"].startswith(("v2s:", "v2g:")) for r in db.rows("SELECT value FROM preferences")))

    def test_nothing_is_entered_while_an_old_entry_cannot_be_checked(self):
        preferences._key()                                                    # the new key works
        self.old_entry(S, "allergy", "Haselnüsse")
        real = pathlib.Path.read_bytes

        def io_error(path):
            if str(path) == preferences.KEY_OLD:
                raise OSError(5, "I/O error")                                 # the old key: not readable right now
            return real(path)
        with mock.patch.object(pathlib.Path, "read_bytes", io_error), mock.patch("builtins.print"):
            self.assertRaises(OSError, preferences.enter, S, "allergy", "Haselnüsse")
            preferences.enter(S, "dislike", "Koriander")                      # another list: nothing to compare with
        self.assertEqual(db.one("SELECT COUNT(*) n FROM preferences WHERE kind='allergy'")["n"], 1)    # never twice
        new = preferences._encrypt(preferences._ciphers(preferences._key()), S, "allergy", "Erdnüsse")
        known = db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,?)", S, "allergy", new, 0)
        with mock.patch.object(pathlib.Path, "read_bytes", io_error), mock.patch("builtins.print"):
            self.assertEqual(preferences.enter(S, "allergy", "erdnüsse"), known)   # a readable one: found all the same
        self.assertEqual([e["value"] for e in preferences.owned(S) if e["kind"] == "allergy"], ["Haselnüsse", "Erdnüsse"])

    def test_a_damaged_old_entry_blocks_nothing_while_converting_waits(self):
        preferences._key()
        self.old_entry(S, "allergy", "Haselnüsse")
        db.run("UPDATE preferences SET value='gAAAAAdamaged'")              # no key opens it, for good
        with mock.patch.object(preferences, "_sync_key_dirs", return_value=preferences.IMPOSSIBLE), \
                mock.patch("builtins.print"):
            preferences.enter(S, "allergy", "Erdnüsse")                       # converting deferred, every key read
        self.assertEqual(sorted(e["value"] for e in preferences.owned(S)), ["Erdnüsse"])

    def test_keys_and_rows_are_read_together(self):
        import threading
        preferences.enter(S, "allergy", "Haselnüsse")
        real, free = db.rows, []

        def try_lock():
            got = preferences._moved.acquire(blocking=False)
            if got:
                preferences._moved.release()                                # never kept
            free.append(got)

        def rows(sql, *a):                                                  # can a conversion run right now?
            if "value FROM preferences" in sql or "SELECT * FROM preferences" in sql:   # the entries themselves
                t = threading.Thread(target=try_lock)
                t.start()
                t.join(5)
            return real(sql, *a)
        with mock.patch.object(db, "rows", side_effect=rows):
            preferences.owned(S)
            preferences.planning_entries()
        self.assertEqual(free, [False, False])                              # no: not between keys and rows

    def test_a_passing_link_error_never_leads_to_a_rename(self):
        eio = OSError(errno.EIO, "I/O error")                                 # another process may be linking now
        with mock.patch.object(preferences.os, "link", side_effect=eio), \
                mock.patch.object(preferences.os, "rename") as rename, self.assertRaises(OSError):
            preferences._key()
        rename.assert_not_called()
        self.assertFalse(os.path.exists(preferences.KEY))
        self.assertTrue(preferences._no_hard_links(PermissionError("AppArmor")))
        self.assertTrue(preferences._no_hard_links(OSError(errno.EOPNOTSUPP, "not supported")))
        self.assertFalse(preferences._no_hard_links(eio))

    def test_keeping_the_old_key_after_a_passing_link_error(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        preferences._key()
        real = os.link

        def eio_for_the_old_key(src, dst):
            if src == preferences.KEY_OLD:
                raise OSError(errno.EIO, "I/O error")
            return real(src, dst)
        with mock.patch.object(preferences.os, "link", side_effect=eio_for_the_old_key), \
                mock.patch.object(preferences.os, "rename") as rename, mock.patch("builtins.print") as said:
            preferences.owned(S)
        rename.assert_not_called()
        self.assertIn("could not be renamed", told(said))
        self.assertTrue(os.path.exists(preferences.KEY_OLD))

    def test_a_kept_key_link_to_nowhere_keeps_converting_pending(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        kept = preferences.KEY_OLD + ".old"
        real_lexists, real_read = os.path.lexists, pathlib.Path.read_bytes

        def link_to_nowhere(path):
            return True if path == kept else real_lexists(path)

        def unreadable(path):
            if str(path) == kept:
                raise FileNotFoundError(kept)                                 # the target is not there right now
            return real_read(path)
        with mock.patch.object(preferences.os.path, "lexists", link_to_nowhere), \
                mock.patch.object(pathlib.Path, "read_bytes", unreadable), mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # the other key reads it
        self.assertIn("cannot be read", said.call_args_list[0][0][0])
        self.assertFalse(preferences._state["moved"])                         # tried again later
        self.assertTrue(os.path.exists(preferences.KEY_OLD))                 # left in place, nothing replaced
        self.assertFalse(os.path.exists(kept))

    def test_old_database_put_back_while_running_is_converted_too(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        preferences.owned(S)                                                  # converted, the key kept as .old
        self.assertTrue(preferences._state["moved"])
        self.old_entry_with(preferences.KEY_OLD + ".old", W, "dislike", "Koriander")    # put back, no restart
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Koriander"])
        self.assertEqual([e[0] for e in preferences.planning_entries()].count(W), 1)
        self.assertTrue(all(r["value"].startswith(("v2s:", "v2g:")) for r in db.rows("SELECT value FROM preferences")))
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?, 'dislike', 'broken', 1.0)", W)
        with mock.patch("builtins.print"):
            self.assertEqual([e["value"] for e in preferences.owned(W)], ["Koriander"])   # unreadable: left out
        with mock.patch.object(preferences, "_move", wraps=preferences._move) as move, mock.patch("builtins.print"):
            preferences.owned(W)
            preferences.planning_entries()
        move.assert_not_called()                                              # no conversion for what none reads

    def test_a_key_put_back_while_running_reads_its_entries(self):
        from cryptography.fernet import Fernet
        self.old_entry(S, "allergy", "Haselnüsse")
        preferences.owned(S)                                                  # converted, the key kept as .old
        lost = Fernet.generate_key()                                          # a key that is not kept here
        db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?, 'dislike', ?, 1.0)",
               W, Fernet(lost).encrypt("Koriander".encode()).decode())
        with mock.patch("builtins.print"):
            self.assertEqual(preferences.owned(W), [])                        # not readable yet
        with open(preferences.KEY_OLD + ".old.1", "wb") as f:
            f.write(lost)                                                     # put back – whatever its time stamp
        os.utime(preferences.KEY_OLD + ".old.1", (1, 1))
        self.assertEqual([e["value"] for e in preferences.owned(W)], ["Koriander"])
        self.assertTrue(all(r["value"].startswith(("v2s:", "v2g:")) for r in db.rows("SELECT value FROM preferences")))

    def test_a_kept_name_that_is_a_link_keeps_the_old_key(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        kept = preferences.KEY_OLD + ".old"
        shutil.copyfile(preferences.KEY_OLD, kept)
        with mock.patch.object(preferences.os.path, "islink", lambda p: p == kept), mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        self.assertIn("could not be renamed", told(said))
        self.assertTrue(os.path.exists(preferences.KEY_OLD))                 # the only real copy stays

    def test_an_interrupted_move_is_finished_on_the_next_start(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        kept = preferences.KEY_OLD + ".old"
        os.link(preferences.KEY_OLD, kept)                                    # linked, but not yet removed
        with mock.patch.object(preferences, "_sync_key_dirs", return_value=preferences.SYNCED), \
                mock.patch.object(preferences, "_sync_dir", return_value=preferences.FAILED), \
                mock.patch("builtins.print") as said:                       # the new key: yes; the kept name: not yet
            preferences.owned(S)
        self.assertIn("could not be renamed", told(said))
        self.assertTrue(os.path.exists(preferences.KEY_OLD))                 # not before the kept name is on disk
        preferences._state.update(moved=False, durable=None)                 # the next start …
        preferences.owned(S)                                                  # … can sync it: finished
        self.assertFalse(os.path.exists(preferences.KEY_OLD))
        self.assertTrue(os.path.exists(kept))

    def test_rows_converted_by_another_process_are_read_with_the_key_again(self):
        preferences.enter(S, "allergy", "Haselnüsse")                      # AES-GCM, like another process would
        real, tries = preferences._key, []

        def not_readable_once():
            tries.append(1)
            if len(tries) == 1:
                raise OSError(5, "I/O error")                                # this process: the key failed just now
            return real()
        with mock.patch.object(preferences, "_key", side_effect=not_readable_once), mock.patch("builtins.print"):
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])    # read again: found
        self.assertEqual(len(tries), 2)

    def test_folders_above_follow_the_real_path(self):
        real = os.path.join(self.dir, "real")                              # where a link in the path really leads
        with mock.patch.object(preferences.os.path, "realpath", return_value=real) as resolved:
            self.assertEqual(next(preferences._folders_up(os.path.join(self.dir, "alias", "..", "x"))), real)
        resolved.assert_called_once_with(os.path.join(self.dir, "alias", "..", "x"))

    def test_making_folders_on_a_drive_that_is_not_there_ends(self):
        made = []
        with mock.patch.object(preferences.os.path, "isdir", return_value=False), \
                mock.patch.object(preferences.os, "makedirs", side_effect=FileNotFoundError("no such drive")), \
                self.assertRaises(FileNotFoundError):
            preferences._make_folders(os.path.join(self.dir, "a"), made)            # up to the root, then it stops
        self.assertTrue(made)                                              # all that may have been made: decisive
        self.assertEqual(made[0], os.path.realpath(os.path.join(self.dir, "a")))

    def test_folders_made_for_the_key_decide_as_well(self):
        deep = os.path.join(self.dir, "a", "b", "preferences.key")
        made_in = os.path.realpath(self.dir)                               # where "a" was made
        with mock.patch.multiple(preferences, KEY_OLD=deep, KEY=deep + "2"):
            def fails_where_a_was_made(path):
                return preferences.FAILED if path == made_in else preferences.SYNCED
            with mock.patch.object(preferences, "_sync_dir", side_effect=fails_where_a_was_made), \
                    mock.patch("builtins.print"), self.assertRaisesRegex(OSError, "not safely on disk"):
                preferences.enter(S, "allergy", "Haselnüsse")               # nothing written meanwhile
            self.assertEqual(sorted(preferences._made), sorted([os.path.join(made_in, "a"), os.path.join(made_in, "a", "b")]))
            with mock.patch.object(preferences, "_sync_dir", return_value=preferences.SYNCED):
                preferences.enter(S, "allergy", "Haselnüsse")               # synced now: saved
            self.assertEqual(preferences._made, [])

    def test_the_keys_folder_decides_the_folders_above_are_synced_too(self):
        deep = os.path.join(self.dir, "a", "b", "preferences.key")
        above = list(preferences._folders_up(os.path.join(self.dir, "a", "b")))
        real = os.path.realpath(self.dir)
        self.assertEqual(above[:3], [os.path.join(real, "a", "b"), os.path.join(real, "a"), real])
        self.assertEqual(os.path.dirname(above[-1]), above[-1])              # up to the root
        with mock.patch.multiple(preferences, KEY_OLD=deep, KEY=deep + "2"):
            for failing, result, tried in ((None, preferences.SYNCED, above),
                                           (real, preferences.SYNCED, above),         # above it: reported, not blocking
                                           (above[0], preferences.FAILED, above[:2]),   # its own folder decides
                                           (above[1], preferences.FAILED, above[:2])):  # and the one holding it
                def sync(path, failing=failing):
                    return preferences.FAILED if path == failing else preferences.SYNCED
                with self.subTest(failing=failing), mock.patch.object(preferences, "_sync_dir", side_effect=sync) as synced, \
                        mock.patch("builtins.print") as said:
                    self.assertEqual(preferences._sync_key_dirs(), result)
                self.assertEqual([c[0][0] for c in synced.call_args_list], tried)
                self.assertEqual(said.called, failing == real)
            with mock.patch.object(preferences, "_sync_dir", side_effect=lambda p: preferences.FAILED), \
                    mock.patch("builtins.print") as said:
                preferences._sync_key_dirs()
            said.assert_not_called()                                         # told once per process
            with mock.patch.object(preferences, "_sync_dir", side_effect=lambda p: preferences.IMPOSSIBLE):
                self.assertEqual(preferences._sync_key_dirs(), preferences.IMPOSSIBLE)
            preferences._made.append(os.path.join(real, "a"))
            with mock.patch.object(preferences, "_sync_dir", side_effect=lambda p: preferences.IMPOSSIBLE):
                preferences._sync_key_dirs()
            self.assertEqual(preferences._made, [os.path.join(real, "a")])   # not surely on disk: stays decisive

    def old_entry_with(self, path, who, kind, text):
        from cryptography.fernet import Fernet
        with open(path, "rb") as f:
            token = Fernet(f.read()).encrypt(text.encode()).decode()
        return db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,1.0)", who, kind, token)

    def test_move_is_all_or_nothing(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        self.old_entry(W, "dislike", "Koriander")
        before = [r["value"] for r in db.rows("SELECT value FROM preferences ORDER BY id")]
        real = preferences._encrypt
        calls = []

        def second_fails(*a):
            calls.append(1)
            if len(calls) >= 2:                                              # full from the second entry on
                raise OSError("disk full")
            return real(*a)
        with mock.patch.object(preferences, "_encrypt", side_effect=second_fails), mock.patch("builtins.print"):
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])   # read with the old key
            self.assertEqual(sorted(e[0] for e in preferences.planning_entries()), sorted([S, W]))
        self.assertEqual([r["value"] for r in db.rows("SELECT value FROM preferences ORDER BY id")], before)
        self.assertTrue(os.path.exists(preferences.KEY_OLD))                  # the old key stays until it worked
        self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])     # next time it works
        self.assertTrue(all(r["value"].startswith(("v2s:", "v2g:")) for r in db.rows("SELECT value FROM preferences")))

    def test_old_key_not_renamed(self):
        self.old_entry(S, "allergy", "Haselnüsse")
        preferences._key()                                                   # the new key exists already
        @contextlib.contextmanager
        def lock():
            yield True                                                       # a working lock, whatever the host has
        with mock.patch.object(preferences.os, "link", side_effect=PermissionError("no hard links")), \
                mock.patch.object(preferences.os, "rename", side_effect=OSError("read-only")) as rename, \
                mock.patch.object(preferences, "_file_lock", lock), mock.patch("builtins.print") as said:
            self.assertEqual([e["value"] for e in preferences.owned(S)], ["Haselnüsse"])
        rename.assert_called_once()                                          # the rename itself failed
        self.assertIn("could not be renamed", told(said))
        self.assertTrue(db.one("SELECT value FROM preferences")["value"].startswith("v2"))


if __name__ == "__main__":
    unittest.main()
