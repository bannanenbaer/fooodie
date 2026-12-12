# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Hashes of API and device keys: Argon2id/PBKDF2 with an app-wide pepper, found by a fast HMAC, old forms upgraded."""
import hashlib
import contextlib
import errno
import os
import shutil
import sqlite3
import tempfile
import time
import unittest
from unittest import mock

import db
import keys
import migrate


def _read(path):
    with open(path, "rb") as f:
        return f.read()


class Keys(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.path = os.path.join(self.dir, "key_pepper")
        p = mock.patch.multiple(keys, PEPPER_PATH=self.path, _pepper=None, _pepper_synced=None, _made=[])
        p.start()
        self.addCleanup(p.stop)
        e = mock.patch.dict(os.environ, {"FOOODIE_KEY_PEPPER": self.path})
        e.start()
        self.addCleanup(e.stop)
        keys.forget()
        self.addCleanup(keys.forget)

    @unittest.skipUnless(keys.argon2_available(), "this system has no Argon2id (OpenSSL < 3.2)")
    def test_new_hash(self):
        h = keys.key_hash("abc ")
        self.assertTrue(h.startswith("$argon2id$v=19$m=65536,t=3,p=4$"))
        self.assertTrue(keys.is_current(h))
        self.assertNotEqual(h, keys.key_hash("abc"))                      # a new random salt every time
        self.assertTrue(keys.verify("abc", h))                            # spaces do not count
        self.assertFalse(keys.verify("abd", h))
        self.assertEqual(keys.ARGON2, {"memory_cost": 65536, "iterations": 3, "lanes": 4})

    def test_pbkdf2_where_argon2_is_missing(self):
        from cryptography.exceptions import UnsupportedAlgorithm
        with mock.patch.object(keys, "_argon2", side_effect=UnsupportedAlgorithm("no")):
            h = keys.key_hash("abc")
        self.assertTrue(h.startswith("$pbkdf2-sha256$i=600000$"))
        with mock.patch.object(keys, "argon2_available", return_value=True):
            self.assertFalse(keys.is_current(h))                           # Argon2id is there: replaced on use
        with mock.patch.object(keys, "argon2_available", return_value=False):
            self.assertTrue(keys.is_current(h))
            self.assertFalse(keys.is_current("$argon2id$v=19$m=65536,t=3,p=4$c2FsdA$aGFzaA"))
        self.assertTrue(keys.verify("abc", h))
        self.assertFalse(keys.verify("abd", h))
        self.assertGreaterEqual(keys.PBKDF2_ITERATIONS, 600_000)

    def test_old_hash_still_accepted(self):
        old = hashlib.pbkdf2_hmac("sha256", b"abc", keys._load_pepper(), 200_000, 48).hex()
        self.assertTrue(keys.verify("abc", old))
        self.assertFalse(keys.verify("abd", old))
        self.assertFalse(keys.is_current(old))

    @unittest.skipUnless(keys.argon2_available(), "this system has no Argon2id (OpenSSL < 3.2)")
    def test_parameters_are_read_from_the_hash(self):
        with mock.patch.dict(keys.ARGON2, {"memory_cost": 8192, "iterations": 1, "lanes": 1}):
            weak = keys.key_hash("abc")
        self.assertIn("m=8192,t=1,p=1", weak)
        self.assertTrue(keys.verify("abc", weak))
        self.assertFalse(keys.is_current(weak))                           # raised later: replaced at the next use

    def test_broken_hashes_match_nothing(self):
        for name, stored in (("empty", ""), ("other form", "$scrypt$x"), ("argon2 cut", "$argon2id$v=19$m=1"),
                             ("argon2 params", "$argon2id$v=19$m=x,t=1,p=1$AAAA$AAAA"),
                             ("pbkdf2 cut", "$pbkdf2-sha256$i=x$AAAA$AAAA"), ("old not hex", "z" * 96)):
            with self.subTest(name):
                self.assertFalse(keys.verify("abc", stored))

    def test_pepper_created_once(self):
        keys.key_hash("x")
        first = _read(self.path)
        self.assertEqual(len(first), 32)
        if os.name == "posix":
            self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)
        h = keys.key_hash("x")
        keys._pepper = None                                                # as after a restart
        keys.forget()
        keys.key_hash("y")
        self.assertEqual(_read(self.path), first)
        self.assertTrue(keys.verify("x", h))                               # same pepper: the key still fits

    def test_pepper_of_another_process_is_used(self):
        def theirs_first(src, dst):
            with open(dst, "wb") as f:
                f.write(b"p" * 32)                                         # complete: published the same way
            raise FileExistsError(dst)
        with mock.patch.object(keys.os, "link", side_effect=theirs_first):
            self.assertEqual(keys._load_pepper(), b"p" * 32)
        self.assertEqual(_read(self.path), b"p" * 32)                      # not replaced
        self.assertFalse([n for n in os.listdir(self.dir) if n.endswith(".tmp")])

    def test_pepper_is_complete_before_it_has_its_name(self):
        seen = []
        real = os.link

        def check(src, dst):
            seen.append((os.path.exists(dst), _read(src)))
            return real(src, dst)
        with mock.patch.object(keys.os, "link", side_effect=check):
            p = keys._load_pepper()
        self.assertEqual(seen, [(False, p)])                               # the name only for the whole pepper

    def test_pepper_without_hard_links(self):
        with mock.patch.object(keys.os, "link", side_effect=PermissionError("no hard links")):
            p = keys._load_pepper()
        self.assertEqual(_read(self.path), p)
        self.assertFalse([n for n in os.listdir(self.dir) if n.endswith(".tmp")])

    def test_short_pepper_is_replaced_and_kept(self):
        class Fcntl:                                                       # Linux: a real lock between processes
            LOCK_EX = 2
            LOCK_NB = 4

            @staticmethod
            def flock(fd, op):
                pass
        with open(self.path, "wb") as f:
            f.write(b"short")
        with mock.patch.object(keys, "fcntl", Fcntl), mock.patch.object(keys, "_sync_pepper_dir"), \
                mock.patch("builtins.print") as said:
            p = keys._load_pepper()
        self.assertEqual(len(p), 32)
        self.assertIn("too short", said.call_args_list[0][0][0])
        self.assertEqual(_read(self.path), p)                                # the new pepper is stored …
        self.assertEqual(_read(self.path + ".short"), b"short")             # … the damaged one kept, not deleted
        keys._pepper = None
        self.assertEqual(keys._load_pepper(), p)                             # and stays after a restart

    def test_short_pepper_on_windows_is_not_replaced(self):
        with open(self.path, "wb") as f:
            f.write(b"short")
        with mock.patch.object(keys, "fcntl", None), mock.patch("builtins.print") as said, self.assertRaises(OSError):
            keys._load_pepper()                                            # nothing in memory either
        self.assertIsNone(keys._pepper)
        self.assertIn("could not be stored", said.call_args[0][0])
        self.assertEqual(_read(self.path), b"short")                       # no lock between processes: left alone

    def test_short_pepper_without_storage(self):
        with open(self.path, "wb") as f:
            f.write(b"short")
        with mock.patch.dict(os.environ, {"FOOODIE_KEY_PEPPER": "", "SUPERVISOR_TOKEN": ""}), \
                mock.patch("builtins.print"):
            p = keys._load_pepper()
        self.assertEqual(len(p), 32)
        self.assertEqual(_read(self.path), b"short")                         # nothing written on a PC

    def test_short_pepper_cannot_be_moved(self):
        class Fcntl:                                                       # a working lock: the repair is tried
            LOCK_EX = 2
            LOCK_NB = 4

            @staticmethod
            def flock(fd, op):
                pass
        with open(self.path, "wb") as f:
            f.write(b"short")
        with mock.patch.object(keys, "fcntl", Fcntl), \
                mock.patch.object(keys.os, "replace", side_effect=OSError("read-only")) as replace, \
                mock.patch("builtins.print") as said:
            self.assertRaises(OSError, keys._load_pepper)
        replace.assert_called_once()                                       # it got as far as moving it
        self.assertEqual(_read(self.path), b"short")                       # and left it as it was
        self.assertIsNone(keys._pepper)
        self.assertIn("could not be stored", said.call_args_list[-1][0][0])

    def test_short_pepper_of_another_thread_is_not_used(self):
        def raced(src, dst):                                               # a broken pepper got the name first
            with open(dst, "wb") as f:
                f.write(b"short")
            raise FileExistsError(dst)
        with mock.patch.object(keys.os, "link", side_effect=raced), mock.patch("builtins.print"), \
                self.assertRaisesRegex(OSError, "damaged"):
            keys._load_pepper()                                            # neither theirs nor a substitute
        self.assertIsNone(keys._pepper)

    def test_pepper_lock(self):
        class Fcntl:
            LOCK_EX = 2
            LOCK_NB = 4
            calls = []

            @classmethod
            def flock(cls, fd, op):
                cls.calls.append(op)
        with mock.patch.object(keys, "fcntl", None):
            with keys._pepper_lock() as locked:
                self.assertTrue(locked)                                    # Windows: nothing replaces a file
        with mock.patch.object(keys, "fcntl", Fcntl):
            with keys._pepper_lock() as locked:
                self.assertTrue(locked)
        self.assertEqual(Fcntl.calls, [6])                               # LOCK_EX | LOCK_NB: waits a bounded time
        self.assertTrue(os.path.exists(self.path + ".lock"))

        class NoLocks(Fcntl):
            @classmethod
            def flock(cls, fd, op):
                raise OSError(37, "No locks available")                    # NFS without a lock manager
        with mock.patch.object(keys, "fcntl", NoLocks), keys._pepper_lock() as locked:
            self.assertFalse(locked)
        with mock.patch.object(keys, "fcntl", Fcntl), \
                mock.patch.object(keys.os, "open", side_effect=PermissionError("stale lock file")), \
                keys._pepper_lock() as locked:
            self.assertFalse(locked)

    def test_the_pepper_lock_is_waited_for_a_bounded_time(self):
        class Busy:                                                        # another process holds it, then stalls
            LOCK_EX = 2
            LOCK_NB = 4
            tries = 0

            @classmethod
            def flock(cls, fd, op):
                cls.tries += 1
                raise BlockingIOError(11, "Resource temporarily unavailable")
        clock = iter(range(0, 100, 4))
        with mock.patch.object(keys, "fcntl", Busy), mock.patch.object(keys.time, "monotonic", lambda: next(clock)), \
                mock.patch.object(keys.time, "sleep") as slept, mock.patch("builtins.print") as said, \
                keys._pepper_lock() as locked:
            self.assertFalse(locked)                                       # given up after PEPPER_LOCK_WAIT
        self.assertEqual(Busy.tries, 3)                                    # tried at 4 and 8 s, given up at 12
        self.assertEqual(slept.call_count, 2)
        self.assertIn("not free in time", said.call_args[0][0])

        class FreeSoon(Busy):
            @classmethod
            def flock(cls, fd, op):
                cls.tries += 1
                if cls.tries < 3:
                    raise BlockingIOError(11, "Resource temporarily unavailable")
        FreeSoon.tries = 0
        with mock.patch.object(keys, "fcntl", FreeSoon), mock.patch.object(keys.time, "sleep"), \
                keys._pepper_lock() as locked:
            self.assertTrue(locked)                                        # free again: taken
        self.assertEqual(FreeSoon.tries, 3)

    def test_pepper_without_hard_links_and_without_a_lock_is_not_stored(self):
        @contextlib.contextmanager
        def no_lock():
            yield False
        with mock.patch.object(keys, "_pepper_lock", no_lock), \
                mock.patch.object(keys.os, "link", side_effect=PermissionError("no hard links")), \
                mock.patch("builtins.print") as said:
            self.assertRaises(OSError, keys._load_pepper)                  # not even in memory …
        self.assertIsNone(keys._pepper)
        self.assertFalse(os.path.exists(self.path))                        # … and never half published
        self.assertIn("could not be stored", said.call_args[0][0])
        self.assertFalse([n for n in os.listdir(self.dir) if n.endswith(".tmp")])

    def test_short_pepper_without_a_lock_is_left_alone(self):
        with open(self.path, "wb") as f:
            f.write(b"short")

        @contextlib.contextmanager
        def no_lock():
            yield False
        with mock.patch.object(keys, "_pepper_lock", no_lock), mock.patch("builtins.print") as said:
            self.assertRaises(OSError, keys._load_pepper)
        self.assertEqual(_read(self.path), b"short")                       # not moved without a lock
        self.assertIn("could not be stored", said.call_args[0][0])

    def test_pepper_made_meanwhile_by_another_process_is_used(self):
        real = keys._pepper_lock

        @contextlib.contextmanager
        def they_finished_first():
            with open(self.path, "wb") as f:                               # while this one waited for the lock
                f.write(b"t" * 32)
            with real() as locked:
                yield locked
        with mock.patch.object(keys, "_pepper_lock", they_finished_first):
            self.assertEqual(keys._load_pepper(), b"t" * 32)

    def test_pepper_not_readable_right_now(self):
        with open(self.path, "wb") as f:
            f.write(b"p" * 32)
        with mock.patch("builtins.open", side_effect=OSError(5, "I/O error")), mock.patch("builtins.print") as said, \
                self.assertRaises(OSError):
            keys._load_pepper()                                            # no substitute that would stay
        self.assertIn("cannot be read right now", said.call_args[0][0])
        self.assertIsNone(keys._pepper)
        self.assertEqual(keys._load_pepper(), b"p" * 32)                   # readable again: the real one

    def test_temporary_pepper_that_cannot_be_removed_hides_nothing(self):
        def theirs_first(src, dst):
            with open(dst, "wb") as f:
                f.write(b"w" * 32)
            raise FileExistsError(dst)
        with mock.patch.object(keys.os, "link", side_effect=theirs_first), \
                mock.patch.object(keys.os, "unlink", side_effect=PermissionError("in use")), \
                mock.patch("builtins.print") as said:
            self.assertEqual(keys._load_pepper(), b"w" * 32)               # the winner, not this one's pepper
        self.assertIn("could not be removed", said.call_args[0][0])

    def test_folders_above_follow_the_real_path(self):
        real = os.path.join(self.dir, "real")                              # where a link in the path really leads
        with mock.patch.object(keys.os.path, "realpath", return_value=real) as resolved:
            self.assertEqual(next(keys._folders_up(os.path.join(self.dir, "alias", "..", "x"))), real)
        resolved.assert_called_once_with(os.path.join(self.dir, "alias", "..", "x"))

    def test_pepper_folder_is_synced(self):
        class Fcntl:
            LOCK_EX = 2
            LOCK_NB = 4

            @staticmethod
            def flock(fd, op):
                pass
        with mock.patch.object(keys, "fcntl", None), mock.patch.object(keys.os, "fsync") as synced:
            keys._sync_pepper_dir()                                        # Windows: no folder fsync
        synced.assert_not_called()
        with mock.patch.object(keys, "fcntl", Fcntl), mock.patch.object(keys.os, "open", return_value=7) as opened, \
                mock.patch.object(keys.os, "fsync") as synced, mock.patch.object(keys.os, "close") as closed:
            keys._sync_pepper_dir()
        above = list(keys._folders_up(self.dir))                           # its folder and every one above it
        self.assertEqual(above[0], os.path.realpath(self.dir))
        self.assertEqual([c[0] for c in opened.call_args_list], [(f, os.O_RDONLY) for f in above])
        self.assertEqual(synced.call_count, len(above))
        self.assertEqual(closed.call_count, len(above))
        self.assertTrue(keys._pepper_synced)
        keys._pepper_synced = None

        decisive = above[:2]                                               # its folder and the one holding it

        def unreadable_above(path, flags):
            if path not in decisive:
                raise PermissionError("mode 0711")                         # further up: cannot be done there, skipped
            return 7
        with mock.patch.object(keys, "fcntl", Fcntl), mock.patch.object(keys.os, "open", side_effect=unreadable_above), \
                mock.patch.object(keys.os, "fsync") as synced, mock.patch.object(keys.os, "close"), \
                mock.patch("builtins.print") as said:
            keys._sync_pepper_dir()
        self.assertEqual(synced.call_count, 2)
        self.assertTrue(keys._pepper_synced)
        said.assert_not_called()                                           # nothing to report
        keys._pepper_synced = None

        def own_unreadable(path, flags):
            if path == above[0]:
                raise PermissionError("mode 0300")                         # writable, but cannot be opened to sync
            return 7
        with mock.patch.object(keys, "fcntl", Fcntl), mock.patch.object(keys.os, "open", side_effect=own_unreadable), \
                mock.patch.object(keys.os, "fsync"), mock.patch.object(keys.os, "close"), \
                mock.patch("builtins.print") as said:
            keys._sync_pepper_dir()
        self.assertIs(keys._pepper_synced, False)                          # not known to be on disk: no new keys
        self.assertIn("could not be synced", said.call_args[0][0])
        keys._pepper_synced = None                                         # as for a pepper not synced yet
        with mock.patch.object(keys, "fcntl", Fcntl), mock.patch.object(keys.os, "open", return_value=7), \
                mock.patch.object(keys.os, "fsync", side_effect=OSError(5, "I/O error")), \
                mock.patch.object(keys.os, "close"), mock.patch("builtins.print") as said:
            keys._sync_pepper_dir()                                        # reported, nobody locked out
        self.assertIn("could not be synced", said.call_args[0][0])
        with mock.patch.object(keys, "_sync_pepper_dir") as sync:
            keys._load_pepper()
        sync.assert_called_once_with()                                     # after a new pepper got its name

    def test_pepper_renamed_by_another_process_first(self):
        def theirs_first(src, dst):                                        # no hard links; on Windows rename fails
            with open(dst, "wb") as f:
                f.write(b"r" * 32)
            raise FileExistsError(dst)
        with mock.patch.object(keys.os, "link", side_effect=PermissionError("no hard links")), \
                mock.patch.object(keys.os, "rename", side_effect=theirs_first):
            self.assertEqual(keys._load_pepper(), b"r" * 32)

    def test_pepper_after_a_passing_link_error(self):
        with mock.patch.object(keys.os, "link", side_effect=OSError(errno.EIO, "I/O error")), \
                mock.patch.object(keys.os, "rename") as rename, mock.patch("builtins.print") as said:
            self.assertRaises(OSError, keys._load_pepper)
        rename.assert_not_called()                                         # another process may be linking now
        self.assertIn("could not be stored", said.call_args[0][0])
        self.assertFalse(os.path.exists(self.path))
        self.assertTrue(keys._no_hard_links(OSError(errno.ENOTSUP, "not supported")))

    def test_stored_hash_with_a_parameter_too_large_matches_nothing(self):
        with mock.patch.object(keys, "_pbkdf2", side_effect=OverflowError("iterations too large")):
            self.assertFalse(keys.verify("x", "$pbkdf2-sha256$i=2147483648$c2FsdA$aGFzaA"))

    def test_old_hash_takes_its_time_only_after_the_pepper_lock(self):
        with mock.patch.object(keys.time, "monotonic", return_value=111.0), \
                mock.patch.object(keys.hashlib, "pbkdf2_hmac") as computed, self.assertRaises(keys.Busy):
            keys._old_hash("fe_oldkey123", deadline=110.0)                 # the lock took the rest of the time
        computed.assert_not_called()

    def test_a_slot_keeps_the_callers_deadline(self):
        with mock.patch.object(keys.time, "monotonic", return_value=111.0), self.assertRaises(keys.Busy):
            with keys._slot(True, deadline=110.0):                         # the caller paused past its end
                self.fail("started after the deadline")
        clock = iter([109.5, 110.5])                                       # free, but taken only after the end
        with mock.patch.object(keys.time, "monotonic", side_effect=lambda: next(clock)), \
                mock.patch.object(keys, "_kdf") as kdf, self.assertRaises(keys.Busy):
            kdf.acquire.return_value = True
            with keys._slot(True, deadline=110.0):
                self.fail("started after the deadline")
        kdf.acquire.assert_called_once_with(timeout=0.5)
        kdf.release.assert_called_once()

    def test_throttled_address_still_finds_a_key_upgraded_meanwhile(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        rid = db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)",
                     keys._old_hash("fe_oldkey123"))

        def upgraded_meanwhile(address):
            db.run("UPDATE api_keys SET fast=? WHERE id=?", keys.fast_hash("fe_oldkey123"), rid)
            return True                                                    # this address is at its limit
        with mock.patch.object(keys, "_throttled", side_effect=upgraded_meanwhile):
            self.assertEqual(keys.lookup("fe_oldkey123", "x")["who"], "Anna")          # no false 429
        with mock.patch.object(keys, "_throttled", return_value=True):
            self.assertIsNone(keys.lookup("fe_unknown", "x"))              # no old key left: no slow hash, no 429 (F18)
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t2', ?, 'Ben', 'full', 1.0)",
               keys._old_hash("fe_oldkey456"))
        with mock.patch.object(keys, "_throttled", return_value=True), self.assertRaises(keys.Throttled):
            keys.lookup("fe_unknown", "x")                                 # with old keys: 429 as before

    def test_folders_made_for_the_pepper_block_new_keys_until_synced(self):
        class Fcntl:
            LOCK_EX = 2
            LOCK_NB = 4

            @staticmethod
            def flock(fd, op):
                pass
        deep = os.path.join(self.dir, "a", "b", "key_pepper")
        made_in = os.path.realpath(self.dir)                               # where "a" was made
        opened = []

        def fails_where_a_was_made(path, flags):
            opened.append(path)
            if path == made_in:
                raise OSError(5, "I/O error")
            return 7
        with mock.patch.multiple(keys, PEPPER_PATH=deep), mock.patch.object(keys, "fcntl", Fcntl), \
                mock.patch.object(keys, "_pepper_lock", lambda: contextlib.nullcontext(True)), \
                mock.patch("builtins.print"):
            real_open = os.open

            def open_files(path, flags, *a):                               # real files, the folders mocked
                return real_open(path, flags, *a) if not os.path.isdir(path) else fails_where_a_was_made(path, flags)
            with mock.patch.object(keys.os, "open", side_effect=open_files), mock.patch.object(keys.os, "fsync"), \
                    mock.patch.object(keys.os, "close"):
                keys._load_pepper()
                self.assertFalse(keys._pepper_synced)                      # not yet surely on disk …
                with self.assertRaises(OSError):
                    keys.key_hash("fe_new")                                # … so no new key
            self.assertEqual(sorted(keys._made), sorted([os.path.join(made_in, "a"), os.path.join(made_in, "a", "b")]))
            with mock.patch.object(keys.os, "open", return_value=7), mock.patch.object(keys.os, "fsync"), \
                    mock.patch.object(keys.os, "close"):
                keys._sync_pepper_dir()                                    # works now
            self.assertTrue(keys._pepper_synced)
            self.assertEqual(keys._made, [])

    def test_making_folders_on_a_drive_that_is_not_there_ends(self):
        made = []
        with mock.patch.object(keys.os.path, "isdir", return_value=False), \
                mock.patch.object(keys.os, "makedirs", side_effect=FileNotFoundError("no such drive")), \
                self.assertRaises(FileNotFoundError):
            keys._make_folders(os.path.join(self.dir, "a"), made)            # up to the root, then it stops
        self.assertTrue(made)                                              # all that may have been made: decisive
        self.assertEqual(made[0], os.path.realpath(os.path.join(self.dir, "a")))

    def test_a_folder_above_the_pepper_blocks_nothing(self):
        class Fcntl:
            LOCK_EX = 2
            LOCK_NB = 4
        own = os.path.realpath(self.dir)
        tried = []

        def fsync_fails_above(fd):
            tried.append(fd)
            if len(tried) > 2:
                raise OSError(22, "Invalid argument")                      # further up: cannot be synced
        with mock.patch.object(keys, "fcntl", Fcntl), mock.patch.object(keys.os, "open", return_value=7) as opened, \
                mock.patch.object(keys.os, "close"), mock.patch.object(keys.os, "fsync", side_effect=fsync_fails_above), \
                mock.patch("builtins.print") as said:
            keys._sync_pepper_dir()
        self.assertEqual(opened.call_args_list[0][0][0], own)              # its own folder first
        self.assertEqual(len(tried), len(list(keys._folders_up(own))))     # and every one above it, failing or not
        self.assertEqual(said.call_count, 1)
        self.assertTrue(keys._pepper_synced)                               # new keys may be made
        self.assertIn("above the key pepper", said.call_args[0][0])

    def test_the_folder_holding_the_peppers_folder_decides_too(self):
        class Fcntl:
            LOCK_EX = 2
            LOCK_NB = 4
        tried = []

        def fsync_fails_second(fd):                                        # another process made the pepper's folder
            tried.append(fd)                                               # and stopped before syncing the one above
            if len(tried) == 2:
                raise OSError(5, "Input/output error")
        keys._pepper_synced = None
        with mock.patch.object(keys, "fcntl", Fcntl), mock.patch.object(keys.os, "open", return_value=7), \
                mock.patch.object(keys.os, "close"), mock.patch.object(keys.os, "fsync", side_effect=fsync_fails_second), \
                mock.patch("builtins.print") as said:
            keys._sync_pepper_dir()
        self.assertEqual(len(tried), 2)                                    # the folders above it wait
        self.assertIs(keys._pepper_synced, False)                          # no new keys until it worked
        self.assertIn("tried again", said.call_args[0][0])

    def test_a_failed_pepper_folder_sync_is_tried_again(self):
        class Fcntl:
            LOCK_EX = 2
            LOCK_NB = 4
        with open(self.path, "wb") as f:
            f.write(b"p" * 32)
        calls = []

        def results(fd):                                                   # the first two tries fail
            calls.append(fd)
            if len(calls) <= 2:
                raise OSError(5, "I/O error")
        with mock.patch.object(keys, "fcntl", Fcntl), mock.patch.object(keys.os, "open", return_value=7), \
                mock.patch.object(keys.os, "close"), mock.patch.object(keys.os, "fsync", side_effect=results) as synced, \
                mock.patch("builtins.print") as said:
            keys._load_pepper()                                            # failed: the pepper is used all the same
            keys._load_pepper()                                            # failed again
            keys._load_pepper()                                            # now it worked
            keys._load_pepper()                                            # nothing more to do
        self.assertEqual(synced.call_count, 2 + len(list(keys._folders_up(self.dir))))   # 2 failed, then all of them
        self.assertEqual(said.call_count, 1)                               # reported once
        self.assertTrue(keys._pepper_synced)

    def test_a_pepper_read_from_disk_is_synced_first(self):
        with open(self.path, "wb") as f:
            f.write(b"p" * 32)                                             # made by another process
        with mock.patch.object(keys, "_sync_pepper_dir") as sync:
            self.assertEqual(keys._load_pepper(), b"p" * 32)
            sync.assert_called_once_with()                                 # before it is used
            sync.reset_mock()
            keys._load_pepper()                                            # cached: no more file work
            sync.assert_not_called()

    def test_unreadable_pepper_without_storage(self):
        with mock.patch.dict(os.environ, {"FOOODIE_KEY_PEPPER": "", "SUPERVISOR_TOKEN": ""}), \
                mock.patch.object(keys, "_read_pepper", side_effect=OSError(5, "I/O error")):
            self.assertEqual(len(keys._load_pepper()), 32)                 # tests/a PC: in memory, as before

    def test_pepper_made_by_another_process_while_this_one_failed(self):
        def theirs_then_fail():
            with open(self.path, "wb") as f:
                f.write(b"m" * 32)
            raise OSError(28, "No space left")
        with mock.patch.object(keys, "_create_pepper", side_effect=theirs_then_fail):
            self.assertEqual(keys._load_pepper(), b"m" * 32)               # theirs, not a substitute

    def test_pepper_unreadable_after_a_failed_creation_is_not_replaced(self):
        real = keys._read_pepper
        reads = []

        def second_read_fails():
            reads.append(1)
            if len(reads) > 1:
                raise OSError(5, "I/O error")
            return real()
        with mock.patch.object(keys, "_create_pepper", side_effect=OSError(28, "No space left")), \
                mock.patch.object(keys, "_read_pepper", side_effect=second_read_fails), \
                mock.patch("builtins.print"), self.assertRaises(OSError):
            keys._load_pepper()
        self.assertIsNone(keys._pepper)

    def test_no_new_key_while_the_pepper_is_not_on_disk(self):
        keys._load_pepper()
        keys._pepper_synced = False                                        # its folder could not be synced
        with mock.patch.object(keys, "_sync_pepper_dir"), self.assertRaisesRegex(OSError, "not safely on disk"):
            keys.key_hash("fe_new")
        self.assertTrue(keys.key_hash("fe_old", wait=False, new=False))  # an upgrade of an existing key may

    def test_stored_hashes_with_extra_fields_match_nothing(self):
        for h in (keys.key_hash("fe_x"), "$pbkdf2-sha256$i=1$c2FsdA$aGFzaA"):
            with self.subTest(h[:10]):
                self.assertFalse(keys.verify("fe_x", h + "$extra"))

    def test_old_lookup_uses_the_pepper_it_has(self):
        class Taken:                                                       # the pepper lock held by another request
            def __enter__(self):
                raise AssertionError("waited for the pepper lock")

            def __exit__(self, *a):
                return False
        with mock.patch.object(keys, "_lock", Taken()):
            self.assertEqual(len(keys._old_hash("fe_oldkey123", pepper=b"p" * 32)), keys.LENGTH * 2)
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)",
               keys._old_hash("fe_oldkey123"))
        with mock.patch.object(keys, "_old_hash", wraps=keys._old_hash) as old:
            keys.lookup("fe_oldkey123", "x")
        self.assertIs(old.call_args.kwargs["pepper"], keys._pepper)

    def test_lookup_upgrades_old_hashes(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        old = keys._old_hash("fe_oldkey123")
        for name, fast in (("without fast", None), ("with fast", keys.fast_hash("fe_oldkey123"))):
            with self.subTest(name):
                db.run("DELETE FROM api_keys")
                db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
                       old, fast)
                row = keys.lookup("fe_oldkey123", "x")
                self.assertEqual(row["who"], "Anna")
                stored = db.one("SELECT hash, fast FROM api_keys")
                self.assertTrue(keys.is_current(stored["hash"]))
                self.assertEqual(stored["fast"], keys.fast_hash("fe_oldkey123"))
                self.assertEqual(keys.lookup("fe_oldkey123", "x")["id"], row["id"])

    @unittest.skipUnless(keys.argon2_available(), "this system has no Argon2id (OpenSSL < 3.2)")
    def test_argon2_hash_where_argon2_is_missing(self):
        from cryptography.exceptions import UnsupportedAlgorithm
        h = keys.key_hash("abc")
        keys.forget()
        with mock.patch.object(keys, "_argon2", side_effect=UnsupportedAlgorithm("no")):
            self.assertFalse(keys.verify("abc", h))

    def test_argon2_available_is_asked_once(self):
        from cryptography.exceptions import UnsupportedAlgorithm
        keys.argon2_available.cache_clear()
        self.addCleanup(keys.argon2_available.cache_clear)
        with mock.patch.object(keys, "_argon2", side_effect=UnsupportedAlgorithm("no")) as probe:
            self.assertFalse(keys.argon2_available())
            self.assertFalse(keys.argon2_available())
        self.assertEqual(probe.call_count, 1)
        keys.argon2_available.cache_clear()
        with mock.patch.object(keys, "_argon2", return_value=bytes(32)):
            self.assertTrue(keys.argon2_available())

    def test_upgrade_leaves_a_row_alone_that_changed_meanwhile(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        old = keys._old_hash("fe_oldkey123")
        rid = db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
                     old, keys.fast_hash("fe_oldkey123"))
        real = keys.key_hash

        def deleted_and_reused(key, **kw):
            db.run("DELETE FROM api_keys WHERE id=?", rid)             # an admin deletes the key …
            db.run("INSERT INTO api_keys (id, name, hash, who, permission, created, fast) "
                   "VALUES (?, 'new', 'other', 'Bo', 'read', 2.0, 'f2')", rid)   # … and a new key gets the same id
            return real(key)
        with mock.patch.object(keys, "key_hash", side_effect=deleted_and_reused):
            self.assertIsNone(keys.lookup("fe_oldkey123", "x"))                # not the new key's row
        self.assertEqual(db.one("SELECT hash, fast, who FROM api_keys WHERE id=?", rid),
                         {"hash": "other", "fast": "f2", "who": "Bo"})            # the new key is untouched
        self.assertIsNone(keys.lookup("fe_oldkey123", "x"))

    def test_at_most_two_slow_hashes_at_once(self):
        import threading
        from concurrent.futures import ThreadPoolExecutor
        from cryptography.exceptions import UnsupportedAlgorithm
        running, most, gate = [0], [0], threading.Lock()
        two_inside, go_on = threading.Event(), threading.Event()

        def slow_pbkdf2(*a):                                               # the same slots as Argon2id; runs everywhere
            with gate:
                running[0] += 1
                most[0] = max(most[0], running[0])
                if running[0] == 2:
                    two_inside.set()
            go_on.wait(10)                                                 # held inside until the test lets go
            with gate:
                running[0] -= 1
            return bytes(32)
        with mock.patch.object(keys, "_argon2", side_effect=UnsupportedAlgorithm("no")), \
                mock.patch.object(keys.hashlib, "pbkdf2_hmac", side_effect=slow_pbkdf2), ThreadPoolExecutor(6) as pool:
            futures = [pool.submit(keys.key_hash, "k%d" % i) for i in range(6)]
            self.assertTrue(two_inside.wait(10))                           # two are inside …
            time.sleep(0.05)                                               # … the others had time to try …
            self.assertEqual(running[0], 2)                                # … and none got in
            go_on.set()
            for f in futures:
                self.assertTrue(f.result(10).startswith("$pbkdf2-sha256$"))  # an error in a worker fails the test
        self.assertEqual(most[0], 2)

    def test_two_requests_upgrade_the_same_key(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        old = keys._old_hash("fe_oldkey123")
        rid = db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
                     old, keys.fast_hash("fe_oldkey123"))
        real = keys.key_hash

        def other_request_first(key, **kw):
            theirs = real(key)                                             # the other request upgrades first …
            db.run("UPDATE api_keys SET hash=? WHERE id=?", theirs, rid)
            return real(key)
        with mock.patch.object(keys, "key_hash", side_effect=other_request_first):
            row = keys.lookup("fe_oldkey123", "x")
        self.assertEqual(row["who"], "Anna")                               # still valid, no false 401
        self.assertEqual(row["hash"], db.one("SELECT hash FROM api_keys WHERE id=?", rid)["hash"])

    def test_lookup_unknown_key_while_old_hashes_exist(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        keys._fails.clear()
        self.addCleanup(keys._fails.clear)
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)",
               keys._old_hash("fe_oldkey123"))
        self.assertIsNone(keys.lookup("fe_unknown999", "x"))
        self.assertEqual(len(keys._fails["x"]), 1)

    def test_upgrade_waits_when_busy(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        old = keys._old_hash("fe_oldkey123")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
               old, keys.fast_hash("fe_oldkey123"))
        with mock.patch.object(keys._slow, "acquire", return_value=False):
            self.assertEqual(keys.lookup("fe_oldkey123", "x")["who"], "Anna")    # valid, upgraded next time
        self.assertEqual(db.one("SELECT hash FROM api_keys")["hash"], old)

        def deleted_while_busy(*a, **kw):
            db.run("DELETE FROM api_keys")                                       # an admin deletes it meanwhile
            return False
        with mock.patch.object(keys._slow, "acquire", side_effect=deleted_while_busy):
            self.assertIsNone(keys.lookup("fe_oldkey123", "x"))

    def test_known_key_needs_no_slow_hash(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
               keys.key_hash("fe_somekey123"), keys.fast_hash("fe_somekey123"))
        keys.argon2_available()                                            # asked once at the start, not per request
        with mock.patch.object(keys, "_argon2") as slow, mock.patch.object(keys, "_pbkdf2") as old, \
                mock.patch.object(keys._slow, "acquire", return_value=False):
            self.assertEqual(keys.lookup("fe_somekey123", "x")["who"], "Anna")     # also after a restart, also when busy
        slow.assert_not_called()
        old.assert_not_called()

    def test_upgrade_without_memory_keeps_the_key_valid(self):
        from cryptography.exceptions import InternalError
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        old = keys._old_hash("fe_oldkey123")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
               old, keys.fast_hash("fe_oldkey123"))
        for error in (MemoryError(), InternalError("no memory", [])):
            with self.subTest(type(error).__name__), mock.patch.object(keys, "key_hash", side_effect=error), \
                    mock.patch("builtins.print") as said:
                self.assertEqual(keys.lookup("fe_oldkey123", "x")["who"], "Anna")
                self.assertIn("could not be upgraded", said.call_args[0][0])
        self.assertEqual(db.one("SELECT hash FROM api_keys")["hash"], old)                 # tried again next time
        self.assertTrue(keys._slow.acquire(blocking=False))                               # the slot was given back
        keys._slow.release()

    def test_failed_argon2_probe_keeps_the_key_valid(self):
        from cryptography.exceptions import InternalError
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
               keys._old_hash("fe_oldkey123"), keys.fast_hash("fe_oldkey123"))
        with mock.patch.object(keys, "argon2_available", side_effect=InternalError("probe", [])):
            self.assertEqual(keys.lookup("fe_oldkey123", "x")["who"], "Anna")

    def test_argon2id_missing_in_an_older_cryptography(self):
        import builtins
        from cryptography.exceptions import UnsupportedAlgorithm
        real = builtins.__import__

        def without_argon2(name, *a, **kw):
            if name.endswith("kdf.argon2"):
                raise ImportError("cannot import name 'Argon2id'")
            return real(name, *a, **kw)
        with mock.patch.object(builtins, "__import__", side_effect=without_argon2):
            with self.assertRaises(UnsupportedAlgorithm):
                keys._argon2(b"k", bytes(16), b"", 8, 1, 1)
            self.assertTrue(keys.key_hash("abc").startswith("$pbkdf2-sha256$"))

    def test_old_key_upgraded_by_another_request_before_the_old_lookup(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        rid = db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)",
                     keys._old_hash("fe_oldkey123"))
        real = keys._old_hash

        def other_request_first(key, **kw):
            db.run("UPDATE api_keys SET fast=?, hash=? WHERE id=?", keys.fast_hash(key), keys.key_hash(key), rid)
            return real(key)
        with mock.patch.object(keys, "_old_hash", side_effect=other_request_first):
            self.assertEqual(keys.lookup("fe_oldkey123", "x")["who"], "Anna")          # no false 401
        self.assertIsNone(keys.lookup("fe_unknown999", "x"))                            # unknown keys still fail

    def test_failed_upgrade_of_a_deleted_key(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        rid = db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
                     keys._old_hash("fe_oldkey123"), keys.fast_hash("fe_oldkey123"))

        def deleted_then_no_memory(key, **kw):
            db.run("DELETE FROM api_keys WHERE id=?", rid)
            raise MemoryError()
        with mock.patch.object(keys, "key_hash", side_effect=deleted_then_no_memory), mock.patch("builtins.print"):
            self.assertIsNone(keys.lookup("fe_oldkey123", "x"))

    def test_known_key_never_waits_for_a_slot(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        old = keys._old_hash("fe_oldkey123")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
               old, keys.fast_hash("fe_oldkey123"))
        keys.argon2_available.cache_clear()                                  # the first request after a start
        self.addCleanup(keys.argon2_available.cache_clear)
        for _ in range(2):
            keys._kdf.acquire()
        try:
            started = time.time()
            self.assertEqual(keys.lookup("fe_oldkey123", "x")["who"], "Anna")    # both slots taken: no waiting
            self.assertLess(time.time() - started, 2)
        finally:
            keys._kdf.release()
            keys._kdf.release()
        self.assertEqual(db.one("SELECT hash FROM api_keys")["hash"], old)       # upgraded another time
        self.assertIsNotNone(keys.lookup("fe_oldkey123", "x"))
        self.assertTrue(keys.is_current(db.one("SELECT hash FROM api_keys")["hash"]))

    def test_busy_slot_when_not_waiting(self):
        from cryptography.exceptions import UnsupportedAlgorithm
        keys._kdf.acquire()
        keys._kdf.acquire()
        try:
            with self.assertRaises(keys.Busy):
                keys.key_hash("abc", wait=False)
            with mock.patch.object(keys, "_argon2", side_effect=UnsupportedAlgorithm("no")), \
                    self.assertRaises(keys.Busy):
                keys.key_hash("abc", wait=False)                           # also the PBKDF2 fallback
        finally:
            keys._kdf.release()
            keys._kdf.release()

    def test_upgrade_that_cannot_be_stored_keeps_the_key_valid(self):
        import sqlite3
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        old = keys._old_hash("fe_oldkey123")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
               old, keys.fast_hash("fe_oldkey123"))
        real = db.run

        def disk_full(sql, *a):
            if sql.startswith("UPDATE api_keys SET fast=?, hash=?"):
                raise sqlite3.OperationalError("database or disk is full")
            return real(sql, *a)
        with mock.patch.object(db, "run", side_effect=disk_full), mock.patch("builtins.print") as said:
            self.assertEqual(keys.lookup("fe_oldkey123", "x")["who"], "Anna")
        self.assertIn("could not be stored", said.call_args[0][0])
        self.assertEqual(db.one("SELECT hash FROM api_keys")["hash"], old)
        self.assertFalse(db.con().in_transaction)                            # rolled back: the connection is usable
        keys.lookup("fe_oldkey123", "x")
        self.assertTrue(keys.is_current(db.one("SELECT hash FROM api_keys")["hash"]))

    def test_old_lookup_waits_at_most_ten_seconds_in_all(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)",
               keys._old_hash("fe_oldkey123"))
        keys._kdf.acquire()
        keys._kdf.acquire()                                                # two new keys are being made
        try:
            clock = iter([100.0, 109.5, 109.5])
            with mock.patch.object(keys.time, "monotonic", side_effect=lambda: next(clock)), \
                    mock.patch.object(keys._kdf, "acquire", wraps=keys._kdf.acquire) as slot, \
                    self.assertRaises(keys.Throttled):
                keys.lookup("fe_oldkey123", "x")
            self.assertEqual(slot.call_args, mock.call(timeout=0.5))       # only what is left of the 10 s
        finally:
            keys._kdf.release()
            keys._kdf.release()
        self.assertEqual(keys.lookup("fe_oldkey123", "x")["who"], "Anna")  # free again: found

    def test_a_slot_that_comes_too_late_is_given_back(self):
        clock = iter([100.0, 101.5])                                       # the slot came after its second
        with mock.patch.object(keys.time, "monotonic", side_effect=lambda: next(clock)), \
                mock.patch.object(keys, "_kdf") as kdf, \
                mock.patch.object(keys.hashlib, "pbkdf2_hmac") as computed, self.assertRaises(keys.Busy):
            kdf.acquire.return_value = True
            keys._pbkdf2(b"k", b"s", 1, 32, wait=1.0)
        kdf.release.assert_called_once()
        computed.assert_not_called()

    def test_old_lookup_does_not_start_after_its_time(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)",
               keys._old_hash("fe_oldkey123"))
        clock = iter([100.0, 110.0])                                       # the first slot took all 10 s
        with mock.patch.object(keys.time, "monotonic", side_effect=lambda: next(clock)), \
                mock.patch.object(keys, "_pbkdf2", wraps=keys._pbkdf2) as old, \
                mock.patch.object(keys.hashlib, "pbkdf2_hmac") as computed, self.assertRaises(keys.Throttled):
            keys.lookup("fe_oldkey123", "x")
        self.assertEqual(old.call_count, 1)
        computed.assert_not_called()                                       # a free slot, but no time left

    def test_old_key_upgraded_by_another_request_while_this_one_waited(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        old = keys._old_hash("fe_oldkey123")
        for name, where, result in (("no slot for the lookup", "acquire", False), ("no slot for the hash", "hash", None)):
            with self.subTest(name):
                db.run("DELETE FROM api_keys")
                rid = db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)",
                             old)

                def upgraded_meanwhile(*a, rid=rid, result=result, **kw):  # the other request was faster
                    db.run("UPDATE api_keys SET fast=? WHERE id=?", keys.fast_hash("fe_oldkey123"), rid)
                    if result is None:
                        raise keys.Busy()
                    return result
                target = (keys._slow, "acquire") if where == "acquire" else (keys, "_old_hash")
                with mock.patch.object(*target, side_effect=upgraded_meanwhile):
                    self.assertEqual(keys.lookup("fe_oldkey123", "x")["who"], "Anna")      # no false 429

    def test_key_without_fast_hash_throttled_while_busy(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)",
               keys._old_hash("fe_oldkey123"))
        with mock.patch.object(keys._slow, "acquire", return_value=False), self.assertRaises(keys.Throttled):
            keys.lookup("fe_oldkey123", "x")

    def test_deleted_while_it_was_upgraded(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        rid = db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)",
                     keys._old_hash("fe_oldkey123"))
        real = keys.key_hash

        def revoked_meanwhile(key, **kw):
            db.run("DELETE FROM api_keys WHERE id=?", rid)                 # an admin deletes it during the slow hash
            return real(key)
        with mock.patch.object(keys, "key_hash", side_effect=revoked_meanwhile):
            self.assertIsNone(keys.lookup("fe_oldkey123", "x"))

    def test_old_sha256_entries_invalid(self):
        path = os.path.join(self.dir, "fooodie.db")
        c = sqlite3.connect(path)
        c.execute("CREATE TABLE api_schluessel (id INTEGER PRIMARY KEY, name TEXT, hash TEXT UNIQUE, wer TEXT, recht TEXT, "
                  "erstellt REAL, zuletzt REAL)")
        c.execute("INSERT INTO api_schluessel VALUES (1, 'Kurzbefehl', ?, 'Anna', 'voll', 1.0, NULL)",
                  (hashlib.sha256(b"api-key").hexdigest(),))
        c.execute("INSERT INTO api_schluessel VALUES (2, 'Gerät', ?, 'Anna', 'person', 1.0, NULL)",
                  (hashlib.sha256(b"device-key").hexdigest(),))
        c.commit()
        c.close()
        self.addCleanup(db.reconnect, ":memory:")
        db.reconnect(path)
        db.con()
        rows = db.rows("SELECT * FROM api_keys")
        self.assertEqual(len(rows), 1)                                     # device key gone (the card gets a new one)
        self.assertIn("invalid since 0.8.0", rows[0]["name"])
        self.assertFalse(any(keys.verify("api-key", r["hash"]) for r in db.rows("SELECT hash FROM api_keys")))
        self.assertIsNone(db.one("SELECT 1 FROM api_keys WHERE hash=?", hashlib.sha256(b"api-key").hexdigest()))
        self.assertEqual(migrate.old_key_hashes(db.con()), 0)              # only once

    def test_deleted_key_invalid_at_once(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
               keys.key_hash("fe_k1k1k1k1"), keys.fast_hash("fe_k1k1k1k1"))
        self.assertTrue(keys.lookup("fe_k1k1k1k1", "x"))
        db.run("DELETE FROM api_keys WHERE fast=?", keys.fast_hash("fe_k1k1k1k1"))
        keys.forget()
        self.assertIsNone(keys.lookup("fe_k1k1k1k1", "x"))

if __name__ == "__main__":
    unittest.main()
