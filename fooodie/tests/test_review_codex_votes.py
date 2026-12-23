# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, findings 13–15): a vote is one step (two at once leave one yes per person and
day, the replacement after a no runs once it is stored); a plan by hand is stored as a whole or not at all; a dish
suggested before becomes part of the plan, and a plan of nothing new is refused."""
import threading
import time
from unittest import mock

import db
import plan
from tests.test_plan_more import A, B, Base, day_in


class Votes(Base):
    def test_two_yes_votes_at_once_leave_one(self):
        d = day_in(1)
        v1, v2 = plan.suggest(d, self.dal, B), plan.suggest(d, self.curry, B)
        real = time.time

        def slow():               # both have dropped the other yes before either stores its own
            time.sleep(0.2)
            return real()
        failed = []

        def vote(v):                 # an error in a thread is not raised by join(): collected (Copilot)
            try:
                plan.vote(v, A, "yes")
            except (plan.Error, db.sqlite3.Error) as e:
                failed.append(e)
        with mock.patch.object(plan.time, "time", side_effect=slow):
            threads = [threading.Thread(target=vote, args=(v,)) for v in (v1, v2)]
            for t in threads:
                t.start()
            for t in threads:
                t.join(10)
                self.assertFalse(t.is_alive())
        self.assertEqual(failed, [])                                          # both votes went through
        self.assertEqual(db.one("SELECT COUNT(*) n FROM votes WHERE who=? AND value='yes'", A)["n"], 1)

    def test_the_replacement_after_a_no_comes_once_it_is_stored(self):       # (guards the new order, passed before too)
        v = plan.suggest(day_in(1), self.dal, B)
        seen = []
        with mock.patch.object(plan, "fallback", side_effect=lambda d, who: seen.append(
                (db._lock._is_owned(), db.one("SELECT value FROM votes WHERE suggestion_id=? AND who=?", v, A)["value"]))):
            plan.vote(v, A, "no")
        self.assertEqual(seen, [(False, "no")])
        self.assertRaises(plan.Error, plan.vote, 999999, A, "yes")
        self.assertRaises(plan.Error, plan.vote, v, A, "vielleicht")
        plan.vote(v, A, "away")
        self.assertIsNone(db.one("SELECT 1 FROM votes WHERE suggestion_id=? AND who=?", v, A))


class ManualPlan(Base):
    def count(self):
        return [db.one("SELECT COUNT(*) n FROM %s" % t)["n"] for t in ("plans", "suggestions", "votes", "approvals")]

    def test_a_failing_day_stores_nothing(self):
        before = self.count()
        with self.assertRaises(plan.Error):
            plan.manual_plan(A, {day_in(1): self.dal, day_in(2): 999999})        # the second recipe is gone
        self.assertEqual(self.count(), before)
        with self.assertRaises(plan.Error):
            plan.manual_plan(A, {day_in(1): "Dal"})
        self.assertEqual(self.count(), before)
        same = plan.date_near(day_in(1)).isocalendar()                       # the same day written twice
        with self.assertRaises(plan.Error):
            plan.manual_plan(A, {day_in(1): self.dal, "%d-W%02d-%d" % tuple(same): self.curry})
        self.assertEqual(self.count(), before)

    def test_a_dish_suggested_before_becomes_part_of_the_plan(self):
        plan.suggest(day_in(1), self.dal, B)                                   # by hand, no plan
        info = plan.manual_plan(A, {day_in(1): self.dal, day_in(2): self.curry})
        self.assertEqual([t["date"] for t in info["days"]], [day_in(1), day_in(2)])
        # fully in that plan already: refused, nothing new stored
        before = self.count()
        with self.assertRaises(plan.Error):
            plan.manual_plan(B, {day_in(1): self.dal, day_in(2): self.curry})
        self.assertEqual(self.count(), before)
        # partly: only the new day belongs to the new plan, the other plan keeps its day
        other = plan.manual_plan(B, {day_in(2): self.curry, day_in(3): self.dal})
        self.assertEqual([t["date"] for t in other["days"]], [day_in(3)])
        self.assertEqual([t["date"] for t in plan.plan_info(info["id"])["days"]], [day_in(1), day_in(2)])
