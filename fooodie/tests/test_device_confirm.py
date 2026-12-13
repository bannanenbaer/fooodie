# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Device keys are retired: dashboard cards reach Fooodie through Ingress. /device issues no key and stores nothing,
and every device key left from earlier versions is removed at start."""
import secrets
import time
import unittest
from unittest import mock

import db
import ha_users
import keys

NONCE = "fn_" + "A1b2C3d4" * 4


def key_count():
    return db.one("SELECT COUNT(*) n FROM api_keys")["n"]


class DeviceEndpoint(unittest.TestCase):
    def setUp(self):
        import server
        db.reconnect(":memory:")
        self.server = server
        self.h = server.Handler.__new__(server.Handler)
        self.h._ingress_who, self.h._ingress_id, self.h._safe_who = None, None, None

    def test_sidebar_gets_no_key(self):
        self.h.client_address = (self.server.SUPERVISOR, 1234)
        self.h._ingress_who = self.h._safe_who = "Alex Example"
        r = self.h._api("POST", "/device", {}, {"old": "fp_old", "device": "tablet", "label": "iPad"})
        self.assertEqual(r, {"key": None, "who": "Alex Example"})
        self.assertEqual(key_count(), 0)

    def test_card_through_home_assistant_gets_no_key_and_no_error(self):
        self.h.client_address = (self.server.HA_CORE, 1234)
        r = self.h._api("POST", "/device", {}, {"nonce": NONCE, "old": "", "ha_token": "a.b.c"})
        self.assertEqual(r, {"key": None, "who": None})
        self.assertEqual(key_count(), 0)

    def test_home_network_gets_no_key_either(self):
        self.h.client_address = ("192.168.1.50", 1234)
        self.assertEqual(self.h._api("POST", "/device", {}, {"nonce": NONCE}), {"key": None, "who": None})
        self.assertEqual(key_count(), 0)

    def test_nonce_watcher_is_gone(self):
        for name in ("caller", "remember_call", "start_watching", "_watch_once", "_watch_loop", "_calls"):
            self.assertFalse(hasattr(ha_users, name), name)

    def test_only_supervisor_websocket(self):
        for url in ("http://homeassistant:8123/api/websocket", "https://homeassistant:8123/api/websocket", "ws://example.org/"):
            with self.subTest(url):
                with self.assertRaises(ValueError):
                    ha_users._WS(url)


class RetireDeviceKeys(unittest.TestCase):
    def setUp(self):
        import server
        db.reconnect(":memory:")
        self.server = server

    @staticmethod
    def add(who, permission):
        raw = "fp_" + secrets.token_urlsafe(16)
        db.run("INSERT INTO api_keys (name, hash, who, permission, created, fast) VALUES (?,?,?,?,?,?)",
               "Test", keys.key_hash(raw), who, permission, time.time(), keys.fast_hash(raw))
        return raw

    def test_removes_every_device_key_and_keeps_the_others(self):
        device = self.add("Alex", "person")
        self.add("Sam", "person")
        others = [self.add("Alex", "full"), self.add("", "read"), self.add("Alex", "shopping")]
        with mock.patch("builtins.print") as said, mock.patch.object(keys, "forget") as forget:
            self.assertEqual(self.server.retire_device_keys(), 2)
        forget.assert_called_once_with()
        said.assert_called_once()
        self.assertIn("2", said.call_args[0][0])
        self.assertEqual(sorted(r["permission"] for r in db.rows("SELECT permission FROM api_keys")),
                         ["full", "read", "shopping"])
        self.assertIsNone(keys.lookup(device))
        for raw in others:
            self.assertIsNotNone(keys.lookup(raw))

    def test_nothing_to_remove_says_nothing(self):
        self.add("Alex", "full")
        with mock.patch("builtins.print") as said:
            self.assertEqual(self.server.retire_device_keys(), 0)
        said.assert_not_called()
        self.assertEqual(key_count(), 1)


if __name__ == "__main__":
    unittest.main()
