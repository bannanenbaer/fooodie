# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Device confirmation of dashboard cards without any login token: the card sends a one-time nonce through rest_command,
Home Assistant records who made that service call, Fooodie reads it from the call_service event."""
import threading
import time
import unittest
from unittest import mock

import ha_users
import plan

NONCE = "fn_" + "A1b2C3d4" * 4
USERS = [{"id": "u1", "name": "Alex Example"}, {"id": "sys", "name": "Supervisor", "system_generated": True}]


def event(nonce=NONCE, user_id="u1", domain="rest_command", key="data", service="fooodie_post", parent=None):
    return {"event_type": "call_service", "context": {"id": "c1", "user_id": user_id, "parent_id": parent},
            "data": {"domain": domain, "service": service, "service_data": {"path": "device", key: {"old": "", "nonce": nonce}}}}


class Caller(unittest.TestCase):
    def setUp(self):
        ha_users._calls.clear()
        p = mock.patch.object(ha_users, "user", return_value=USERS)
        p.start()
        self.addCleanup(p.stop)

    def test_card_call_names_the_person(self):
        self.assertTrue(ha_users.remember_call(event()))
        self.assertEqual(ha_users.caller(NONCE, wait=0), "Alex Example")

    def test_nonce_counts_once(self):
        ha_users.remember_call(event())
        self.assertEqual(ha_users.caller(NONCE, wait=0), "Alex Example")
        self.assertIsNone(ha_users.caller(NONCE, wait=0))

    def test_old_variable_names(self):
        self.assertTrue(ha_users.remember_call(event(key="daten")))
        self.assertEqual(ha_users.caller(NONCE, wait=0), "Alex Example")

    def test_service_data_that_is_no_dict(self):
        e = event()
        e["data"]["service_data"] = "device"
        self.assertFalse(ha_users.remember_call(e))

    def test_ignored_calls(self):
        self.assertFalse(ha_users.remember_call(event(domain="light")))
        self.assertFalse(ha_users.remember_call(event(service="fooodie_get")))            # only rest_command.fooodie_post
        self.assertFalse(ha_users.remember_call(event(service="other_command")))
        self.assertFalse(ha_users.remember_call(event(parent="automation-run")))         # automation/script context
        self.assertFalse(ha_users.remember_call(event(user_id=None)))          # automation/speaker: no person
        self.assertFalse(ha_users.remember_call(event(nonce="kurz")))
        self.assertFalse(ha_users.remember_call({"data": {"domain": "rest_command", "service_data": "x"}}))
        self.assertEqual(ha_users._calls, {})

    def test_one_user_cannot_fill_the_table(self):
        """F27: at most PER_USER open nonces per HA user, and only the device confirmation brings one."""
        for i in range(30):
            ha_users.remember_call(event(nonce="fn_flood%024d" % i, user_id="u-flood"))
        self.assertEqual(len(ha_users._calls), ha_users.PER_USER)
        self.assertTrue(ha_users.remember_call(event()))                     # everyone else still gets confirmed
        self.assertEqual(ha_users.caller(NONCE, wait=0), "Alex Example")
        other = event(nonce="fn_" + "Z9y8X7w6" * 4)
        other["data"]["service_data"]["path"] = "vote?lang=de"
        self.assertFalse(ha_users.remember_call(other))
        ok = event(nonce="fn_" + "Q1w2E3r4" * 4)
        ok["data"]["service_data"]["path"] = "device?lang=de"
        self.assertTrue(ha_users.remember_call(ok))

    def test_system_user_or_unknown_is_nobody(self):
        ha_users.remember_call(event(user_id="sys"))
        self.assertIsNone(ha_users.caller(NONCE, wait=0))
        ha_users.remember_call(event(user_id="unknown"))
        self.assertIsNone(ha_users.caller(NONCE, wait=0))

    def test_without_event_nobody(self):
        self.assertIsNone(ha_users.caller(NONCE, wait=0.1))
        self.assertIsNone(ha_users.caller("not a nonce", wait=0))

    def test_waits_for_the_event(self):
        threading.Timer(0.2, lambda: ha_users.remember_call(event())).start()
        self.assertEqual(ha_users.caller(NONCE, wait=2), "Alex Example")

    def test_old_entries_expire(self):
        ha_users._calls["fn_" + "x" * 30] = ("u1", time.time() - ha_users.KEEP - 1)
        ha_users.remember_call(event())
        self.assertNotIn("fn_" + "x" * 30, ha_users._calls)

    def test_nonce_expires_after_a_minute(self):
        ha_users.remember_call(event())
        ha_users._calls[NONCE] = ("u1", time.time() - ha_users.KEEP - 1)
        self.assertIsNone(ha_users.caller(NONCE, wait=0))

    def test_only_supervisor_websocket(self):
        for url in ("http://homeassistant:8123/api/websocket", "https://homeassistant:8123/api/websocket", "ws://example.org/"):
            with self.subTest(url):
                with self.assertRaises(ValueError):
                    ha_users._WS(url)


class DeviceEndpoint(unittest.TestCase):
    def setUp(self):
        import db
        import server
        db.reconnect(":memory:")
        self.server = server
        self.h = server.Handler.__new__(server.Handler)
        self.h._ingress_who, self.h._safe_who = None, None

    def test_card_through_home_assistant(self):
        self.h.client_address = (self.server.HA_CORE, 1234)
        with mock.patch.object(ha_users, "caller", return_value="Alex Example") as c:
            r = self.h._api("POST", "/device", {}, {"nonce": NONCE, "old": ""})
        c.assert_called_once_with(NONCE)
        self.assertEqual(r["who"], "Alex Example")
        self.assertTrue(r["key"].startswith("fp_"))

    def test_nonce_from_the_home_network_does_not_count(self):
        self.h.client_address = ("192.168.1.50", 1234)
        with mock.patch.object(ha_users, "caller", return_value="Alex Example") as c:
            with self.assertRaises(plan.Error):
                self.h._api("POST", "/device", {}, {"nonce": NONCE})
        c.assert_not_called()

    def test_login_token_is_ignored(self):
        self.h.client_address = (self.server.HA_CORE, 1234)
        with self.assertRaises(plan.Error):
            self.h._api("POST", "/device", {}, {"ha_token": "aaa.bbb.ccc"})


if __name__ == "__main__":
    unittest.main()
