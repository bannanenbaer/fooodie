# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-19, data and logic: look-alike number words (F14), ratings (F15), old pasted recipes in AI
batches (F23), menu courses of a deleted recipe (F24), a read-only speaker's “let's cook” (F28)."""
import datetime as dt
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest import mock

import api
import assist as A_
import classify
import db
import plan
import prep
import preferences
import reminders
import settings
import shopping
from tests.test_plan_more import A, B, Base, day_in


class LookAlikeNumbers(Base):
    """scan 2026-12-19 F14: “zweı Tage” (dotless i) matched the pattern but was no key of the number words."""

    def test_every_letter_re_takes_for_a_number_words_letter_is_read(self):
        for c in range(0x80, 0x30000):
            ch = chr(c)
            for word, value in prep._NUMBER_WORDS.items():
                for i, x in enumerate(word):
                    if x != ch and re.fullmatch(re.escape(x), ch, re.I):
                        self.assertEqual(prep._n(word[:i] + ch + word[i + 1:]), value, (word, hex(c)))

    def test_lead_and_the_recipe_page(self):
        self.assertEqual(prep.lead(["Das Rindfleisch zweı Tage in der Marinade ruhen lassen."]),
                         {"min": 2, "max": 2, "what": "marinate", "step": 0})
        self.assertEqual(prep.lead(["Marinate fıve to ſix days in the fridge."])["max"], 6)


class RemindersGoOn(Base):
    """scan 2026-12-19 F14/F24: one reminder that fails neither stops the others nor comes again every minute."""

    def setUp(self):
        super().setUp()
        p = mock.patch.dict(settings.current, {"vote_remind": True, "thaw_remind": True, "shopping_check": True,
                                               "vote_time": "18:00", "thaw_time": "18:00", "shopping_time": "18:00"})
        p.start()
        self.addCleanup(p.stop)
        q = mock.patch.object(reminders, "_quarter", None)
        q.start()
        self.addCleanup(q.stop)
        self.now = dt.datetime.combine(plan.today(), dt.time(19, 0))

    def test_the_preparation_round_ends_at_midnight(self):
        # review of #184: a late thaw time keeps its retries until midnight, not into the next day's count
        settings.current.update(thaw_time="22:30")
        day = plan.today()
        self.assertTrue(reminders._prep_round(dt.datetime.combine(day, dt.time(23, 59))))
        self.assertFalse(reminders._prep_round(dt.datetime.combine(day + dt.timedelta(days=1), dt.time(0, 15))))

    def test_a_failing_preparation_does_not_repeat_the_thaw_push(self):
        sent = []
        with mock.patch.object(reminders, "thaw", return_value={"title": "Gulasch", "ingredients": ["Rind"]}), \
                mock.patch.object(reminders, "prepare", side_effect=KeyError("zweı")), \
                mock.patch.object(reminders, "missing_shopping", return_value=[
                    {"date": day_in(1), "title": "Gulasch", "kind": "not_on_list"}]), \
                mock.patch.object(reminders, "open_poll", side_effect=RuntimeError("broken")), \
                mock.patch("traceback.print_exc"):
            for minute in range(3):
                reminders.check(self.now + dt.timedelta(minutes=minute), lambda n, t, x, z: sent.append(z), list)
        self.assertEqual(sent, ["plan", "shopping"])                 # once each, the shopping one all the same
        for kind in ("vote", "thaw", "shopping"):
            self.assertTrue(reminders._already(kind, plan.today().isoformat()))

    def test_preparing_ahead_is_told_for_a_meal_planned_after_the_thaw_time(self):
        # the thaw round of the day is done; a meal planned later whose marinating starts today is still told
        settings.current.update(vote_remind=False, shopping_check=False)
        reminders._made("thaw", plan.today().isoformat())
        sent = []
        meal = [{"date": day_in(1), "title": "Bulgogi", "what": "marinate", "min": 1, "max": 1, "kind": "start",
                 "key": "prep x", "id": 7}]
        reminders._quarter = (plan.today(), 19, 0)                  # the round of 19:00 is done
        with mock.patch.object(reminders, "prepare", return_value=meal) as prepare:
            reminders.check(self.now + dt.timedelta(minutes=1), lambda n, t, x, z: sent.append(z), list)   # 19:01
            self.assertEqual(sent, [])                                                                     # not yet
            reminders.check(self.now + dt.timedelta(minutes=15), lambda n, t, x, z: sent.append(z), list)  # 19:15
        self.assertEqual(sent, ["prep-%s-7" % day_in(1)])
        self.assertEqual(prepare.call_count, 1)
        settings.current.update(thaw_remind=False)
        with mock.patch.object(reminders, "prepare") as off:
            reminders.check(self.now + dt.timedelta(minutes=30), lambda *a: None, list)
        off.assert_not_called()                                                        # switched off: never

    def test_a_quarter_whose_exact_minute_was_missed_is_not_skipped(self):
        # run() is check() + sleep(60): the minute after 19:14 may be 19:16
        settings.current.update(vote_remind=False, shopping_check=False)
        reminders._made("thaw", plan.today().isoformat())
        with mock.patch.object(reminders, "prepare", return_value=[]) as prepare:
            for minute in (14, 16, 17, 29, 31):
                reminders.check(self.now + dt.timedelta(minutes=minute), lambda *a: None, list)
        self.assertEqual(prepare.call_count, 3)                     # 19:14, 19:16 (no 19:15) and 19:31 (no 19:30)

    def test_nobody_reached_is_not_told_every_quarter_until_midnight(self):
        settings.current.update(vote_remind=False, shopping_check=False)
        sent = []
        meal = [{"date": day_in(1), "title": "Bulgogi", "what": "marinate", "min": 1, "max": 1, "kind": "start",
                 "key": "prep x", "id": 7}]
        start = dt.datetime.combine(plan.today(), dt.time(18, 0))
        with mock.patch.object(reminders, "prepare", return_value=meal):
            for minute in range(0, 6 * 60, 15):                  # 18:00 to 23:45, nobody answers
                reminders.check(start + dt.timedelta(minutes=minute), lambda n, t, x, z: sent.append(z) or [], list)
        self.assertEqual(len(sent), reminders.PREP_RETRY_HOURS * 4)  # 18:00 … 20:45, then no more
        self.assertFalse(reminders._already("prep x", plan.today().isoformat()))
        settings.current.update(thaw_time="23:00")
        reminders._quarter = None
        with mock.patch.object(reminders, "prepare", return_value=meal):
            reminders.check(dt.datetime.combine(plan.today(), dt.time(23, 50)), lambda n, t, x, z: [B], list)
        self.assertTrue(reminders._already("prep x", plan.today().isoformat()))   # reached: marked, never twice

    def test_a_shopping_list_out_of_reach_is_tried_again(self):
        settings.current.update(vote_remind=False, thaw_remind=False)
        with mock.patch.object(reminders, "missing_shopping", return_value=[]):
            with self.assertRaises(OSError):
                reminders.check(self.now, lambda *a: None, mock.Mock(side_effect=OSError("HA away")))
            self.assertFalse(reminders._already("shopping", plan.today().isoformat()))       # nothing sent: next minute
            reminders.check(self.now, lambda *a: None, list)
        self.assertTrue(reminders._already("shopping", plan.today().isoformat()))


class CoursesOfDeletedRecipes(Base):
    """scan 2026-12-19 F24: a course must never point at a recipe that is gone."""

    def course(self, rid, date=None):
        return db.run("INSERT INTO courses (date, kind, recipe_id, who, ts) VALUES (?,?,?,?,?)",
                      date or day_in(1), "dessert", rid, A, time.time())

    def test_a_preview_is_no_course(self):
        preview = db.save_recipe({"title": "Neu", "ingredients": ["1 Ei"], "steps": ["x"], "status": "preview"})
        with self.assertRaises(plan.Error):
            plan.course_add(day_in(1), "dessert", A, recipe_id=preview)
        plan.course_add(day_in(1), "dessert", A, recipe_id=self.curry)        # an accepted recipe: as before

    def test_sides_whose_recipe_is_gone_do_not_count_against_the_limit(self):
        for _i in range(plan.SIDES_MAX):
            db.run("INSERT INTO courses (date, kind, recipe_id, who, ts) VALUES (?,?,?,?,?)", day_in(1), "side", 999999, A, 0)
        plan.course_add(day_in(1), "side", A, text="Salat")                     # the gone ones are no sides
        for _i in range(plan.SIDES_MAX - 1):
            plan.course_add(day_in(1), "side", A, text="Brot")
        with self.assertRaises(plan.Error):
            plan.course_add(day_in(1), "side", A, text="Noch eins")             # five real ones: the limit as before

    def test_readers_skip_a_course_whose_recipe_is_gone(self):
        self.course(999999)
        plan.course_add(day_in(1), "side", A, text="Salat")
        self.assertEqual([g["title"] for g in plan.courses(day_in(1))], ["Salat"])
        self.assertEqual(list(reminders._meals(plan.today(), 3)), [])
        r = shopping.compute([], plan.today().isoformat(), 3, remember=False)
        self.assertEqual([d["title"] for d in r["days"]], ["+ Salat"])

    def test_left_behind_courses_are_removed_when_the_database_opens(self):
        # recipe ids are used again: an old course of id 999999 would come back as the next recipe saved with that id
        gone = self.course(999999)
        free = plan.course_add(day_in(1), "side", A, text="Salat")["id"]
        kept = self.course(self.curry)
        db._upgrade(db.con())
        db._upgrade(db.con())                                                  # again: nothing more to do
        self.assertEqual([r["id"] for r in db.rows("SELECT id FROM courses ORDER BY id")], sorted([free, kept]))
        self.assertNotIn(gone, [free, kept])

    def test_the_recipe_is_checked_in_the_same_transaction_as_the_insert(self):
        # a delete for good runs in one transaction; the check before it would let a course of a deleted recipe in
        seen = []
        one = db.one

        def spy(sql, *a):
            if "FROM recipes" in sql:
                seen.append(db.con().in_transaction)
            return one(sql, *a)
        with mock.patch.object(db, "one", side_effect=spy):
            plan.course_add(day_in(1), "dessert", A, recipe_id=self.curry)
        self.assertEqual(seen, [True])

    def test_discard_delete_and_merge_clean_up(self):
        preview = db.save_recipe({"title": "Neu", "ingredients": ["1 Ei"], "steps": ["x"], "status": "preview"})
        self.course(preview)
        preferences.rate(preview, B, day_in(0), 4)                             # review of #184: nothing of it is left
        db.run("INSERT INTO comments (recipe_id, who, text) VALUES (?,?,?)", preview, B, "lecker")
        db.run("INSERT INTO shopped VALUES (?,?,?)", day_in(0), preview, 0)
        api.route(api.Caller(B, "u2"), "POST", "/recipe/%d/discard" % preview, {}, {})
        for t in ("courses", "ratings", "comments", "shopped"):
            self.assertIsNone(db.one("SELECT 1 FROM %s WHERE recipe_id=?" % t, preview), t)
        old = self.course(self.dal)
        with self.assertRaises(plan.Error):                                    # still a course ahead: not deleted
            api.route(api.Caller(A, "u1"), "POST", "/recipe/%d/delete" % self.dal, {}, {})
        db.run("UPDATE courses SET date=? WHERE id=?", day_in(-3), old)
        api.route(api.Caller(A, "u1"), "POST", "/recipe/%d/delete" % self.dal, {}, {})
        self.assertIsNone(db.one("SELECT 1 FROM courses WHERE recipe_id=?", self.dal))
        with self.assertRaises(plan.Error):                                    # deleted: no new course for it
            plan.course_add(day_in(1), "dessert", A, recipe_id=self.dal)
        away = db.save_recipe({"title": "Curry 2", "ingredients": ["1 Zucchini"], "steps": ["x"]})
        g = self.course(away)
        preferences.merge(self.curry, away)
        self.assertEqual(db.one("SELECT recipe_id FROM courses WHERE id=?", g)["recipe_id"], self.curry)


class Ratings(Base):
    """scan 2026-12-19 F15: a rating is for a real day, near today, of a recipe that exists – one row per day."""

    def rate(self, **d):
        return api.route(api.Caller(B, "u2"), "POST", "/rating", {}, dict({"recipe_id": self.dal, "stars": 4}, **d))

    def test_date_and_recipe_are_checked(self):
        for bad in ("x" * 5000, day_in(api.RATING_AHEAD + 1), "2026-13-01"):
            with self.assertRaises(plan.Error):
                self.rate(date=bad)
        with self.assertRaises(plan.Error):
            self.rate(recipe_id=999999, date=day_in(0))
        self.assertEqual(self.rate(date=day_in(-1))["count"], 1)
        week = dt.date.fromisoformat(day_in(-1)).isocalendar()
        self.assertEqual(self.rate(date="%d-W%02d-%d" % week, stars=5),
                         {"average": 5.0, "count": 1, "mine": {"stars": 5, "date": day_in(-1)}, "stars": 5})
        self.assertEqual(self.rate()["count"], 2)                                                      # without: today
        self.assertEqual(db.one("SELECT COUNT(*) n FROM ratings")["n"], 2)

    def test_a_rating_that_arrives_after_a_newer_one_changes_nothing(self):
        def order(number, page="p1"):
            return {"page": page, "number": number}
        self.assertEqual(self.rate(stars=5, order=order(2))["stars"], 5)
        late = self.rate(stars=2, order=order(1))                              # tapped first, on its way for longer
        self.assertEqual((late["stars"], late["mine"]["stars"], late["count"]), (5, 5, 1))
        self.assertEqual(self.rate(stars=0, order=order(3))["stars"], 0)       # taken back …
        self.assertEqual(self.rate(stars=5, order=order(2))["count"], 0)       # … and it stays so
        self.assertEqual(self.rate(stars=1, order=order(1), date=day_in(-1))["stars"], 1)      # another day
        self.assertEqual(self.rate(stars=3, order=order(1, "p2"))["stars"], 3)                 # another device
        for i, unknown in enumerate((None, "x", {}, {"page": 1, "number": 1}, {"page": "p2", "number": "0"})):
            self.assertEqual(self.rate(stars=i + 1, order=unknown)["stars"], i + 1)            # an older card

    def test_a_late_rating_stays_out_also_when_its_number_was_forgotten(self):
        with mock.patch.dict(preferences._rated, clear=True), mock.patch.dict(preferences._forgotten, clear=True), \
                mock.patch.object(preferences, "RATED_AT_MOST", 1):
            self.rate(stars=5, order={"page": "a", "number": 2})
            self.rate(date=day_in(-2), order={"page": "a", "number": 3})
            self.rate(date=day_in(-3), order={"page": "b", "number": 1})           # two forgotten: the higher counts
            self.assertEqual(self.rate(stars=1, order={"page": "a", "number": 1})["stars"], 5)
            self.assertEqual(self.rate(stars=2, order={"page": "a", "number": 4})["stars"], 2)
            self.assertEqual(self.rate(stars=3, order={"page": "c", "number": 1})["stars"], 3)

    def test_only_the_newest_numbers_are_kept(self):
        with mock.patch.dict(preferences._rated, clear=True), mock.patch.dict(preferences._forgotten, clear=True), \
                mock.patch.object(preferences, "RATED_AT_MOST", 2):
            for page in ("a", "b", "a", "c"):
                self.rate(order={"page": page, "number": 5 + len(preferences._rated)})
            self.assertEqual([key[3] for key in preferences._rated], ["a", "c"])
            for page in ("d", "e", "f"):
                self.rate(order={"page": page, "number": 1})
            self.assertEqual([key[1] for key in preferences._forgotten], ["c", "d"])

    def test_the_opened_recipe_shows_the_rating(self):
        def shown(c):
            return api.route(c, "GET", "/recipe/%d" % self.dal, {}, {})["rating"]
        self.assertEqual(shown(api.Caller(B, "u2")), {"average": None, "count": 0, "mine": None})
        self.rate(date=day_in(-3), stars=2)
        self.rate(date=day_in(-9), stars=5)                                    # given last: the one that is shown and changed
        api.route(api.Caller(A, "u1"), "POST", "/rating", {}, {"recipe_id": self.dal, "stars": 4})
        self.assertEqual(shown(api.Caller(B, "u2")), {"average": 3.7, "count": 3, "mine": {"stars": 5, "date": day_in(-9)}})
        self.assertEqual(self.rate(date=day_in(-9), stars=0),                  # taken back: the one before is the last again
                         {"average": 3.0, "count": 2, "mine": {"stars": 2, "date": day_in(-3)}, "stars": 0})
        # a name sent along proves nothing: only the average (F40)
        stranger = api.route(api.Caller(), "GET", "/recipe/%d" % self.dal, {"who": B}, {"who": B})["rating"]
        self.assertEqual(stranger, {"average": 3.0, "count": 2, "mine": None})
        saved = api.route(api.Caller(B, "u2"), "POST", "/recipe/%d/edit" % self.dal, {}, {"title": "Dal 2"})     # drawn anew with it
        self.assertEqual(saved["rating"]["mine"]["stars"], 2)

    def test_a_recipe_is_not_deleted_between_check_and_rating(self):
        # review of #184: an admin delete in between would leave a rating of a recipe that is gone (its id reused later)
        rate, waited, others = preferences.rate, [], []

        def slow(*a):
            other = threading.Thread(target=db.run, args=("DELETE FROM recipes WHERE id=?", self.dal))
            others.append(other)
            other.start()
            other.join(0.3)
            waited.append(other.is_alive())                                    # the delete waits for the rating
            return rate(*a)
        with mock.patch.object(preferences, "rate", slow):
            self.rate()
        others[0].join(10)                                                     # then it runs: nothing left running
        self.assertEqual(waited, [True])

    def test_rating_days_of_older_versions_get_the_one_form(self):
        # review of #184: a day written as week date or without dashes is found again by the date check's own form
        day = dt.date.fromisoformat(day_in(-2))
        week = "%d-W%02d-%d" % day.isocalendar()
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, B, week, 2, 1.0)
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, B, day.strftime("%Y%m%d"), 4, 2.0)   # newer: stays
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, A, week, 3, 1.0)
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, A, day.isoformat(), 5, 2.0)          # newer: stays
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, A, "x", 1, 1.0)                     # no day: as it is
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, None, day.isoformat(), 1, 0.5)       # no person, older
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", None, B, day.isoformat(), 1, 0.0)             # already twice:
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", None, B, day.isoformat(), 2, 3.0)             # the newest counts
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", None, B, week, 5, 2.0)                        # older: dropped
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, None, week, 3, 1.0)                  # no person: replaces it
        db.con().execute("PRAGMA user_version = 1")                            # a database of an older version
        db._upgrade(db.con())
        rows = {(r["who"], r["date"]): r["stars"] for r in db.rows("SELECT * FROM ratings WHERE recipe_id IS NOT NULL")}
        self.assertEqual(rows, {(B, day.isoformat()): 4, (A, day.isoformat()): 5, (A, "x"): 1, (None, day.isoformat()): 3})
        self.assertEqual(db.one("SELECT COUNT(*) n FROM ratings WHERE recipe_id IS NOT NULL")["n"], 4)   # none twice
        self.assertEqual([r["stars"] for r in db.rows("SELECT stars FROM ratings WHERE recipe_id IS NULL ORDER BY ts")],
                         [1, 2])                                               # left as they were: none of them lost
        self.assertEqual(self.rate(date=week, stars=0)["count"], 3)            # taken back: B's row is found
        self.assertGreaterEqual(db.con().execute("PRAGMA user_version").fetchone()[0], 2)

    def test_the_rating_day_migration_is_all_or_nothing(self):
        # the first row is moved, the second fails: the first is back as it was, and the next start tries again
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, B, "20261220", 2, 1.0)
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, A, "20261221", 3, 1.0)
        days = mock.Mock(fromisoformat=mock.Mock(side_effect=[dt.date(2026, 12, 20), RuntimeError("broken")]))
        db.con().execute("PRAGMA user_version = 1")
        with mock.patch.object(db.dt, "date", days), self.assertRaises(RuntimeError):
            db._upgrade(db.con())
        self.assertFalse(db.con().in_transaction)
        self.assertEqual(sorted(r["date"] for r in db.rows("SELECT date FROM ratings")), ["20261220", "20261221"])
        self.assertEqual(db.con().execute("PRAGMA user_version").fetchone()[0], 1)          # tried again next start

    def test_a_failed_commit_leaves_no_transaction_open(self):
        # CodeRabbit on #184: the closing RELEASE (the commit in autocommit mode) fails, e.g. the database is busy
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, B, "20261220", 2, 1.0)
        db.con().execute("PRAGMA user_version = 1")
        real, failed = db.con(), []

        class Busy:
            in_transaction = property(lambda self: real.in_transaction)

            def execute(self, sql, *a):
                if sql == "RELEASE rating_days" and not failed:
                    failed.append(sql)
                    raise sqlite3.OperationalError("database is locked")
                return real.execute(sql, *a)
        with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
            db._upgrade(Busy())
        self.assertFalse(real.in_transaction)
        self.assertEqual([r["date"] for r in db.rows("SELECT date FROM ratings")], ["20261220"])
        self.assertEqual(real.execute("PRAGMA user_version").fetchone()[0], 1)

    def test_a_failed_start_keeps_no_half_upgraded_connection(self):
        # review of #184: a connection whose upgrade failed (maybe with its transaction still open) is not used on
        folder = tempfile.mkdtemp(prefix="fooodie_start_")
        self.addCleanup(shutil.rmtree, folder, True)
        db.reconnect(os.path.join(folder, "f.db"))
        self.addCleanup(db.reconnect, ":memory:")
        with mock.patch.object(db, "_upgrade", side_effect=sqlite3.OperationalError("database is locked")), \
                self.assertRaises(sqlite3.OperationalError):
            db.con()
        self.assertIsNone(db._con)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM ratings")["n"], 0)          # the next call starts again

    def test_an_error_after_sqlite_rolled_back_itself_is_not_hidden(self):
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, B, "20261220", 2, 1.0)
        db.con().execute("PRAGMA user_version = 1")

        def gone(day):
            db.con().execute("ROLLBACK")                                       # as SQLite does after a full disk
            raise OSError("disk full")
        with mock.patch.object(db.dt, "date", mock.Mock(fromisoformat=gone)), self.assertRaisesRegex(OSError, "disk full"):
            db._upgrade(db.con())
        self.assertFalse(db.con().in_transaction)

    def test_an_old_rating_can_be_changed_and_taken_back(self):
        old = day_in(-400)
        db.run("INSERT INTO ratings VALUES (?,?,?,?,?)", self.dal, B, old, 2, 0)
        self.assertEqual(self.rate(date=old, stars=5),
                         {"average": 5.0, "count": 1, "mine": {"stars": 5, "date": old}, "stars": 5})
        self.assertEqual(self.rate(date=old, stars=0)["count"], 0)


class OldPastedRecipes(Base):
    """scan 2026-12-19 F23: text pasted or sent by the bookmarklet before origin “pasted” existed goes alone, too."""

    def test_marked_once_when_the_database_opens(self):
        pasted = db.save_recipe({"title": "P", "ingredients": ["1"], "steps": ["x"], "origin": "import",
                                 "source": "https://www.chefkoch.de/rezepte/1"})
        loaded = db.save_recipe({"title": "L", "ingredients": ["1"], "steps": ["x"], "origin": "import",
                                 "source": "https://www.chefkoch.de/rezepte/2"})
        db.run("INSERT INTO imports (url, status, recipe_id, text) VALUES ('https://www.chefkoch.de/rezepte/1', 'done', ?, ?)",
               pasted, '{"@type": "Recipe"}')
        db.run("INSERT INTO imports (url, status, recipe_id, text) VALUES ('https://www.chefkoch.de/rezepte/2', 'done', ?, NULL)",
               loaded)
        db.run("INSERT INTO imports (url, status, recipe_id, text) VALUES ('x', 'error', NULL, 'text')")
        db.con().execute("PRAGMA user_version = 0")                            # a database of an older version
        db._upgrade(db.con())
        self.assertEqual(db.one("SELECT origin FROM recipes WHERE id=?", pasted)["origin"], "pasted")
        self.assertEqual(db.one("SELECT origin FROM recipes WHERE id=?", loaded)["origin"], "import")
        self.assertEqual(sorted(classify.batches([pasted, loaded], 12)), [[pasted], [loaded]])   # no longer together
        # merged later (its import row now points at the loaded one): the next start leaves the loaded one as it is
        db.run("UPDATE imports SET recipe_id=? WHERE recipe_id=?", loaded, pasted)
        db._upgrade(db.con())
        self.assertEqual(db.one("SELECT origin FROM recipes WHERE id=?", loaded)["origin"], "import")


class ReadOnlyCook(Base):
    """scan 2026-12-19 F28: a speaker who may only view does not replace another person's voice session."""

    def setUp(self):
        super().setUp()
        A_._cook.clear()
        self.addCleanup(A_._cook.clear)

    def test_cook(self):
        A_._cook["phone", A] = {"recipe_id": self.dal, "step": 3, "ts": time.time(), "who": A}
        with mock.patch.object(A_, "_cooking_event"):
            for who in ("Guest", B):                                                  # who may plan neither
                A_.cook("phone", "Curry", "", "de", who)
            self.assertEqual((A_._cook["phone", A]["recipe_id"], A_._cook["phone", A]["step"]), (self.dal, 3))
            A_.cook("phone", "Dal", "", "de", "Guest")                                # one's own session: replaced
        self.assertEqual(A_._cook["phone", "Guest"]["recipe_id"], self.dal)


class NoAiNoNoise(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")

    def test_without_an_ai_the_round_ends_after_the_rules(self):
        # seen on Home Assistant: every import logged "No AI set up" with its traceback
        db.save_recipe({"title": "Dal", "ingredients": ["250 g Linsen"], "steps": ["Kochen."]})
        with mock.patch("ai.configured", return_value=False), mock.patch("ai.question_json") as q, \
                mock.patch("traceback.print_exc") as tb:
            classify.once(pause=0)
        q.assert_not_called()
        tb.assert_not_called()
        self.assertEqual(db.one("SELECT classification FROM recipes")["classification"], "rule")
