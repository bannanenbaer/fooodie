# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Hashes of API and device keys (0.8.0): PBKDF2 with an app-wide pepper, cache, old SHA-256 entries invalid."""
import hashlib
import os
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import db  # noqa: E402
import keys  # noqa: E402
import migrate  # noqa: E402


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
        self.assertEqual(h, keys.key_hash("abc"))                         # deterministic, spaces do not count
        self.assertEqual(len(h), 96)
        self.assertTrue(keys.is_current(h))
        pepper = _read(self.path)
        self.assertEqual(h, hashlib.pbkdf2_hmac("sha256", b"abc", pepper, keys.ITERATIONS, 48).hex())
        self.assertNotEqual(h, keys.key_hash("abd"))
        self.assertGreaterEqual(keys.ITERATIONS, 200_000)

    def test_pepper_created_once(self):
        keys.key_hash("x")
        first = _read(self.path)
        self.assertEqual(len(first), 32)
        if os.name == "posix":
            self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)
        keys._pepper = None                                                # as after a restart
        keys.forget()
        keys.key_hash("y")
        self.assertEqual(_read(self.path), first)
        h = keys.key_hash("x")
        keys._pepper = None
        keys.forget()
        self.assertEqual(keys.key_hash("x"), h)                            # same key, same hash after a restart

    def test_cache_bounded(self):
        with mock.patch.object(keys, "CACHE_SIZE", 3):
            for k in "abcde":
                keys.key_hash(k)
            self.assertEqual(list(keys._cache), ["c", "d", "e"])
        with mock.patch.object(keys.time, "time", return_value=time.time() + keys.CACHE_SECONDS + 1), \
                mock.patch.object(keys.hashlib, "pbkdf2_hmac", wraps=hashlib.pbkdf2_hmac) as calc:
            keys.key_hash("e")
            self.assertEqual(calc.call_count, 1)                           # expired: computed again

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
        rows = db.all("SELECT * FROM api_keys")
        self.assertEqual(len(rows), 1)                                     # device key gone (the card gets a new one)
        self.assertIn("invalid since 0.8.0", rows[0]["name"])
        self.assertIsNone(db.one("SELECT 1 FROM api_keys WHERE hash=?", keys.key_hash("api-key")))
        self.assertIsNone(db.one("SELECT 1 FROM api_keys WHERE hash=?", hashlib.sha256(b"api-key").hexdigest()))
        self.assertEqual(migrate.old_key_hashes(db.con()), 0)              # only once

    def test_deleted_key_invalid_at_once(self):
        db.reconnect(":memory:")
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('t', ?, 'Anna', 'full', 1.0)",
               keys.key_hash("k1"))
        self.assertTrue(db.one("SELECT 1 FROM api_keys WHERE hash=?", keys.key_hash("k1")))
        db.run("DELETE FROM api_keys WHERE hash=?", keys.key_hash("k1"))
        keys.forget()
        self.assertIsNone(db.one("SELECT 1 FROM api_keys WHERE hash=?", keys.key_hash("k1")))


if __name__ == "__main__":
    unittest.main()
