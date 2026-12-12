# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Attack surface analysis of 2026-12-12: F201 (round refresh), F202 (voice input parsed late), F301 (voters and
read_only together), F302 (settings while HA's user list cannot be read)."""
import io
import os
import contextlib
import threading
import unittest
from unittest import mock

import api
import assist
import db as db
import options
import settings


class RoundRefresh(unittest.TestCase):
    """F201: only a POST of a known person (or a checked voice run) makes the TV reload."""
    def setUp(self):
        db.reconnect(":memory:")
        p = mock.patch.dict(api._round, {"active": True})
        p.start()
        self.addCleanup(p.stop)

    def post(self, c, path="/api/vote"):
        with mock.patch.object(api, "route", return_value={"ok": True}), mock.patch.object(api, "round_send") as sent:
            self.assertEqual(api.handle(c, "POST", path, {}, {})[0], 200)
        return sent.called

    def test_unverified_posts_send_nothing(self):
        self.assertFalse(self.post(api.Caller()))
        self.assertFalse(self.post(api.Caller(from_ha=True)))                 # HA's address alone proves nothing
        self.assertFalse(self.post(api.Caller(None, None, "Alex"), "/api/round"))

    def test_known_people_and_voice_runs_send(self):
        self.assertTrue(self.post(api.Caller(None, None, "Alex")))
        self.assertTrue(self.post(api.Caller("Alex", "u1")))
        with mock.patch.dict(settings.current, {"voice_assistant": "on"}):
            self.assertTrue(self.post(api.Caller(from_ha=True), "/api/assist"))   # checked by its voice run
        with mock.patch.dict(settings.current, {"voice_assistant": "off"}):
            self.assertFalse(self.post(api.Caller(from_ha=True), "/api/assist"))  # switched off: it changes nothing


class VoiceParsedLate(unittest.TestCase):
    """F202: the sentence is taken apart only after the voice run is checked."""
    def test_unverified_request_parses_nothing(self):
        with mock.patch.object(assist, "who_speaks", return_value=("no", None)), \
                mock.patch.object(assist, "_day_from_dish") as split:
            a = assist.answer({"intent": "meal", "dish": "lasagne on friday", "language": "en"}, None)
        split.assert_not_called()
        self.assertIn("only answers its voice assistant", a["answer"])

    def test_day_is_split_from_the_dish(self):
        self.assertEqual(assist._day_from_dish("lasagne on friday", "en"), ("on friday", "lasagne"))
        self.assertEqual(assist._day_from_dish("lasagne", "en"), ("", "lasagne"))
        with mock.patch.object(assist, "_day_from_dish", return_value=("", "lasagne")) as split, \
                mock.patch.object(assist, "server", return_value="Lasagne."):
            assist.answer({"intent": "meal", "dish": "lasagne", "language": "en"}, None, speaker=("household", None))
        split.assert_called_once_with("lasagne", "en")


class VotersAndReadOnly(unittest.TestCase):
    """F301: one name in both lists is refused when saved, and named in the log at start."""
    def setUp(self):
        env = mock.patch.dict(os.environ)                  # apply() also sets the environment: back afterwards
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(settings.current.clear)
        settings.current.update(voters=["Alex", "Kim"], read_only=[], admins=["Alex"])

    def test_both_lists_refused(self):
        self.assertEqual(settings.in_both(["Alex", " Kim ", ""], ["Kim", "Guest"]), ["Kim"])
        self.assertEqual(settings.in_both("Alex", None), [])
        with self.assertRaisesRegex(ValueError, "Kim"):
            settings.apply({"read_only": ["Kim"]})
        with self.assertRaisesRegex(ValueError, "Kim"):
            settings.apply({"voters": ["Alex", "Kim"], "read_only": ["Kim"]})
        self.assertFalse(settings.apply({"read_only": ["Guest"]})["saved"])     # apart: fine
        # two saves at once: the second checks against what the first stored, not against the lists before it
        settings.apply({"voters": ["Alex"], "read_only": ["Guest"]})
        entered, release, errors = threading.Event(), threading.Event(), []
        real_save = options.save

        def slow_save(checked):
            entered.set()
            release.wait(5)
            return real_save(checked)

        def second():
            try:
                settings.apply({"read_only": ["Kim"]})
            except ValueError as e:
                errors.append(e)
        with mock.patch("options.save", side_effect=slow_save):
            first = threading.Thread(target=settings.apply, args=({"voters": ["Alex", "Kim"]},))
            first.start()
            entered.wait(5)
            other = threading.Thread(target=second)
            other.start()
            other.join(0.3)
            self.assertTrue(other.is_alive())                                   # waits for the first save
            release.set()
            first.join(5)
            other.join(5)
        self.assertEqual(len(errors), 1)                                        # Kim cannot be in both lists
        self.assertNotIn("Kim", settings.value("read_only"))

    def test_named_at_start(self):
        with mock.patch("options.read", return_value={"voters": ["Alex", "Kim"], "read_only": ["Kim"]}), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            settings.load()
        self.assertIn("Kim", out.getvalue())
        with mock.patch("options.read", return_value={"voters": ["Alex"], "read_only": ["Kim"]}), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            settings.load()
        self.assertEqual(out.getvalue(), "")


class SettingsWithoutHaUsers(unittest.TestCase):
    """F302: HA's user list cannot be read – only the app's admins may configure, nobody while that list is empty."""
    def test_fail_closed(self):
        c = api.Caller("Alex", "u1")
        with mock.patch("ha_users.is_ha_admin", return_value=None):
            with mock.patch("plan.admins", return_value=[]):
                self.assertFalse(api.may_configure(c))
            with mock.patch("plan.admins", return_value=["Alex"]):
                self.assertTrue(api.may_configure(c))
                self.assertFalse(api.may_configure(api.Caller("Kim", "u2")))


if __name__ == "__main__":
    unittest.main()
