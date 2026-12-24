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

    def post(self, c, path="/api/vote", changed=False):
        def route(c, *a):
            c.voice_changed = changed                   # what assist_answer marks after a checked run's change
            return {"ok": True}
        with mock.patch.object(api, "route", side_effect=route), mock.patch.object(api, "round_send") as sent:
            self.assertEqual(api.handle(c, "POST", path, {}, {})[0], 200)
        return sent.called

    def test_unverified_posts_send_nothing(self):
        self.assertFalse(self.post(api.Caller()))
        self.assertFalse(self.post(api.Caller(from_ha=True)))                 # HA's address alone proves nothing
        self.assertFalse(self.post(api.Caller(None, None, "Alex"), "/api/round"))

    def test_known_people_and_voice_runs_send(self):
        self.assertTrue(self.post(api.Caller(None, None, "Alex")))
        self.assertTrue(self.post(api.Caller("Alex", "u1")))
        self.assertTrue(self.post(api.Caller(from_ha=True), "/api/assist", changed=True))   # a checked run changed it
        self.assertFalse(self.post(api.Caller(from_ha=True), "/api/assist"))        # a refusal or a question: nothing
        self.assertFalse(self.post(api.Caller("Alex", "u1", from_ha=True), "/api/assist"))   # a key alone is not enough

    def test_only_a_checked_voice_change_marks_the_caller(self):
        c = api.Caller(from_ha=True)
        with mock.patch.object(api.assist, "answer", side_effect=lambda d, fill, speaker, changed: changed.append("swap")
                               or {"answer": "ok"}):
            self.assertEqual(api.assist_answer({"intent": "swap"}, c=c), {"answer": "ok"})
        self.assertTrue(c.voice_changed)
        with mock.patch.object(api.assist, "answer", return_value={"answer": "no"}):
            other = api.Caller(from_ha=True)
            api.assist_answer({"intent": "swap"}, c=other)
            self.assertFalse(other.voice_changed)
            api.assist_answer({"intent": "swap"})                             # the integration: no caller to mark
        changed = []
        with mock.patch.object(assist, "who_speaks", return_value=("no", None)):
            assist.answer({"intent": "swap", "language": "en"}, None, changed=changed)
        self.assertEqual(changed, [])                                           # refused: nothing changed
        rid = db.save_recipe({"title": "Dal", "ingredients": ["Linsen"], "steps": ["Kochen."]})
        day = assist.plan.iso(assist.plan.today())

        def swapped(*a):
            assist.plan.suggest(day, rid, assist.HOUSEHOLD, source="voice", ballot=False)
            return "Swapped."
        with mock.patch.object(assist, "who_speaks", return_value=("person", "Alex")), \
                mock.patch.object(assist, "swap", side_effect=swapped):
            assist.answer({"intent": "swap", "language": "en"}, None, changed=changed)
            self.assertEqual(changed, ["swap"])                                 # a new suggestion: changed
            assist.answer({"intent": "swap", "language": "en"}, None, changed=changed)
        self.assertEqual(changed, ["swap"])                                     # the same one again: nothing new
        with mock.patch.object(assist, "who_speaks", return_value=("person", "Alex")), \
                mock.patch.object(assist, "shopping", return_value="On the list."):
            assist.answer({"intent": "shopping", "language": "en"}, None, changed=changed)
        self.assertEqual(changed, ["swap"])                                     # the shopping list is no planning change
        with mock.patch.object(assist, "who_speaks", return_value=("person", "Alex")), \
                mock.patch.object(assist.plan, "ai_day", return_value={"days": []}):
            said = assist.answer({"intent": "swap", "day": "tomorrow", "language": "en"}, None, changed=changed)
        self.assertEqual(changed, ["swap"])                                     # nothing else found: nothing changed
        self.assertIn("anything else", said["answer"])                          # the same answer as before


class SwitchedOffAssistant(unittest.TestCase):
    def test_answers_without_asking_home_assistant_for_its_language(self):
        import i18n
        self.addCleanup(i18n.apply, None)
        with mock.patch.dict(settings.current, {"voice_assistant": "off", "language": "auto"}), \
                mock.patch.dict(os.environ, {"FOOODIE_LANGUAGE": "auto"}), \
                mock.patch.object(i18n, "_ha_language", side_effect=AssertionError("asked Home Assistant")):
            for language, word in ((None, "voice assistant"), ("de", "Sprachassistent"), ("xx", "voice assistant")):
                with self.subTest(language):
                    i18n.apply(None)
                    a = api.route(api.Caller(from_ha=True), "POST", "/assist", {}, {"intent": "week", "language": language})
                    self.assertIn(word, a["answer"])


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
        waiting = mock.patch.dict(settings._unsaved, clear=True)     # what a start without settings left to be stored
        waiting.start()
        self.addCleanup(waiting.stop)
        self.addCleanup(settings.current.clear)
        settings.current.update(voters=["Alex", "Kim"], read_only=[], admins=["Alex"])
        os.environ.update(FOOODIE_VOTERS="Alex,Kim", FOOODIE_READ_ONLY="")    # what the app uses: set from them

    def test_both_lists_refused(self):
        self.assertEqual(settings.in_both(["Alex", " Kim ", ""], ["Kim", "Guest"]), ["Kim"])
        self.assertEqual(settings.in_both("Alex", None), [])
        with self.assertRaisesRegex(ValueError, "Kim"):
            settings.apply({"read_only": ["Kim"]})
        with self.assertRaisesRegex(ValueError, "Kim"):
            settings.apply({"voters": ["Alex", "Kim"], "read_only": ["Kim"]})
        self.assertFalse(settings.apply({"read_only": ["Guest"]})["saved"])     # apart: fine
        with mock.patch("options.save", return_value=True) as stored:
            settings.apply({"read_only": ["Guest"]})
        self.assertEqual(stored.call_args[0][0], {"read_only": ["Guest"], "voters": ["Alex", "Kim"]})   # stored together
        settings.current.pop("voters")                    # configured outside the stored settings (the app's options)
        os.environ["FOOODIE_VOTERS"] = "Alex,Kim"
        with mock.patch("options.save", return_value=True) as stored:
            settings.apply({"read_only": ["Guest"]})
        self.assertEqual(stored.call_args[0][0]["voters"], ["Alex", "Kim"])   # the voters in force, never an empty list
        with self.assertRaisesRegex(ValueError, "Kim"):
            settings.apply({"read_only": ["Kim"]})                           # and checked against them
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
            self.assertTrue(entered.wait(5))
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
