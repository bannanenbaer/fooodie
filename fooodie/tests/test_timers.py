# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Kitchen timers on the server: kept with their end time, they ring exactly once – also after a restart or a crash."""
import contextlib
import os
import tempfile
import sqlite3
import unittest
from unittest import mock

import api
import db as db
import plan
import timers

A = "Alex Example"


class Timers(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.addCleanup(timers._telling.clear)

    def test_a_timer_nobody_was_told_of_rings_again_after_any_restart(self):
        """Also when the database takes nothing from its ringing to the end, or Fooodie just crashes."""
        tid = timers.start(A, 60, "Eggs", every=60, times=3)["id"]
        now, rung = db.one("SELECT end_ts FROM timers")["end_ts"], []

        def telling(timer):
            rung.append((timer["id"], timer["times"]))
            return ["media_player.kitchen"]                                        # a worker has it now
        self.assertEqual([timers.check(now, telling), timers.check(now, telling)], [1, 0])      # it still speaks
        timers._telling.clear()                                                    # the next process
        self.assertEqual([timers.check(now + 5, telling), timers.check(now + 5, telling)], [1, 0])
        self.assertEqual(rung, [(tid, 3), (tid, 0)])                               # its next time is there already …
        self.assertEqual(db.one("SELECT COUNT(*) n FROM timers")["n"], 2)          # … once
        timers.told(tid)
        self.assertEqual((timers._telling, db.rows("SELECT * FROM remembered")), ({}, []))
        self.assertEqual(timers.check(now + 6, telling), 0)

    def test_one_told_while_the_database_is_locked_does_not_ring_again(self):
        tid = timers.start(A, 60)["id"]
        now = db.one("SELECT end_ts FROM timers")["end_ts"]
        self.assertEqual(timers.check(now, lambda _timer: ["script.a"]), 1)
        with mock.patch.object(db, "transaction", side_effect=sqlite3.OperationalError("database is locked")), \
                mock.patch("traceback.print_exc"):
            timers.told(tid)
        self.assertEqual(timers._telling, {tid: True})
        self.assertEqual(timers.check(now + 1, self.fail), 0)
        self.assertEqual((timers._telling, db.rows("SELECT * FROM remembered")), ({}, []))
        timers.told(tid)                                                           # not one of this process: nothing
        self.assertEqual(timers._telling, {})

    def test_two_told_at_once_do_not_ring_again(self):
        """The second one is told when the note of the first is just gone, its own still there."""
        first, second = timers.start(A, 60)["id"], timers.start(A, 60)["id"]
        now, real = db.one("SELECT MAX(end_ts) m FROM timers")["m"], db.transaction
        self.assertEqual(timers.check(now, lambda _timer: ["script.a"]), 2)

        @contextlib.contextmanager
        def transaction():
            with real() as run:
                yield run
            timers._telling[second] = True
        with mock.patch.object(db, "transaction", transaction):
            timers.told(first)
        self.assertEqual(timers.check(now + 1, self.fail), 0)
        self.assertEqual((timers._telling, db.rows("SELECT * FROM remembered")), ({}, []))

    def test_one_put_back_rings_once_also_when_the_next_check_is_quicker(self):
        """It rings before the thread that opened it again is done."""
        first, second = timers.start(A, 60)["id"], timers.start(A, 60)["id"]
        now, real, rung = db.one("SELECT MAX(end_ts) m FROM timers")["m"], db.transaction, []

        def telling(timer):
            rung.append(timer["id"])
            return ["script.a"]
        timers.check(now, telling)
        timers._telling.pop(second)                                                # nobody announces it any more

        @contextlib.contextmanager
        def transaction():
            with real() as run:
                yield run
            with mock.patch.object(db, "transaction", real):
                timers.check(now, telling)
        with mock.patch.object(db, "transaction", transaction):
            timers.told(first)
        timers.told(second)
        timers.check(now, telling)
        self.assertEqual(rung, [first, second, second])

    def test_a_series_put_back_while_another_check_looks_has_one_next_time(self):
        """The second check read the timer before the first one rang it, stored its next time and opened it again."""
        tid = timers.start(A, 60, every=60, times=3)["id"]
        now, real, first = db.one("SELECT end_ts FROM timers")["end_ts"], db.rows, []

        def rows(sql, *args):
            found = real(sql, *args)
            if "end_ts<=" in sql and not first:
                first.append(True)
                timers.check(now, lambda timer: timers.untold(timer["id"]))
                timers.check(now)                                                  # nobody was told: rung again
                db.run("UPDATE timers SET rang=NULL WHERE id=?", tid)
            return found
        with mock.patch.object(db, "rows", rows):
            self.assertEqual(timers.check(now), 1)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM timers WHERE series=?", tid)["n"], 1)

    def test_start_run_ring_once_and_answer(self):
        t = timers.start(A, 300, "Zwiebeln wenden", recipe_id=7, step=2)
        self.assertEqual((t["label"], t["recipe_id"], t["step"], t["ringing"]), ("Zwiebeln wenden", 7, 2, False))
        again = timers.start(A, 60, "", recipe_id=7, step=2)                              # same step: the same timer
        self.assertEqual((again["id"], again["existing"], "existing" in t), (t["id"], True, False))
        now = db.one("SELECT end_ts FROM timers")["end_ts"]
        heard = []
        self.assertEqual(timers.check(now - 1, heard.append), 0)                          # not yet
        self.assertEqual(timers.check(now, heard.append), 1)
        self.assertEqual(timers.check(now + 5, heard.append), 0)                          # never twice
        self.assertEqual([x["label"] for x in heard], ["Zwiebeln wenden"])
        self.assertFalse(heard[0]["late"])
        self.assertTrue(timers.running(now + 5)[0]["ringing"])                            # rings until answered
        self.assertEqual(timers.stop(A, t["id"]), [])
        self.assertEqual(timers.check(now + 10), 0)

    def test_the_mark_of_a_start_is_named_in_the_lists(self):
        """A card whose answer was lost finds the timer it began, however many come and go after it."""
        first = timers.start(A, 300, recipe_id=7, step=1, mark="m" * 50)
        again = timers.start(A, 300, recipe_id=7, step=1, mark="other")                       # not begun by this start
        self.assertEqual((first["start"], again["start"]), ("m" * 40, "m" * 40))
        self.assertEqual([timers.start(A, 300, mark=m)["start"] for m in (None, "", 5)], [None] * 3)
        with mock.patch.object(timers, "MAX_PER_MINUTE", 100):
            for i in range(timers.MAX_RUNNING * 2):
                timers.stop(A, timers.start(A, 60, mark=str(i))["id"])
        self.assertEqual(timers.running()[0]["start"], "m" * 40)
        self.assertLessEqual(len(timers._begun), timers.MAX_RUNNING)

    def test_a_timer_survives_a_restart_and_rings_late_once(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "fooodie.db")
            db.reconnect(path)
            t = timers.start(A, 600, "Braten")
            end = db.one("SELECT end_ts FROM timers")["end_ts"]
            db.reconnect(path)                                                                 # a restart: only the file is left
            self.assertAlmostEqual(timers.running(end - 400)[0]["rest"], 400, delta=0.2)  # the rest is counted from the end
            heard = []
            timers.check(end + 3600, heard.append)                                          # Fooodie was down for an hour
            self.assertEqual((heard[0]["id"], heard[0]["late"]), (t["id"], True))
            db.reconnect(path)                                                                 # and again: rung stays rung
            self.assertEqual(timers.check(end + 3700, heard.append), 0)
            db.reconnect(":memory:")                                                           # let go of the file

    def test_limits_and_who_may(self):
        for bad in ("x", None, 0, 0.5, 8 * 24 * 3600, "inf", "nan", 10 ** 400):
            with self.subTest(bad=bad), self.assertRaises(plan.Error):
                timers.start(A, bad)
        with mock.patch.dict(os.environ, {"FOOODIE_ONLY_LISTED_USERS": "true"}), self.assertRaises(plan.Error):
            timers.start("Fremd", 60)                                                 # Fooodie closed to strangers
        with mock.patch.dict(os.environ, {"FOOODIE_READ_ONLY": "Tablet"}):
            self.assertEqual(timers.start("Tablet", 60)["who"], "Tablet")                 # a kiosk may set one too
        with mock.patch.dict(os.environ, {"FOOODIE_ONLY_LISTED_USERS": "false"}):
            self.assertEqual(timers.start("Gast", 60)["who"], "Gast")                    # everyone sees the plan: may cook
        for bad in ("abc", 10 ** 400, -1, 2 ** 63):
            with self.subTest(number=bad), self.assertRaises(plan.Error):
                timers.start(A, 60, recipe_id=bad, step=0)
        with mock.patch.object(timers, "MAX_RUNNING", len(timers.running()) + 1):
            timers.start(A, 60)
            with self.assertRaises(plan.Error):
                timers.start(A, 60)

    def test_two_checks_at_once_report_a_timer_once(self):
        timers.start(A, 60)
        end = db.one("SELECT end_ts FROM timers")["end_ts"]
        heard = []
        with mock.patch("db.changed", return_value=0):                 # the other check marked it a moment earlier
            self.assertEqual(timers.check(end + 1, heard.append), 0)
        self.assertEqual(heard, [])
        self.assertEqual(timers.check(end + 1), 1)                        # without anyone to tell: marked all the same

    def test_a_timer_nobody_answers_goes_quiet_after_half_a_day(self):
        timers.start(A, 60)
        end = db.one("SELECT end_ts FROM timers")["end_ts"]
        timers.check(end + 1)
        self.assertEqual(len(timers.running(end + 2)), 1)
        timers.check(end + 1 + timers.RING_AT_MOST + 1)
        self.assertEqual(timers.running(end + 1 + timers.RING_AT_MOST + 2), [])

    def test_a_failing_announcement_does_not_stop_the_round(self):
        timers.start(A, 60, "a")
        timers.start(A, 61, "b")
        end = max(r["end_ts"] for r in db.rows("SELECT end_ts FROM timers"))
        heard = []
        def rung(t):
            heard.append(t["label"])
            raise OSError("speaker away")
        self.assertEqual(timers.check(end + 1, rung), 2)                                   # both rang, both were announced
        self.assertEqual(heard, ["a", "b"])

    def test_own_timers_repeat_and_remind(self):
        with mock.patch.dict(os.environ, {"FOOODIE_VOTERS": "%s,Sam" % A, "FOOODIE_READ_ONLY": "Tablet"}), \
                mock.patch("time.time", return_value=1_000_000.0):          # both timers made at the same moment
            self.assertEqual(timers.people(), [A, "Sam"])                                   # a kiosk is never reminded
            t = timers.start(A, 60, "Braten umdrehen", every=86400, times=2, remind=["Sam", "Sam"])
            self.assertEqual((t["every"], t["times"], t["remind"]), (86400, 2, ["Sam"]))
            for bad in ({"every": 30}, {"every": 60, "times": 60}, {"every": "x"}, {"remind": ["Tablet"]}, {"remind": 5},
                        {"every": 60, "recipe_id": 3, "step": 1}):
                with self.subTest(bad=bad), self.assertRaises(plan.Error):
                    timers.start(A, 60, **bad)
            with self.assertRaises(plan.Error):
                timers.start("Tablet", 60, remind=[A])                                       # a kiosk reminds nobody
            self.assertEqual(timers.start("Tablet", 60, remind=[])["remind"], [])
        end = t["rest"] + db.one("SELECT created FROM timers")["created"]
        self.assertEqual(timers.check(end + 1), 2)                                            # the roast and the tablet's
        nxt = [x for x in timers.running(end + 2) if not x["ringing"]][0]
        self.assertEqual((nxt["times"], nxt["remind"]), (1, ["Sam"]))
        self.assertAlmostEqual(nxt["rest"], 86400 - 1, delta=2)                              # the same time tomorrow
        # Fooodie down for three days: the missed days are skipped, the last one comes next
        self.assertEqual(timers.check(end + 86400 * 3 + 10), 1)
        last = [x for x in timers.running(end + 86400 * 3 + 11) if not x["ringing"]]
        self.assertEqual(last, [])                                                            # no times left

    def test_a_series_skips_what_it_missed(self):
        t = timers.start(A, 60, "Rühren", every=60, times=5)
        end = t["rest"] + db.one("SELECT created FROM timers")["created"]
        timers.check(end + 150)                                                               # rang late, two missed
        nxt = [x for x in timers.running(end + 151) if not x["ringing"]][0]
        self.assertEqual(nxt["times"], 2)
        self.assertAlmostEqual(nxt["rest"], 29, delta=2)

    def test_one_ringing_per_series_and_a_last_time_missed_rings_once(self):
        t = timers.start(A, 60, "Rühren", every=60, times=2)
        end = t["rest"] + db.one("SELECT created FROM timers")["created"]
        timers.check(end + 1)
        timers.check(end + 61)                                                                # nobody answered the first
        ringing = [x for x in timers.running(end + 62) if x["ringing"]]
        self.assertEqual(len(ringing), 1)                                                     # the earlier one went quiet
        timers.check(end + 500)                                                               # the last one, long missed
        self.assertEqual(len([x for x in timers.running(end + 501) if x["ringing"]]), 1)   # rang once, nothing late after it
        self.assertEqual(timers.check(end + 502), 0)

    def test_stopping_a_series_ends_its_next_times_too(self):
        t = timers.start(A, 60, "Rühren", every=60, times=3)
        end = t["rest"] + db.one("SELECT created FROM timers")["created"]
        timers.check(end + 1)                                                                 # rang, the next one stored
        self.assertEqual(len(timers.running(end + 2)), 2)
        gone: list = []
        self.assertEqual(timers.stop(A, t["id"], series=True, gone=gone), [])               # the shown one: all of it
        self.assertEqual(len(gone), 2)                                                       # both times are named
        self.assertEqual(timers.stop(A, 999999, series=True), [])                              # unknown: nothing happens
        me = api.Caller(safe_who=A)
        u = timers.start(A, 60, "x")
        self.assertEqual(api.handle(me, "POST", "/timers/%d/stop" % u["id"], {}, {"series": True})[1], {"timers": [], "stopped": [u["id"]]})
        self.assertEqual(api.handle(me, "POST", "/timers/%d/stop" % u["id"], {}, {})[1], {"timers": [], "stopped": []})   # already gone

    def test_answered_when_due_before_a_check_keeps_the_series(self):
        t = timers.start(A, 60, "Rühren", every=60, times=2)
        end = t["rest"] + db.one("SELECT created FROM timers")["created"]
        with mock.patch("time.time", return_value=end + 1):
            left = timers.stop(A, t["id"])                                                    # the bar was quicker
        self.assertEqual([x["times"] for x in left], [1])                                    # the next time is there
        self.assertEqual(timers.check(end + 2), 0)                                           # and it never rings twice
        early = timers.start(A, 600, "Braten", every=86400, times=2)
        left = timers.stop(A, early["id"])                                                    # dismissed before it was due
        self.assertEqual([x["times"] for x in left if x["label"] == "Braten"], [1])          # the series goes on

    def test_dismissing_the_next_time_early_keeps_the_one_ringing_now(self):
        t = timers.start(A, 60, "Rühren", every=600, times=3)
        end = t["rest"] + db.one("SELECT created FROM timers")["created"]
        timers.check(end + 1)                                                                 # rings; the next one waits
        nxt = [x for x in timers.running(end + 2) if not x["ringing"]][0]
        with mock.patch("time.time", return_value=end + 2):
            left = timers.stop(A, nxt["id"])                                                  # that one dismissed early
        self.assertEqual(sorted(x["ringing"] for x in left), [False, True])                  # still ringing + the one after

    def test_answering_a_due_next_time_names_the_older_one_it_made_quiet(self):
        t = timers.start(A, 60, "Rühren", every=60, times=3)
        end = t["rest"] + db.one("SELECT created FROM timers")["created"]
        timers.check(end + 1)                                                                 # A rings, B is stored
        b = [x for x in timers.running(end + 2) if not x["ringing"]][0]
        gone: list = []
        with mock.patch("time.time", return_value=end + 61):                                 # B due, no check yet
            timers.stop(A, b["id"], gone=gone)
        self.assertEqual(gone, [t["id"], b["id"]])                                           # A went quiet with it

    def test_an_old_table_gets_the_new_columns(self):
        db.con().executescript("DROP TABLE timers; CREATE TABLE timers (id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT, "
                               "recipe_id INTEGER, step INTEGER, who TEXT, seconds REAL, end_ts REAL NOT NULL, rang REAL, "
                               "stopped REAL, created REAL);")
        db._upgrade(db.con())
        self.assertEqual(timers.start(A, 60, every=60, times=1)["times"], 1)

    def test_answered_timers_are_removed_after_a_day(self):
        t = timers.start(A, 60)
        timers.stop(A, t["id"])
        timers.check(db.one("SELECT stopped FROM timers")["stopped"] + timers.KEEP_ANSWERED + 1)
        self.assertIsNone(db.one("SELECT * FROM timers"))

    def test_the_loop_goes_on_after_a_failed_round(self):
        rounds = []

        def sleep(_s):
            rounds.append(1)
            if len(rounds) == 2:
                raise StopIteration
        with mock.patch.object(timers, "check", side_effect=[RuntimeError("locked"), 0]), self.assertRaises(StopIteration):
            timers.loop(sleep=sleep)
        self.assertEqual(len(rounds), 2)

    def test_routes(self):
        me = api.Caller(safe_who=A)
        code, r = api.handle(me, "POST", "/timers", {}, {"seconds": 90, "label": "Nudeln", "recipe_id": "3", "step": "1"})
        self.assertEqual((code, r["timer"]["label"], len(r["timers"])), (200, "Nudeln", 1))
        self.assertEqual(api.handle(me, "GET", "/timers", {}, {})[1]["timers"][0]["id"], r["timer"]["id"])
        self.assertEqual(api.handle(me, "POST", "/timers/%d/stop" % r["timer"]["id"], {}, {})[1], {"timers": [], "stopped": [r["timer"]["id"]]})
        self.assertEqual(api.handle(me, "POST", "/timers", {}, {"seconds": "x"})[0], 400)
        with mock.patch.dict(os.environ, {"FOOODIE_READ_ONLY": "Tablet"}):              # read-only: no voter, still a cook
            tablet = api.Caller(safe_who="Tablet")
            code, r = api.handle(tablet, "POST", "/timers", {}, {"seconds": 60})
            self.assertEqual(code, 200)
            self.assertEqual(api.handle(tablet, "POST", "/timers/%d/stop" % r["timer"]["id"], {}, {})[0], 200)


if __name__ == "__main__":
    unittest.main()
