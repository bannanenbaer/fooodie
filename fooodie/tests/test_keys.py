# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Hashes of API and device keys (0.8.0): PBKDF2 with an app-wide pepper, cache, old SHA-256 entries invalid."""
import hashlib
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
        p = mock.patch.multiple(keys, PEPPER_PATH=self.path, _pepper=None)
        p.start()
        self.addCleanup(p.stop)
        e = mock.patch.dict(os.environ, {"FOOODIE_KEY_PEPPER": self.path})
        e.start()
        self.addCleanup(e.stop)
        keys.forget()
        self.addCleanup(keys.forget)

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
        self.assertTrue(keys.is_current(h))
        self.assertTrue(keys.verify("abc", h))
        self.assertFalse(keys.verify("abd", h))
        self.assertGreaterEqual(keys.PBKDF2_ITERATIONS, 600_000)

    def test_old_hash_still_accepted(self):
        old = hashlib.pbkdf2_hmac("sha256", b"abc", keys._load_pepper(), 200_000, 48).hex()
        self.assertTrue(keys.verify("abc", old))
        self.assertFalse(keys.verify("abd", old))
        self.assertFalse(keys.is_current(old))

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

    def test_short_pepper_is_replaced_and_kept(self):
        with open(self.path, "wb") as f:
            f.write(b"short")
        with mock.patch("builtins.print") as said:
            p = keys._load_pepper()
        self.assertEqual(len(p), 32)
        self.assertIn("too short", said.call_args_list[0][0][0])
        self.assertEqual(_read(self.path), p)                                # the new pepper is stored …
        self.assertEqual(_read(self.path + ".short"), b"short")             # … the damaged one kept, not deleted
        keys._pepper = None
        self.assertEqual(keys._load_pepper(), p)                             # and stays after a restart

    def test_short_pepper_without_storage(self):
        with open(self.path, "wb") as f:
            f.write(b"short")
        with mock.patch.dict(os.environ, {"FOOODIE_KEY_PEPPER": "", "SUPERVISOR_TOKEN": ""}), \
                mock.patch("builtins.print"):
            p = keys._load_pepper()
        self.assertEqual(len(p), 32)
        self.assertEqual(_read(self.path), b"short")                         # nothing written on a PC

    def test_short_pepper_cannot_be_moved(self):
        with open(self.path, "wb") as f:
            f.write(b"short")
        with mock.patch.object(keys.os, "replace", side_effect=OSError("read-only")), \
                mock.patch("builtins.print") as said:
            p = keys._load_pepper()
        self.assertEqual(len(p), 32)
        self.assertIn("could not be stored", said.call_args_list[-1][0][0])

    def test_short_pepper_of_another_thread_is_not_used(self):
        real_open = os.open

        def raced(path, flags, mode=0o777):
            with open(path, "wb") as f:
                f.write(b"short")
            return real_open(path, flags, mode)
        with mock.patch.object(keys.os, "open", side_effect=raced):
            p = keys._load_pepper()
        self.assertEqual(len(p), 32)

    def test_cache_bounded(self):
        hashes = {k: keys.key_hash(k) for k in "abcde"}
        keys.forget()
        with mock.patch.object(keys, "CACHE_SIZE", 3):
            for k in "abcde":
                keys.verify(k, hashes[k])
            self.assertEqual([k for k, _h in keys._cache], ["c", "d", "e"])
        with mock.patch.object(keys, "_argon2", wraps=keys._argon2) as calc:
            keys.verify("e", hashes["e"])
            self.assertEqual(calc.call_count, 0)                           # cached
        with mock.patch.object(keys.time, "time", return_value=time.time() + keys.CACHE_SECONDS + 1), \
                mock.patch.object(keys, "_argon2", wraps=keys._argon2) as calc:
            keys.verify("e", hashes["e"])
            self.assertEqual(calc.call_count, 1)                           # expired: computed again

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

    def test_argon2_hash_where_argon2_is_missing(self):
        from cryptography.exceptions import UnsupportedAlgorithm
        h = keys.key_hash("abc")
        keys.forget()
        with mock.patch.object(keys, "_argon2", side_effect=UnsupportedAlgorithm("no")), \
                mock.patch("builtins.print") as said:
            self.assertFalse(keys.verify("abc", h))
        self.assertIn("create it again", said.call_args[0][0])

    def test_upgrade_leaves_a_row_alone_that_changed_meanwhile(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        old = keys._old_hash("fe_oldkey123")
        rid = db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
                     old, keys.fast_hash("fe_oldkey123"))
        real = keys.key_hash

        def deleted_and_reused(key):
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
        running, most, gate = [0], [0], threading.Lock()
        from cryptography.hazmat.primitives.kdf import argon2

        class Slow:
            def __init__(self, **kw):
                pass

            def derive(self, key):
                with gate:
                    running[0] += 1
                    most[0] = max(most[0], running[0])
                time.sleep(0.05)
                with gate:
                    running[0] -= 1
                return bytes(32)
        with mock.patch.object(argon2, "Argon2id", Slow):
            threads = [threading.Thread(target=keys.key_hash, args=("k%d" % i,)) for i in range(6)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(most[0], 2)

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
        self.assertTrue(keys.verify("fe_oldkey123", old))                       # checked already (cached)
        with mock.patch.object(keys._slow, "acquire", return_value=False):
            self.assertEqual(keys.lookup("fe_oldkey123", "x")["who"], "Anna")    # valid, upgraded next time
        self.assertEqual(db.one("SELECT hash FROM api_keys")["hash"], old)

    def test_lookup_refuses_a_wrong_slow_hash(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        keys._fails.clear()
        self.addCleanup(keys._fails.clear)
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
               keys.key_hash("fe_otherkey99"), keys.fast_hash("fe_somekey123"))     # fast fits, slow hash does not
        self.assertIsNone(keys.lookup("fe_somekey123", "x"))
        self.assertEqual(len(keys._fails["x"]), 1)

    def test_lookup_throttled_while_busy(self):
        db.reconnect(":memory:")
        self.addCleanup(db.reconnect, ":memory:")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES ('t', ?, 'Anna', 'full', 1.0, ?)",
               keys.key_hash("fe_somekey123"), keys.fast_hash("fe_somekey123"))
        keys.forget()
        with mock.patch.object(keys._slow, "acquire", return_value=False), self.assertRaises(keys.Throttled):
            keys.lookup("fe_somekey123", "x")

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
