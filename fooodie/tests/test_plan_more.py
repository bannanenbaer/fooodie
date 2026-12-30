# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""plan: error paths of suggesting, voting, moving, fixing, courses and plans, the “everyone must agree” decision,
the AI replacement after a rejection and the overview with preferences and a running web search."""
import datetime as dt
import os
import sqlite3
import unittest
from unittest import mock

import db
import plan
import settings

NAMES = os.environ["FOOODIE_VOTERS"]

A, B, C = NAMES.split(",")[:3]


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


class Base(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        p = mock.patch.dict(os.environ, {"FOOODIE_VOTERS": NAMES, "ADMINS": A})
        p.start()
        self.addCleanup(p.stop)
        plan.request_end()
        self.dal = db.save_recipe({"title": "Dal", "ingredients": ["200 g Linsen"], "steps": ["Kochen."]})
        self.curry = db.save_recipe({"title": "Curry", "ingredients": ["1 Zucchini"], "steps": ["Kochen."]})


class Errors(Base):
    def test_suggest_vote_move_fix(self):
        self.assertRaises(plan.Error, plan.suggest, day_in(1), 999999, A)
        self.assertRaises(plan.Error, plan.vote, 999999, A, "yes")
        v = plan.suggest(day_in(1), self.dal, A)
        plan.vote(v, B, "yes")
        plan.vote(v, B, "away")                              # take the vote back
        self.assertIsNone(db.one("SELECT 1 FROM votes WHERE suggestion_id=? AND who=?", v, B))
        self.assertRaises(plan.Error, plan.vote, v, B, "maybe")
        plan.move(day_in(1), day_in(1), A)                   # same day: nothing
        self.assertRaises(plan.Error, plan.move, day_in(5), day_in(6), B)
        db.run("INSERT INTO shopped VALUES (?,?,?)", day_in(1), self.dal, 1.0)
        plan.suggest(day_in(2), self.curry, B)
        db.run("INSERT INTO shopped VALUES (?,?,?)", day_in(2), self.curry, 1.0)
        plan.move(day_in(1), day_in(2), B)
        self.assertEqual(db.one("SELECT recipe_id FROM shopped WHERE date=?", day_in(2))["recipe_id"], self.dal)
        self.assertRaises(plan.Error, plan.fix, 999999, A)
        self.assertRaises(plan.Error, plan.for_all_approve, 999999, A)
        self.assertRaises(plan.Error, plan.approve, 999999, A)
        self.assertIsNone(plan.plan_info(999999))

    def test_learning_errors_never_block_deleting(self):
        v = plan.suggest(day_in(1), self.dal, A)
        with mock.patch("learning.backup_before_delete", side_effect=RuntimeError()), mock.patch("traceback.print_exc"):
            self.assertEqual(plan.day_empty(day_in(1), A)["suggestions"], [])
        v = plan.suggest(day_in(1), self.dal, A)
        with mock.patch("learning.backup_suggestion", side_effect=RuntimeError()), mock.patch("traceback.print_exc"):
            plan.suggestion_delete(v, A)
        self.assertRaises(plan.Error, plan.suggestion_delete, v, A)
        v = plan.suggest(day_in(2), self.dal, B)
        plan.vote(v, C, "yes")
        self.assertRaises(plan.Error, plan.withdraw, v, B)    # others are in favour

    def test_courses_and_manual_plan(self):
        self.assertRaises(plan.Error, plan.course_add, day_in(1), "dessert", A, recipe_id=999999)
        self.assertRaises(plan.Error, plan.course_remove, 999999, A)
        self.assertRaises(plan.Error, plan.manual_plan, A, {day_in(i): self.dal for i in range(plan.MAX_DAYS + 1)})
        self.assertRaises(plan.Error, plan.manual_plan, A, {})
        self.assertRaises(plan.Error, plan.manual_plan, A, {day_in(200): self.dal})


class Decision(Base):
    def test_everyone_must_agree(self):
        with mock.patch.dict(settings.current, {"decision": "all", "draw_days_before": 1}):
            v = plan.suggest(day_in(5), self.dal, A)
            plan.suggest(day_in(5), self.curry, B)
            self.assertEqual(plan.day(day_in(5))["status"], "pending")
            plan.vote(v, B, "yes")
            plan.vote(v, C, "yes")
            self.assertEqual(plan.day(day_in(5))["status"], "majority")


class Fallback(Base):
    def test_ai_replaces_a_rejected_day_but_not_forever(self):
        self.assertIsNone(plan.fallback(day_in(-3), A))
        v = plan.suggest(day_in(1), self.dal, A)
        with mock.patch.object(plan, "ai_plan", return_value={"days": [1]}) as ai:
            for w in (A, B, C):
                plan.vote(v, w, "no")
        self.assertTrue(ai.called)
        with mock.patch.object(plan, "ai_plan", side_effect=plan.Error("none")):
            self.assertIsNone(plan.fallback(day_in(1), A))
        with mock.patch.object(plan, "ai_plan", side_effect=RuntimeError()), mock.patch("traceback.print_exc"):
            self.assertIsNone(plan.fallback(day_in(1), A))
        for _i in range(plan.MAX_FALLBACK):
            db.run("INSERT INTO suggestions (date, recipe_id, author, ts, source) VALUES (?,?,?,?,?)", day_in(1), self.curry, "AI", 1.0, "ai")
        with mock.patch.object(plan, "day", return_value={"status": "rejected"}):
            self.assertIsNone(plan.fallback(day_in(1), A))

    def test_ai_day_rules(self):
        self.assertRaises(plan.Error, plan.ai_day, A, day_in(-2))
        v = plan.suggest(day_in(1), self.dal, A)
        plan.fix(v, A)
        self.assertRaises(plan.Error, plan.ai_day, B, day_in(1))
        with mock.patch.object(plan, "ai_plan", return_value={"days": [{"suggestion_id": v}]}):
            self.assertIn("day", plan.ai_day(A, day_in(1), fixed=True))


class AiPlan(Base):
    def test_no_recipes_and_full_days(self):
        db.run("DELETE FROM recipes")
        self.assertRaises(plan.Error, plan.ai_plan, A, days=1)
        db.save_recipe({"title": "Kuchen", "ingredients": ["200 g Mehl", "100 g Zucker"], "steps": ["Backen."]})
        with mock.patch.dict(settings.current, {"only_main_dishes": True}):
            self.assertRaises(plan.Error, plan.ai_plan, A, days=1, do_search=False)

    def test_web_search_when_nothing_fits(self):
        with mock.patch.object(plan, "SEARCH", return_value=[day_in(0)]) as search, \
                mock.patch.dict(settings.current, {"search_recipes": True, "repeat_after_days": 300}), \
                mock.patch("preferences.planning_entries", side_effect=OSError("key not readable")), \
                mock.patch("pantry.soon_expiring", side_effect=sqlite3.OperationalError("database is locked")), \
                mock.patch("learning.learned", side_effect=RuntimeError()), mock.patch("traceback.print_exc"):
            db.run("INSERT INTO suggestions (date, recipe_id, author, ts) VALUES (?,?,?,?)", day_in(-3), self.dal, A, 1.0)
            db.run("INSERT INTO suggestions (date, recipe_id, author, ts) VALUES (?,?,?,?)", day_in(-2), self.curry, A, 1.0)
            info = plan.ai_plan(A, days=2, rnd=__import__("random").Random(1))
        self.assertTrue(search.called or info["days"])

    def test_overview_marks_running_search(self):
        import recipe_search
        with mock.patch.dict(recipe_search.running, {day_in(0): 1.0}), \
                mock.patch("preferences.planning_entries", side_effect=OSError("key not readable")):
            o = plan.overview(days=1, who=A)
            self.assertEqual(o["utc_offset"] * 60, dt.datetime.now().astimezone().utcoffset().total_seconds())
        self.assertTrue(o["days"][0]["searches"])
        v = plan.suggest(day_in(0), self.dal, A)
        with mock.patch("preferences.planning_entries", return_value=[{"who": B, "kind": "allergy", "value": "linsen"}]), \
                mock.patch("preferences.hits", return_value={"allergy": [B]}):
            o = plan.overview(days=1, who=A)
        self.assertTrue(o["days"][0]["suggestions"][0]["fits_not"])
        self.assertEqual(o["days"][0]["suggestions"][0]["id"], v)


if __name__ == "__main__":
    unittest.main()
