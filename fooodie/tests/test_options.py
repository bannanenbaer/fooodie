# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Settings in the app: one-time takeover from the HA configuration – never persist empty values if HA does not answer.
Confirming a device: the old key stays if it is valid, otherwise there is a new one."""
import json
import os
import pathlib
import tempfile
import time
import unittest
from unittest import mock

import keys
import options


class Takeover(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "settings.json")
        self.old = os.path.join(self.folder, "options.json")
        self._p = mock.patch.object(options, "PATH", self.path)
        self._p.start()
        self.addCleanup(self._p.stop)

    def test_supervisor_answers(self):
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), \
                mock.patch.object(options, "_from_supervisor", return_value={"voters": ["A"], "gemini_key": "k"}):
            self.assertEqual(options.read(self.old)["voters"], ["A"])
        self.assertEqual(json.loads(pathlib.Path(self.path).read_text(encoding="utf-8"))["gemini_key"], "k")
        if os.name == "posix":
            self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)

    def test_supervisor_mute_nothing_persist(self):
        pathlib.Path(self.old).write_text(json.dumps({}), encoding="utf-8")  # options.json is empty with an empty schema
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), mock.patch.object(options, "_from_supervisor", return_value=None):
            self.assertEqual(options.read(self.old), {})
        self.assertFalse(os.path.exists(self.path))                 # the next start tries again
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), \
                mock.patch.object(options, "_from_supervisor", return_value={"admins": ["A"]}):
            self.assertEqual(options.read(self.old), {"admins": ["A"]})
        self.assertTrue(os.path.exists(self.path))

    def test_save_added(self):
        with mock.patch.dict(os.environ, {"FOOODIE_SETTINGS": self.path}):
            options.save({"a": 1})
            options.save({"b": 2})
        self.assertEqual(json.loads(pathlib.Path(self.path).read_text(encoding="utf-8")), {"a": 1, "b": 2})


class Device(unittest.TestCase):
    def test_key_stays_or_becomes_renewed(self):
        os.environ.setdefault("FOOODIE_VOTERS", "Alex Example,Sam Example,Kim Example")
        import db as db
        import server
        db.reconnect(":memory:")
        who = os.environ["FOOODIE_VOTERS"].split(",")[0]
        h = server.Handler.__new__(server.Handler)
        h._ingress_who, h._safe_who = who, who
        k1 = h._api("POST", "/device", {}, {"who": who})["key"]
        self.assertEqual(h._api("POST", "/device", {}, {"who": who, "old": k1})["key"], k1)
        db.run("DELETE FROM api_keys WHERE fast=?", keys.fast_hash(k1))     # deleted by the admin
        k2 = h._api("POST", "/device", {}, {"who": who, "old": k1})["key"]
        self.assertNotEqual(k1, k2)

    def test_key_replaced_between_check_and_binding(self):
        os.environ.setdefault("FOOODIE_VOTERS", "Alex Example,Sam Example,Kim Example")
        import db as db
        import server
        db.reconnect(":memory:")
        who = os.environ["FOOODIE_VOTERS"].split(",")[0]
        h = server.Handler.__new__(server.Handler)
        h._ingress_who, h._safe_who = who, who
        k1 = h._api("POST", "/device", {}, {"who": who})["key"]
        real = keys.lookup

        def replaced(key, address=""):
            row = real(key, address)
            db.run("UPDATE api_keys SET fast='other' WHERE id=?", row["id"])     # another key has this id now
            return row
        with mock.patch.object(keys, "lookup", side_effect=replaced):
            k2 = h._api("POST", "/device", {}, {"who": who, "old": k1, "device": "tablet"})["key"]
        self.assertNotEqual(k1, k2)                                          # a new key instead of the old one
        self.assertIsNone(db.one("SELECT device FROM api_keys WHERE fast='other'")["device"])   # the other row untouched


    def test_key_that_expired_while_it_waited_is_not_kept(self):
        os.environ.setdefault("FOOODIE_VOTERS", "Alex Example,Sam Example,Kim Example")
        import db as db
        import server
        db.reconnect(":memory:")
        who = os.environ["FOOODIE_VOTERS"].split(",")[0]
        h = server.Handler.__new__(server.Handler)
        h._ingress_who, h._safe_who = who, who
        k1 = h._api("POST", "/device", {}, {"who": who})["key"]
        real, long_ago = keys.lookup, time.time() - (server.DEVICE_DAYS + 1) * 86400

        def expired_meanwhile(key, address=""):
            row = real(key, address)
            db.run("UPDATE api_keys SET last_used=?, created=? WHERE id=?", long_ago, long_ago, row["id"])
            return row                                                       # the snapshot is still young
        with mock.patch.object(keys, "lookup", side_effect=expired_meanwhile):
            k2 = h._api("POST", "/device", {}, {"who": who, "old": k1})["key"]
        self.assertNotEqual(k1, k2)                                          # a new key, not the expired one

    def test_device_key_renewed_meanwhile_is_kept(self):
        os.environ.setdefault("FOOODIE_VOTERS", "Alex Example,Sam Example,Kim Example")
        import db as db
        import server
        db.reconnect(":memory:")
        who = os.environ["FOOODIE_VOTERS"].split(",")[0]
        h = server.Handler.__new__(server.Handler)
        h._ingress_who, h._safe_who = who, who
        k1 = h._api("POST", "/device", {}, {"who": who, "device": "tablet"})["key"]
        real, long_ago = keys.lookup, time.time() - (server.DEVICE_DAYS + 1) * 86400

        def old_snapshot(key, address=""):
            return dict(real(key, address), last_used=long_ago, created=long_ago)   # expired as it was read …
        with mock.patch.object(keys, "lookup", side_effect=old_snapshot):         # … renewed since
            self.assertEqual(h._api("POST", "/device", {}, {"who": who, "old": k1, "device": "tablet"})["key"], k1)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys")["n"], 1)

    def test_old_key_without_fast_hash_stays(self):
        os.environ.setdefault("FOOODIE_VOTERS", "Alex Example,Sam Example,Kim Example")
        import db as db
        import server
        db.reconnect(":memory:")
        who = os.environ["FOOODIE_VOTERS"].split(",")[0]
        h = server.Handler.__new__(server.Handler)
        h._ingress_who, h._safe_who = who, who
        old = "fe_" + "o" * 43                                               # a device key from before 0.9.2
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('d', ?, ?, 'person', ?)",
               keys._old_hash(old), who, time.time())
        real, calls = keys._slow.acquire, []

        def busy_for_the_upgrade(*a, **kw):
            calls.append(kw)
            return real(*a, **kw) if len(calls) == 1 else False                 # busy: not upgraded this time
        with mock.patch.object(keys._slow, "acquire", side_effect=busy_for_the_upgrade):
            self.assertEqual(h._api("POST", "/device", {}, {"who": who, "old": old, "device": "tablet"})["key"], old)
        self.assertIn({"blocking": False}, calls)                           # the upgrade was tried, but busy
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys")["n"], 1)
        self.assertIsNotNone(db.one("SELECT device FROM api_keys")["device"])

    def test_old_key_upgraded_by_another_request_meanwhile(self):
        os.environ.setdefault("FOOODIE_VOTERS", "Alex Example,Sam Example,Kim Example")
        import db as db
        import server
        db.reconnect(":memory:")
        who = os.environ["FOOODIE_VOTERS"].split(",")[0]
        h = server.Handler.__new__(server.Handler)
        h._ingress_who, h._safe_who = who, who
        old = "fe_" + "u" * 43
        db.run("INSERT INTO api_keys (name, hash, who, permission, created) VALUES ('d', ?, ?, 'person', ?)",
               keys._old_hash(old), who, time.time())
        real = keys.lookup

        def upgraded_meanwhile(key, address=""):
            row = dict(real(key, address))
            self.assertEqual(db.one("SELECT fast FROM api_keys")["fast"], keys.fast_hash(old))    # upgraded …
            row["fast"], row["hash"] = None, keys._old_hash(old)             # … but this is the snapshot from before
            return row
        with mock.patch.object(keys, "lookup", side_effect=upgraded_meanwhile):
            self.assertEqual(h._api("POST", "/device", {}, {"who": who, "old": old})["key"], old)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM api_keys")["n"], 1)

if __name__ == "__main__":
    unittest.main()
