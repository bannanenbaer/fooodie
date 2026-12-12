# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Security scan of 2026-12-12, planning: limits for side dishes (F13), polls (F26) and notes (F35), only checked values
in the planning round (F17), and what an admin fixed stays fixed (F24, F34)."""
from unittest import mock

import api
import db
import plan
from tests.test_plan_more import A, B, Base, day_in


class FixedStaysFixed(Base):
    def test_withdrawing_does_not_remove_a_fixed_or_past_dish(self):
        v = plan.suggest(day_in(1), self.dal, B)
        plan.fix(v, A)
        with self.assertRaises(plan.Error):
            plan.withdraw(v, B)                                       # F24: fixed by the admin
        self.assertRaises(plan.Error, plan.suggestion_delete, v, B)
        old = plan.suggest(day_in(2), self.curry, B)
        db.run("UPDATE suggestions SET date=? WHERE id=?", day_in(-3), old)
        with self.assertRaises(plan.Error):
            plan.withdraw(old, B)                                      # a past day
        self.assertEqual(db.one("SELECT COUNT(*) n FROM suggestions")["n"], 2)
        mine = plan.suggest(day_in(3), self.curry, B)
        plan.withdraw(mine, B)                                         # an open one of your own: as before
        own_fixed = plan.suggest(day_in(4), self.dal, A)
        plan.fix(own_fixed, A)
        plan.withdraw(own_fixed, A)                                    # an admin may

    def test_the_ai_does_not_unfix_a_day_an_admin_fixed_meanwhile(self):
        date = day_in(2)

        def ai_plan(who, d, n, **kw):
            v = plan.suggest(date, self.curry, A)
            db.run("UPDATE suggestions SET fixed=1 WHERE date=?", date)   # the admin fixes the day while the AI thinks
            return {"days": [{"suggestion_id": v, "date": date}]}
        with mock.patch.object(plan, "ai_plan", side_effect=ai_plan), mock.patch.object(plan, "vote"):
            plan.ai_day(B, date)
        self.assertTrue(db.one("SELECT fixed FROM suggestions WHERE date=?", date)["fixed"])   # F34


class Limits(Base):
    def test_side_dishes_per_day_are_limited(self):
        for i in range(plan.SIDES_MAX):
            plan.course_add(day_in(1), "side", A, text="Salat %d" % i)
        with self.assertRaises(plan.Error):
            plan.course_add(day_in(1), "side", A, text="noch einer")     # F13
        plan.course_add(day_in(2), "side", A, text="Salat")               # another day: free
        self.assertEqual(len(plan.courses(day_in(1))), plan.SIDES_MAX)

    def test_a_new_poll_replaces_the_authors_open_one(self):
        plan.suggest(day_in(1), self.dal, A)
        for _ in range(5):
            plan.poll_create(A, day_in(0), 3)
        plan.poll_create(A, day_in(0), 3, only=A)                         # a test poll stays apart
        plan.poll_create(B, day_in(0), 3)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM polls WHERE author=? AND only IS NULL", A)["n"], 1)   # F26
        self.assertEqual(db.one("SELECT COUNT(*) n FROM polls")["n"], 3)
        with mock.patch("plan.time.time", side_effect=RuntimeError("disk")), self.assertRaises(RuntimeError):
            plan.poll_create(A, day_in(0), 3)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM polls WHERE author=? AND only IS NULL", A)["n"], 1)   # old one kept

    def test_notes_per_recipe_are_limited_and_admins_clean_up(self):
        c = api.Caller(B, "u2")
        with mock.patch.object(api, "COMMENTS_MAX", 3):
            for i in range(3):
                api.route(c, "POST", "/recipe/%d/comment" % self.dal, {}, {"text": "Notiz %d" % i})
            with self.assertRaises(plan.Error):
                api.route(c, "POST", "/recipe/%d/comment" % self.dal, {}, {"text": "zu viel"})     # F35
        note = db.one("SELECT id FROM comments LIMIT 1")["id"]
        with self.assertRaises(plan.Error):
            api.route(api.Caller(plan.voters()[2], "u3"), "POST", "/recipe/%d/comment_away" % self.dal, {}, {"id": note})
        api.route(api.Caller(A, "u1"), "POST", "/recipe/%d/comment_away" % self.dal, {}, {"id": note})     # the admin may
        self.assertEqual(db.one("SELECT COUNT(*) n FROM comments")["n"], 2)


class PlanningRound(Base):
    def setUp(self):
        super().setUp()
        self.addCleanup(api._round.update, active=False)
        api._round.update(active=True, date=None, recipe_id=None, start=None, days=7)
        p = mock.patch.object(api, "round_send")
        p.start()
        self.addCleanup(p.stop)

    def test_only_checked_values_reach_the_round(self):
        for bad in ({"date": "x"}, {"start": {"a": [1] * 1000}}, {"recipe_id": float("nan")}, {"recipe_id": "abc"},
                    {"days": "many"}, {"date": "2999-01-01"}):
            with self.subTest(str(bad)[:30]), self.assertRaises(plan.Error):
                api.round_focus(bad)
        self.assertEqual((api._round["date"], api._round["recipe_id"], api._round["days"]), (None, None, 7))   # F17
        r = api.round_focus({"date": day_in(1), "recipe_id": str(self.dal), "start": "", "days": 400})
        self.assertEqual((r["date"], r["recipe_id"], r["start"], r["days"]), (day_in(1), self.dal, None, plan.MAX_DAYS))
        self.assertIsNone(api.round_focus({"recipe_id": None})["recipe_id"])

    def test_ending_the_round_forgets_its_period(self):
        api._round.update(start=day_in(0), days=5)
        with mock.patch("ha.available", return_value=False):
            r = api.round_end(A)
        self.assertEqual((r["start"], r["days"]), (None, None))
