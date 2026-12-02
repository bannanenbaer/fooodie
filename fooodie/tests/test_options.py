# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Settings in the app: one-time takeover from the HA configuration – never persist empty values if HA does not answer.
Confirming a device: the old key stays if it is valid, otherwise there is a new one."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import keys  # noqa: E402
import options  # noqa: E402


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
        self.assertEqual(json.load(open(self.path, encoding="utf-8"))["gemini_key"], "k")
        if os.name == "posix":
            self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)

    def test_supervisor_mute_nothing_persist(self):
        json.dump({}, open(self.old, "w"))                          # options.json is empty with an empty schema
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
        self.assertEqual(json.load(open(self.path, encoding="utf-8")), {"a": 1, "b": 2})


class Device(unittest.TestCase):
    def test_key_stays_or_becomes_renewed(self):
        os.environ.setdefault("FOOODIE_VOTERS", "Alex Example,Sam Example,Kim Example")
        import server
        import db as db
        db.reconnect(":memory:")
        who = os.environ["FOOODIE_VOTERS"].split(",")[0]
        h = server.Handler.__new__(server.Handler)
        h._ingress_who, h._safe_who = who, who
        k1 = h._api("POST", "/device", {}, {"who": who})["key"]
        self.assertEqual(h._api("POST", "/device", {}, {"who": who, "old": k1})["key"], k1)
        db.run("DELETE FROM api_keys WHERE hash=?", keys.key_hash(k1))     # deleted by the admin
        k2 = h._api("POST", "/device", {}, {"who": who, "old": k1})["key"]
        self.assertNotEqual(k1, k2)


if __name__ == "__main__":
    unittest.main()
