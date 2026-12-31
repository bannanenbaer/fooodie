# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""A kitchen timer that rings is announced through Home Assistant: speakers, an own script, a critical push."""
import functools
import itertools
import os
import threading
import time
import unittest
from unittest import mock

import announce
import api
import db as db
import ha
import plan
import settings

A, K = "Alex Example", "Kiosk Tablet"


class Announce(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.old = dict(settings.current)
        settings.current.clear()
        self.calls = []
        self.states = {}
        patches = [mock.patch("ha.available", return_value=True),
                   mock.patch("ha.call_service",
                              side_effect=lambda d, s, data=None, **_kw: self.calls.append((d, s, data))),
                   mock.patch("ha.state", side_effect=lambda e: self.states.get(e)),
                   mock.patch("ha.call", return_value=[{"entity_id": "media_player.kitchen"}, {"entity_id": "tts.google"}])]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        settings.current.clear()
        settings.current.update(self.old)

    def test_off_by_default_and_without_home_assistant(self):
        self.assertFalse(settings.value("timer_announce"))
        settings.current["timer_speakers"] = ["media_player.kitchen=40"]
        self.assertEqual(announce.jobs({"label": "Pasta"}), [])                  # switched off: nothing
        settings.current["timer_announce"] = True
        with mock.patch("ha.available", return_value=False):
            self.assertEqual(announce.jobs({"label": "Pasta"}), [])

    def test_pairs_and_text(self):
        self.assertEqual(announce._pairs(["a=40", "b=x", " =3", "c=500", "d=0"]), [("a", 0.4), ("b", 0.5), ("c", 1.0), ("d", 0.01)])
        self.assertIn("Pasta", announce.text({"label": "Pasta"}))
        self.assertNotEqual(announce.text({"label": "Pasta", "late": True}), announce.text({"label": "Pasta"}))   # says it is late
        self.assertTrue(announce.text({}))                                       # no label: “Kitchen timer”

    def test_engine_chosen_first_or_none(self):
        settings.current["timer_tts"] = "tts.piper"
        self.assertEqual(announce.engine(), "tts.piper")
        settings.current["timer_tts"] = ""
        self.assertEqual(announce.engine(), "tts.google")
        with mock.patch("ha.call", return_value=[{"entity_id": "light.x"}]):
            self.assertIsNone(announce.engine())

    def test_speaker_volume_is_set_back(self):
        self.states["media_player.kitchen"] = {"state": "playing", "attributes": {"volume_level": 0.2}}
        clock = iter([0, 0, 1, 1, 100])                  # starts at once, plays once, then the time is up
        self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google", sleep=lambda s: None, clock=lambda: next(clock)), True)
        self.assertEqual([c[1] for c in self.calls], ["volume_set", "speak", "volume_set"])
        self.assertEqual(self.calls[0][2]["volume_level"], 0.6)
        self.assertEqual(self.calls[1][2], {"entity_id": "tts.google", "media_player_entity_id": "media_player.kitchen", "message": "Pasta"})
        self.assertEqual(self.calls[2][2]["volume_level"], 0.2)                  # as it was before

    def test_fooodie_ends_while_a_speaker_speaks(self):
        """Its volume goes back at once, the one waiting behind it says nothing, and later ones speak again."""
        self.addCleanup(announce.begin)
        self.enterContext(mock.patch.dict(announce._waiting, clear=True))       # (what other tests left)
        kitchen = {"state": "playing", "attributes": {"volume_level": 0.2}}
        self.states["media_player.kitchen"] = kitchen
        settings.current.update({"timer_announce": True, "timer_speakers": ["media_player.kitchen=60"],
                                 "timer_tts": "tts.google"})
        announce.rung({"label": "Pasta"})
        announce.rung({"label": "Rice"})
        end = time.monotonic() + 5
        while len(self.calls) < 2 and time.monotonic() < end:
            time.sleep(0.01)
        began = time.monotonic()
        announce.stop(5)
        self.assertLess(time.monotonic() - began, 4)
        self.assertEqual([(c[1], c[2].get("volume_level")) for c in self.calls],
                         [("volume_set", 0.6), ("speak", None), ("volume_set", 0.2)])
        self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google"), False)
        with mock.patch.dict(announce._waiting, {"media_player.stuck": 1}):
            announce.stop(0.1)                                              # one that hangs is not waited for
        announce.begin()
        kitchen["state"] = "idle"
        with mock.patch.object(announce, "STARTING_AT_MOST", 0):
            self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google"), True)

    def test_fooodie_ends_while_the_speech_is_still_being_made(self):
        """The one who waits for it does not get to set the volume back in time: the end does it."""
        self.addCleanup(announce.begin)
        self.states["media_player.kitchen"] = {"state": "idle", "attributes": {"volume_level": 0.2}}
        asked, made, calls = threading.Event(), threading.Event(), []

        def call(_domain, service, data, **_kw):
            calls.append((service, data.get("volume_level")))
            if service == "speak":
                asked.set()
                made.wait(5)
        with mock.patch.dict(announce._waiting, clear=True), mock.patch.object(ha, "call_service", call):
            t = threading.Thread(target=announce.speak, args=("media_player.kitchen", 0.6, "Pasta", "tts.google"))
            t.start()
            self.assertTrue(asked.wait(5))
            announce.stop(0)
            self.assertEqual(calls, [("volume_set", 0.6), ("speak", None), ("volume_set", 0.2)])
            self.states["media_player.kitchen"]["attributes"]["volume_level"] = 0.35      # somebody turns it now
            made.set()
            t.join(5)
        self.assertEqual((calls[3:], announce._loud), ([], {}))                           # … and that stays

    def test_a_speaker_that_gets_louder_only_after_the_reset(self):
        """It is quiet again before anything is said: Fooodie may be gone before the speech is over."""
        self.addCleanup(announce.begin)
        self.states["media_player.kitchen"] = {"state": "idle", "attributes": {"volume_level": 0.2}}
        volumes = []

        def call(_domain, _service, data, **_kw):
            if data.get("volume_level") == 0.6:
                announce.stop(0)                                              # Home Assistant takes its time
            volumes.append(data.get("volume_level"))
        with mock.patch.dict(announce._waiting, clear=True), mock.patch.object(ha, "call_service", call):
            self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google"), False)
        self.assertEqual((volumes, announce._loud), ([0.2, 0.6, 0.2], {}))

    def test_such_a_speaker_is_left_to_the_end_when_its_reset_fails(self):
        self.addCleanup(announce.begin)
        self.states["media_player.kitchen"] = {"state": "idle", "attributes": {"volume_level": 0.2}}
        volumes = []

        def call(_domain, _service, data, **_kw):
            volumes.append(data["volume_level"])
            announce.ending()
            if len(volumes) == 2:
                raise OSError("away")
        with mock.patch.dict(announce._waiting, clear=True), mock.patch.object(ha, "call_service", call):
            self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google"), False)
            announce.stop(0)
        self.assertEqual((volumes, announce._loud), ([0.6, 0.2, 0.2], {}))

    def test_refused_while_fooodie_ends_and_running_again_at_once(self):
        """The worker began only while it ended; the reload is quicker than the note that this was the reason."""
        self.addCleanup(announce.begin)
        self.addCleanup(db.run, "DELETE FROM timers")
        db.run("INSERT INTO timers (label, seconds, end_ts, created) VALUES ('Pasta', 1, 1, 0)")

        def refused():
            said = announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google")
            announce.begin()
            return said
        waiting = []
        with mock.patch.object(announce, "jobs", return_value=[("media_player.kitchen", refused)]):
            announce.timers.check(100, lambda timer: announce.rung(timer, start=waiting.append))
        announce.ending()
        waiting[0]()
        self.assertEqual(self.calls, [])
        self.assertEqual([announce.timers.check(100) for _round in range(2)], [1, 0])

    def test_a_job_given_up_keeps_the_run_it_was_given_up_in(self):
        """A worker that finds it in its queue after the reload does not make it one of the new run."""
        self.addCleanup(announce.begin)
        result = {"run": announce._run_now(), "given_up": True}
        announce.ending()
        announce.begin()
        self.assertIs(announce._begin(result), False)
        announce._failed(result)
        self.assertIs(result["ending"], True)

    def test_running_again_before_such_a_speaker_is_quiet(self):
        """Nothing is said, the timer rings again; a volume that could not be set back is not kept for later."""
        self.addCleanup(announce.begin)
        self.addCleanup(db.run, "DELETE FROM timers")
        self.states["media_player.kitchen"] = {"state": "idle", "attributes": {"volume_level": 0.2}}
        speaks = functools.partial(announce.speak, "media_player.kitchen", 0.6, "Pasta", "tts.google")
        for begins, fails in ((0.6, False), (0.6, True), (0.2, False), (0.2, True)):   # while it gets louder, or quiet
            db.run("DELETE FROM timers")
            db.run("INSERT INTO timers (label, seconds, end_ts, created) VALUES ('Pasta', 1, 1, 0)")
            calls = []

            def call(_domain, service, data, begins=begins, fails=fails, calls=calls, **_kw):
                calls.append((service, data.get("volume_level")))
                if calls[-1][1] == 0.6:
                    announce.ending()
                if calls[-1][1] == begins:
                    announce.begin()
                if calls[-1][1] == 0.2 and fails:
                    raise OSError("away")
            with self.subTest(begins=begins, fails=fails), mock.patch.object(ha, "call_service", call), \
                    mock.patch.object(announce, "jobs", return_value=[("media_player.kitchen", speaks)]):
                announce.timers.check(100, lambda timer: announce.rung(timer, start=lambda run: run()))
                self.assertEqual(calls, [("volume_set", 0.6), *[("volume_set", 0.2)] * (2 if fails else 1)])
                self.assertEqual(announce._loud, {})
                self.assertEqual([announce.timers.check(100) for _round in range(2)], [1, 0])

    def test_a_volume_the_end_could_not_set_back(self):
        """The speaker does it itself when the speech is over – unless somebody has set another volume since. Also when
        Fooodie has started again meanwhile; the volume of a speaker that no longer speaks is forgotten then."""
        self.addCleanup(announce.begin)
        kitchen = {"state": "idle", "attributes": {"volume_level": 0.2}}
        self.states["media_player.kitchen"] = kitchen
        self.enterContext(mock.patch.dict(announce._waiting, clear=True))
        self.enterContext(mock.patch.object(announce, "STARTING_AT_MOST", 0))
        reset = ("volume_set", 0.2)
        for now, late in ((0.6, [reset]), (0.2, [reset]), (None, [reset]), (0.35, []), (0.25, [])):
            asked, made, calls = threading.Event(), threading.Event(), []

            def call(_domain, service, data, asked=asked, made=made, calls=calls, **_kw):
                calls.append((service, data.get("volume_level")))
                if service == "speak":
                    asked.set()
                    made.wait(5)
                elif calls.count(reset) == 1 and calls[-1] == reset:
                    raise OSError("away")
            kitchen["attributes"]["volume_level"] = 0.2
            with self.subTest(now=now), mock.patch.object(ha, "call_service", call):
                t = threading.Thread(target=announce.speak, args=("media_player.kitchen", 0.6, "Pasta", "tts.google"))
                t.start()
                self.assertTrue(asked.wait(5))
                announce.stop(0)
                announce._loud["media_player.gone"] = announce._Loud(0.4, 0.6)
                announce.begin()
                self.assertEqual(list(announce._loud), ["media_player.kitchen"])
                kitchen["attributes"]["volume_level"] = now
                made.set()
                t.join(5)
                self.assertEqual((calls, announce._loud), ([("volume_set", 0.6), ("speak", None), reset, *late], {}))

    def test_somebody_sets_a_volume_while_the_end_tries_in_vain(self):
        """speak() waits for that try, and only then looks whether somebody has."""
        self.states["media_player.kitchen"] = {"state": "idle", "attributes": {"volume_level": 0.6}}
        trying, fails, calls = threading.Event(), threading.Event(), []

        def call(*_call, **_kw):
            calls.append(True)
            trying.set()
            fails.wait(5)
            raise OSError("away")
        noted = announce._Loud(0.2, 0.6)
        with mock.patch.dict(announce._loud, {"media_player.kitchen": noted}, clear=True), \
                mock.patch.object(ha, "call_service", call):
            end = threading.Thread(target=announce._set_back, args=("media_player.kitchen",))
            end.start()
            self.assertTrue(trying.wait(5))
            speaker = threading.Thread(target=announce._set_back, args=("media_player.kitchen",))
            speaker.start()
            self.states["media_player.kitchen"]["attributes"]["volume_level"] = 0.35
            fails.set()
            end.join(5)
            speaker.join(5)
            self.assertEqual((calls, announce._loud), ([True], {}))

    def test_a_volume_nobody_can_ask_for_goes_back(self):
        """The end could not set it back, and the state cannot be read either."""
        noted = announce._Loud(0.2, 0.6, failed=True)
        with mock.patch.dict(announce._loud, {"media_player.kitchen": noted}, clear=True), \
                mock.patch.object(ha, "state", side_effect=RuntimeError("closed")):
            self.assertIs(announce._set_back("media_player.kitchen"), True)
        self.assertEqual([c[1] for c in self.calls], ["volume_set"])

    def test_an_error_while_waiting_for_the_end_of_the_speech(self):
        """It was announced all the same, and the volume goes back."""
        states = iter([{"state": "idle", "attributes": {"volume_level": 0.2}}] * 2)
        with mock.patch.object(ha, "state", lambda _entity: next(states)):        # then StopIteration, unlike ha.ERRORS
            self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google"), True)
        self.assertEqual([c[1] for c in self.calls], ["volume_set", "speak", "volume_set"])

    def test_a_volume_that_could_not_be_set_back_is_forgotten_unless_fooodie_ends(self):
        """Days later the end of Fooodie would overwrite what somebody has set since."""
        self.addCleanup(announce.begin)
        self.enterContext(mock.patch.dict(announce._waiting, clear=True))
        self.enterContext(mock.patch.object(announce, "STARTING_AT_MOST", 0))
        self.states["media_player.kitchen"] = {"state": "idle", "attributes": {"volume_level": 0.2}}
        for ends in (False, True):                       # the second try is its own, or that of the end
            announce.begin()
            calls = []

            def call(_domain, service, data, ends=ends, calls=calls, **_kw):
                calls.append((service, data.get("volume_level")))
                if service == "speak" and ends:
                    announce.ending()
                if calls[-1] == ("volume_set", 0.2):
                    raise OSError("away")
            with self.subTest(ends=ends), mock.patch.object(ha, "call_service", call):
                # announced all the same: the timer does not ring again for it
                self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google"), True)
                announce.stop(0)
                self.assertEqual(calls.count(("volume_set", 0.2)), 2)
                announce.begin()                                             # loaded again, and ended days later
                announce.stop(0)
                self.assertEqual(calls.count(("volume_set", 0.2)), 2)

    def test_no_timer_rings_unheard_while_fooodie_ends(self):
        self.addCleanup(announce.begin)
        with mock.patch.object(announce.timers, "check") as check:
            announce.timers.loop(sleep=lambda _s: announce.ending(), ended=announce.is_ending)
        self.assertEqual(check.call_count, 1)

    def test_fooodie_ends_just_before_a_speaker_gets_louder(self):
        self.addCleanup(announce.begin)

        def state(_entity):
            announce.ending()
            return {"state": "idle", "attributes": {"volume_level": 0.2}}
        with mock.patch.object(ha, "state", state):
            self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google"), False)
        self.assertEqual((self.calls, announce._loud), ([], {}))

    def test_fooodie_ends_just_before_a_speaker_without_a_volume_speaks(self):
        self.addCleanup(announce.begin)

        def state(_entity):
            announce.ending()
            return {"state": "off", "attributes": {}}
        with mock.patch.object(ha, "state", state):
            self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google"), False)
        self.assertEqual((self.calls, announce._loud), ([], {}))

    def test_a_volume_turned_just_before_fooodie_ends_stays(self):
        self.addCleanup(announce.begin)
        volumes = iter([0.2, 0.2, 0.6, 0.6, 0.35])       # reachable, before, it begins, it speaks, somebody turned it

        def wait(_seconds):
            announce.ending()

        def state(_entity):
            return {"state": "playing", "attributes": {"volume_level": next(volumes)}}
        with mock.patch.object(ha, "state", state):
            self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google", sleep=wait), True)
        self.assertEqual([c[1] for c in self.calls], ["volume_set", "speak"])

    def test_a_speaker_too_slow_for_the_first_try_does_not_stay_loud(self):
        self.states["media_player.kitchen"] = {"state": "idle", "attributes": {"volume_level": 0.2}}
        volumes = []

        def call(_domain, service, data, **_kw):
            if service == "volume_set":
                volumes.append(data["volume_level"])
                if len(volumes) == 2:
                    raise TimeoutError
        with mock.patch.object(ha, "call_service", call), mock.patch.object(announce, "STARTING_AT_MOST", 0):
            self.assertIs(announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google"), True)
        self.assertEqual((volumes, announce._loud), ([0.6, 0.2, 0.2], {}))

    def test_no_reset_takes_effect_after_the_end(self):
        """Fooodie may run again then: each try has to be over by the time stop() returns."""
        self.addCleanup(announce.begin)
        left = []
        noted = {"media_player.kitchen": announce._Loud(0.2, 0.6)}
        with mock.patch.object(ha, "call_service", lambda *_call, until: left.append(until - time.monotonic())), \
                mock.patch.dict(announce._waiting, clear=True):
            long_ago = functools.partial(announce._ended.__setitem__, 0, time.monotonic() - 60)
            for before in (lambda: None, announce.ending, long_ago):         # running, ending, and still ending
                before()
                with mock.patch.dict(announce._loud, noted, clear=True):
                    announce._set_back("media_player.kitchen")
            with mock.patch.dict(announce._loud, noted, clear=True):
                announce.stop(0)
            with mock.patch.dict(announce._loud, noted, clear=True):
                announce._set_back("media_player.kitchen", until=0)          # it waited too long for another try
        self.assertLess(left.pop(), 0)
        for seconds, most in zip(left, (8, 8, 0.8, 0.8), strict=True):
            self.assertTrue(most - 0.5 < seconds < most + 0.01, left)
        self.assertLess(announce.RESET_AT_MOST, announce.RESET_UNTIL)

    def test_the_end_waits_for_a_slow_reset(self):
        self.addCleanup(announce.begin)
        done = []

        def slow(*_call, until):
            self.assertGreater(until - time.monotonic(), 1.3)
            time.sleep(1.3)
            done.append(True)
        with mock.patch.dict(announce._waiting, clear=True), mock.patch.object(ha, "call_service", slow), \
                mock.patch.dict(announce._loud, {"media_player.kitchen": announce._Loud(0.2, 0.6)}, clear=True):
            with mock.patch.object(announce, "RESET_UNTIL", 3):
                announce.stop(0)
            self.assertEqual(done, [True])

    def test_a_timer_nobody_was_told_of_because_fooodie_ended_rings_after_the_next_start(self):
        """… but not one that was announced somewhere, was stopped, or could not be announced while Fooodie runs."""
        self.addCleanup(announce.begin)
        away, told = (lambda: False), (lambda: True)
        for ends, does, stopped, again in ((True, [away, away], False, True), (True, [away, told], False, False),
                                           (True, [away], True, False), (False, [away], False, False)):
            with self.subTest(ends=ends, stopped=stopped, jobs=len(does)):
                announce.begin()
                tid = db.run("INSERT INTO timers (label, seconds, end_ts, created, every, times) "
                             "VALUES ('Pasta', 1, 1, 0, 60, 3)")
                self.addCleanup(db.run, "DELETE FROM timers")
                if ends:
                    announce.ending()

                def rung(timer, stopped=stopped):
                    if stopped:
                        announce.timers.stop("Alex", timer["id"])
                    announce.rung(timer, start=lambda run: run())
                todo = [("script.%d" % i, f) for i, f in enumerate(does)]
                with mock.patch.object(announce, "jobs", return_value=todo):
                    self.assertEqual(announce.timers.check(100, rung), 1)
                heard = []
                self.assertEqual(announce.timers.check(100, heard.append), int(again))      # after the next start
                r = db.one("SELECT * FROM timers WHERE id=?", tid)
                self.assertEqual([x["id"] for x in heard], [tid] if again else [])
                self.assertEqual(r["every"], None if again else 60)
                # its next time, once
                self.assertEqual(db.one("SELECT COUNT(*) n FROM timers WHERE series=?", tid)["n"], 1)
                db.run("DELETE FROM timers")

    def test_the_last_announcement_not_even_handed_over_puts_the_timer_back_once(self):
        """The first one fails while the second is still to come, which then finds no place or no worker."""
        self.addCleanup(announce.begin)

        def none_left(_run):
            raise RuntimeError("no thread")
        for full in (True, False):
            with self.subTest(full=full):
                announce.begin()
                tid = db.run("INSERT INTO timers (label, seconds, end_ts, created) VALUES ('Pasta', 1, 1, 0)")
                announce.ending()
                starts = iter([lambda run: run(), none_left])
                todo = [("script.a", lambda: False), ("script.b", lambda: True)]
                waiting = {"script.b": announce.timers.MAX_RUNNING if full else 0}
                with mock.patch.object(announce, "jobs", return_value=todo), \
                        mock.patch.dict(announce._waiting, waiting, clear=True), \
                        mock.patch.object(announce.timers, "untold", wraps=announce.timers.untold) as again:
                    announce.timers.check(
                        100, lambda timer, starts=starts: announce.rung(timer, start=lambda run: next(starts)(run)))
                again.assert_called_once_with(tid)
                self.assertEqual([announce.timers.check(100) for _round in range(2)], [1, 0])
                db.run("DELETE FROM timers")

    def test_two_announcements_failing_at_once_put_the_timer_back_once(self):
        self.addCleanup(announce.begin)
        announce.ending()
        results = [{"ok": False, "ending": True}, {"ok": False, "ending": False}]
        with mock.patch.object(announce.timers, "untold") as again:
            announce._over({"id": 7}, results)
            announce._over({"id": 7}, results)
        again.assert_called_once_with(7)

    def test_everybody_is_told_also_when_the_first_one_is_done_at_once(self):
        told = []
        todo = [("script.%d" % i, functools.partial(told.append, i)) for i in range(3)]
        with mock.patch.object(announce, "jobs", return_value=todo):
            self.assertEqual(len(announce.rung({"id": 7}, start=lambda run: run())), 3)
        self.assertEqual(told, [0, 1, 2])

    def test_reloaded_before_the_last_announcement_failed(self):
        """The first one was refused because Fooodie ended; the second one hangs until it runs again."""
        self.addCleanup(announce.begin)
        db.run("INSERT INTO timers (label, seconds, end_ts, created) VALUES ('Pasta', 1, 1, 0)")
        self.addCleanup(db.run, "DELETE FROM timers")
        waiting = []
        todo = [("script.a", lambda: False), ("script.b", lambda: False)]
        with mock.patch.object(announce, "jobs", return_value=todo):
            announce.timers.check(100, lambda timer: announce.rung(timer, start=waiting.append))
        announce.ending()
        waiting[0]()
        announce.begin()
        waiting[1]()
        self.assertEqual([announce.timers.check(100) for _round in range(2)], [1, 0])

    def test_a_timer_whose_announcement_cannot_be_looked_up_rings_after_the_next_start(self):
        """… when Fooodie ends just then; while it runs, the cards ring it."""
        self.addCleanup(announce.begin)
        for ends, again in ((True, 1), (False, 0)):
            with self.subTest(ends=ends), mock.patch("traceback.print_exc"), \
                    mock.patch.object(announce, "jobs", side_effect=OSError("database is locked")):
                announce.begin()
                db.run("INSERT INTO timers (label, seconds, end_ts, created) VALUES ('Pasta', 1, 1, 0)")
                if ends:
                    announce.ending()
                self.assertEqual(announce.timers.check(100, announce.rung), 1)
                self.assertEqual(announce.timers.check(100), again)
                db.run("DELETE FROM timers")

    def test_a_slow_speaker_is_waited_for_before_the_volume_goes_back(self):
        states = iter([{"state": "idle"}, {"state": "idle", "attributes": {"volume_level": 0.2}}, {"state": "idle"}, {"state": "playing"},
                       {"state": "playing"}, {"state": "idle"}])
        clock = iter([0, 1, 2, 3, 4, 5, 6])
        with mock.patch("ha.state", side_effect=lambda e: next(states)):
            announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google", sleep=lambda s: None, clock=lambda: next(clock))
        self.assertEqual([c[1] for c in self.calls], ["volume_set", "speak", "volume_set"])
        clock = iter([0, 100, 100, 200])                 # never starts: given up after a while, the volume goes back
        with mock.patch("ha.state", return_value={"state": "idle", "attributes": {"volume_level": 0.2}}):
            announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google", sleep=lambda s: None, clock=lambda: next(clock))
        self.assertEqual(self.calls[-1][2]["volume_level"], 0.2)

    def test_music_playing_before_is_not_taken_for_the_announcement(self):
        music = {"state": "playing", "attributes": {"volume_level": 0.2, "media_content_id": "radio"}}
        speaking = {"state": "playing", "attributes": {"media_content_id": "tts-pasta"}}
        buffering = {"state": "buffering", "attributes": {}}              # no content named: not the start yet
        # reachable, before; buffering, the music again, then the announcement, then the music back
        states = iter([music, music, buffering, music, speaking, speaking, music])
        clock = iter([0, 1, 2, 3, 4, 5, 6, 7])
        sleeps = []
        with mock.patch("ha.state", side_effect=lambda e: next(states)):
            announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google", sleep=sleeps.append, clock=lambda: next(clock))
        self.assertEqual([c[1] for c in self.calls], ["volume_set", "speak", "volume_set"])
        self.assertEqual(self.calls[-1][2]["volume_level"], 0.2)          # back as soon as the music is
        self.assertEqual(len(sleeps), 3)                                   # waited for the start (twice), and while it spoke

    def test_an_announcement_over_the_music_without_new_content_is_not_cut_short(self):
        music = {"state": "playing", "attributes": {"volume_level": 0.2, "media_content_id": "radio"}}
        with mock.patch("ha.state", return_value=music):             # the content never changes (an overlay)
            clock = iter([0, 4, 8, 12, 12, 20, 50])
            sleeps = []
            announce.speak("media_player.kitchen", 0.6, "Pasta", "tts.google", sleep=sleeps.append, clock=lambda: next(clock))
        self.assertEqual([c[1] for c in self.calls], ["volume_set", "speak", "volume_set"])
        self.assertEqual(len(sleeps), 3)          # two while no start was seen, then while it plays – the full time

    def test_each_speaker_has_a_worker_of_its_own(self):
        kitchen = announce._speaker_pool("media_player.kitchen")
        self.assertIs(announce._speaker_pool("media_player.kitchen"), kitchen)
        self.assertIsNot(announce._speaker_pool("media_player.living"), kitchen)
        settings.current.update({"timer_announce": True, "timer_speakers": ["media_player.kitchen=40", "media_player.living=40"]})
        go = threading.Event()
        order = []

        def slow(entity, *a, **k):
            order.append(entity)
            if entity == "media_player.kitchen":
                go.wait(5)                                # the kitchen speaks for a long time …
            return True
        with mock.patch.object(announce, "reachable", return_value=True), mock.patch.object(announce, "speak", side_effect=slow):
            announce.rung({"label": "x"})
            announce.rung({"label": "y"})                 # a second timer on the same speakers
            deadline = time.monotonic() + 5
            while order.count("media_player.living") < 2 and time.monotonic() < deadline:
                time.sleep(0.01)
            living = order.count("media_player.living")   # … the other speaker is not held up by it
            go.set()
            announce._speaker_pool("media_player.kitchen").submit(lambda: None).result(5)
        self.assertEqual((living, order.count("media_player.kitchen")), (2, 2))

    def test_a_speaker_home_assistant_cannot_reach_is_left_alone(self):
        self.states["media_player.ipad"] = {"state": "unavailable", "attributes": {"volume_level": 0.2}}
        self.assertIs(announce.speak("media_player.ipad", 0.6, "Pasta", "tts.google", sleep=lambda s: None), False)
        self.assertIs(announce.speak("media_player.gone", 0.6, "Pasta", "tts.google", sleep=lambda s: None), False)   # not there at all
        self.assertEqual(self.calls, [])                                     # no volume set, nothing spoken

    def test_two_timers_on_one_speaker_queue_up(self):
        self.assertIs(announce._lock("media_player.kitchen"), announce._lock("media_player.kitchen"))
        volume = {"v": 0.2}

        def call(_domain, service, data=None, **_kw):
            if service == "volume_set":
                volume["v"] = data["volume_level"]
            else:
                time.sleep(0.05)                          # speaking takes a moment: the other timer would cut in

        def state(_entity):
            return {"state": "idle", "attributes": {"volume_level": volume["v"]}}
        with mock.patch("ha.call_service", side_effect=call), mock.patch("ha.state", side_effect=state):
            both = [threading.Thread(target=announce.speak, args=("media_player.kitchen", v, "Pasta", "tts.google"),
                                     kwargs={"sleep": lambda s: None, "clock": itertools.count(0, 100).__next__}) for v in (0.6, 0.9)]
            for t in both:
                t.start()
            for t in both:
                t.join()
        self.assertEqual(volume["v"], 0.2)                # as before both – not the first announcement's volume

    def test_no_engine_nothing_is_said(self):
        with mock.patch("ha.call", return_value=[]):
            self.assertIs(announce.speak("media_player.kitchen", 0.5, "Pasta", sleep=lambda s: None), False)
        self.assertEqual(self.calls, [])

    def test_a_speaker_without_volume_control_still_speaks(self):
        self.states["media_player.kitchen"] = {"state": "idle", "attributes": {"volume_level": 0.3}}
        def fake(_domain, service, data=None, **_kw):
            self.calls.append((service, data.get("volume_level")))
            if service == "volume_set" and data["volume_level"] == 0.5:
                raise OSError("no volume control")
        with mock.patch("ha.call_service", side_effect=fake):
            announce.speak("media_player.kitchen", 0.5, "Pasta", "tts.google", sleep=lambda s: None, clock=itertools.count(0, 100).__next__)
        self.assertEqual(self.calls, [("volume_set", 0.5), ("speak", None), ("volume_set", 0.3)])

    def test_speaker_without_known_volume_and_a_failed_speak(self):
        self.states["media_player.off"] = {"state": "off"}           # switched off: reachable, but no volume
        def fake(_domain, service, _data=None, answer=False):
            self.calls.append(service)
            if service == "speak":
                raise OSError("speaker away")
        with mock.patch("ha.call_service", side_effect=fake):
            with self.assertRaises(OSError):
                announce.speak("media_player.off", 0.5, "Pasta", "tts.google", sleep=lambda s: None, clock=itertools.count(0, 100).__next__)
        self.assertEqual(self.calls, ["speak"])           # switched off: no volume to remember, so its own is kept

    def test_everything_announced_but_never_to_a_kiosk(self):
        settings.current.update({"timer_announce": True, "timer_speakers": ["media_player.kitchen=40"], "timer_script": "script.timer",
                                 "timer_push": ["%s=80" % A, "%s=80" % K, "Gone=80"]})   # Gone may no longer plan
        started = []
        with mock.patch.dict(os.environ, {"FOOODIE_READ_ONLY": K, "FOOODIE_VOTERS": "%s,Sam" % A,
                                          "FOOODIE_PHONES": "%s=mobile_app_alex,%s=mobile_app_tablet" % (A, K)}), \
                mock.patch.object(announce, "speak") as speak, mock.patch.object(announce, "reachable", return_value=True):
            done = announce.rung({"id": 7, "label": "Pasta"}, start=started.append)
            self.assertEqual(done, ["media_player.kitchen", "script.timer", A])
            for run in started:
                run()
        speak.assert_called_once()
        self.assertEqual(speak.call_args[0][:2], ("media_player.kitchen", 0.4))
        script = next(c for c in self.calls if c[0] == "script")
        self.assertEqual(script[2]["variables"]["label"], "Pasta")
        pushes = [c for c in self.calls if c[0] == "notify"]
        self.assertEqual([c[1] for c in pushes], ["mobile_app_alex"])           # the kiosk tablet gets none
        self.assertEqual(pushes[0][2]["data"]["push"]["sound"], {"name": "default", "critical": 1, "volume": 0.8})
        self.assertEqual(pushes[0][2]["data"]["channel"], "alarm_stream")

    def test_a_tap_on_the_push_opens_fooodie(self):
        import api
        for variant, page in (("", api.POLL_PATH), ("integration", "/fooodie")):
            self.calls.clear()
            with mock.patch.dict(os.environ, {"FOOODIE_VARIANT": variant, "FOOODIE_PHONES": "%s=mobile_app_alex" % A}):
                self.assertTrue(announce.push(A, 0.8, "Pasta", {"id": 7}))
            data = self.calls[0][2]["data"]
            self.assertEqual((data["url"], data["clickAction"]), (page, page), variant)

    def test_people_chosen_for_one_timer_get_a_push_also_when_switched_off(self):
        settings.current["timer_push"] = ["Sam=30"]
        with mock.patch.dict(os.environ, {"FOOODIE_VOTERS": "%s,Sam" % A, "FOOODIE_READ_ONLY": K,
                                          "FOOODIE_PHONES": "%s=mobile_app_a,Sam=mobile_app_s,%s=mobile_app_k" % (A, K)}):
            names = [n for n, _job in announce.jobs({"label": "x", "remind": [A, "Sam", K]})]
            self.assertEqual(names, [A, "Sam"])                                       # the kiosk never
            settings.current.update({"timer_announce": True})
            names = [n for n, _job in announce.jobs({"label": "x", "remind": ["Sam"]})]
            self.assertEqual(names, ["Sam"])                                           # once, not twice

    def test_a_failing_job_is_kept_apart(self):
        settings.current.update({"timer_announce": True, "timer_speakers": ["media_player.kitchen=40"]})
        with mock.patch.object(announce, "speak", side_effect=OSError("away")):
            announce.rung({"label": "x"}, start=lambda f: f())                   # logged, not raised

    def test_try_names_what_did_not_get_through(self):
        settings.current.update({"timer_announce": True, "timer_speakers": ["media_player.kitchen=40"], "timer_script": "script.timer",
                                 "timer_push": ["%s=80" % A]})
        with mock.patch.dict(os.environ, {"FOOODIE_VOTERS": A, "FOOODIE_PHONES": "%s=mobile_app_a" % A}), \
                mock.patch.object(announce, "reachable", return_value=True), \
                mock.patch.object(announce, "speak", return_value=False), \
                mock.patch("ha.call_service", side_effect=OSError("away")):
            failed: list[str] = []
            done = announce.rung({"label": "x"}, start=lambda f: f(), skipped=[], failed=failed)
        # no engine on the speaker, the script call failed, no phone took the push
        self.assertEqual((done, failed), ([], ["media_player.kitchen", "script.timer", A]))

    def test_try_counts_a_speaker_still_speaking_as_announced(self):
        settings.current.update({"timer_announce": True, "timer_speakers": ["media_player.kitchen=40"]})
        import threading
        from concurrent.futures import ThreadPoolExecutor
        go = threading.Event()
        with ThreadPoolExecutor(max_workers=1) as pool, mock.patch.object(announce, "reachable", return_value=True), \
                mock.patch.object(announce, "speak", side_effect=lambda *a, **k: go.wait(5)):
            failed: list[str] = []
            done = announce.rung({"label": "x"}, start=pool.submit, skipped=[], failed=failed, wait=0.05)
            go.set()
        self.assertEqual((done, failed), (["media_player.kitchen"], []))

    def test_try_does_not_count_a_script_still_running_as_announced(self):
        settings.current.update({"timer_announce": True, "timer_script": "script.timer"})
        import threading
        from concurrent.futures import ThreadPoolExecutor
        go = threading.Event()
        with ThreadPoolExecutor(max_workers=1) as pool, mock.patch("ha.call_service", side_effect=lambda *a: go.wait(5)):
            failed: list[str] = []
            done = announce.rung({"label": "x"}, start=pool.submit, skipped=[], failed=failed, wait=0.05)
            go.set()
        self.assertEqual((done, failed), ([], ["script.timer"]))

    def test_a_push_reaches_the_person_if_one_phone_takes_it(self):
        calls = []

        def call(domain, service, data):
            calls.append(service)
            if service == "mobile_app_old":
                raise OSError("gone")
        with mock.patch.dict(os.environ, {"FOOODIE_PHONES": "%s=mobile_app_old,%s=mobile_app_new" % (A, A)}), \
                mock.patch("ha.call_service", side_effect=call):
            self.assertTrue(announce.push(A, 0.8, "x", {"id": 1}))
        self.assertEqual(calls, ["mobile_app_old", "mobile_app_new"])

    def test_default_start_is_a_thread(self):
        settings.current.update({"timer_announce": True, "timer_script": "script.timer"})
        with mock.patch.object(announce._POOL, "submit") as submit:
            self.assertEqual(announce.rung({"label": "x"}), ["script.timer"])
        submit.assert_called_once()

    def test_try_it_in_the_settings(self):
        me = api.Caller(sidebar_who=A, safe_who=A, admin=True)
        with mock.patch.dict(os.environ, {"ADMINS": A, "FOOODIE_VOTERS": A}):
            code, r = api.handle(me, "POST", "/timers/announce", {}, {})
            self.assertEqual(code, 400)                                          # switched off: says what to do
            settings.current.update({"timer_announce": True, "timer_script": "script.timer"})
            with mock.patch.object(announce._POOL, "submit"):
                self.assertEqual(api.handle(me, "POST", "/timers/announce", {}, {})[1], {"announced": ["script.timer"], "unreachable": [], "not_through": []})
            settings.current.update({"timer_speakers": ["media_player.kitchen=40", "media_player.ipad=40"]})
            self.states["media_player.kitchen"] = {"state": "idle"}
            self.states["media_player.ipad"] = {"state": "unavailable"}
            with mock.patch.object(announce._POOL, "submit"), mock.patch.object(announce, "_speaker_pool"):
                r = api.handle(me, "POST", "/timers/announce", {}, {})[1]
            self.assertEqual(r, {"announced": ["media_player.kitchen", "script.timer"], "unreachable": ["media_player.ipad"], "not_through": []})
            self.assertEqual(api.handle(api.Caller(safe_who="Sam"), "POST", "/timers/announce", {}, {})[0], 400)

    def test_settings_check_and_form(self):
        self.assertEqual(settings._check("timer_speakers", ["media_player.kitchen=40", " ", "media_player.bad=900"]),
                         ["media_player.kitchen=40", "media_player.bad=100"])
        with self.assertRaises(ValueError):
            settings._check("timer_push", ["%s=loud" % A])
        with mock.patch.dict(os.environ, {"FOOODIE_VOTERS": A, "FOOODIE_PHONES": "%s=mobile_app_alex" % A}), \
                mock.patch("ha.call", return_value=[{"entity_id": "media_player.kitchen"}]), \
                mock.patch("ha_users.people", return_value=[]):
            fields = {f["key"]: f for f in settings.form()["fields"]}
        self.assertEqual(fields["timer_speakers"]["classify"], [["media_player.kitchen", "media_player.kitchen"]])
        self.assertEqual(fields["timer_speakers"]["away"], [])
        with mock.patch("ha.call", return_value=[{"entity_id": "media_player.ipad", "state": "unavailable"}]):
            self.assertEqual(settings._unreachable_players(), ["media_player.ipad"])
            # a chosen speaker Home Assistant does not know (any more) is marked too
            self.assertEqual(settings._unreachable_players(["media_player.gone", "media_player.ipad", "script.x"]),
                             ["media_player.ipad", "media_player.gone"])
            with mock.patch("ha.available", return_value=False):
                self.assertEqual(settings._unreachable_players(), [])
        self.assertEqual((fields["timer_push"]["classify"], fields["timer_push"]["phones"]), ([[A, A]], [A]))
        self.assertEqual((fields["timer_tts"]["requires"], fields["timer_tts"]["advanced"]), ("timer_announce", True))
        self.assertFalse(fields["timer_announce"]["advanced"])
        import ha
        with mock.patch("ha.call", side_effect=ha.ERRORS[0]("away")), mock.patch("ha_users.people", return_value=[]):
            fields = {f["key"]: f for f in settings.form()["fields"]}
        self.assertEqual(fields["timer_speakers"]["classify"], [])

    def test_plan_read_only_is_used(self):
        with mock.patch.dict(os.environ, {"FOOODIE_READ_ONLY": K}):
            self.assertIn(K, plan.read_only())


if __name__ == "__main__":
    unittest.main()
