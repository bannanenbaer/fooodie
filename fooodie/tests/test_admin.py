# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Admin rights in the plan (1.8.0): fix without a vote, clear a day, approve a plan made by hand for everyone."""
import datetime as dt
import unittest
from unittest import mock

import db as db
import plan

B, S, W = "Alex Example", "Sam Example", "Kim Example"


def recipe(title):
    return db.save_recipe({"title": title, "ingredients": ["1 Zwiebel"], "steps": ["Kochen."]})


def day_in(n):
    return (plan.today() + dt.timedelta(days=n)).isoformat()


class Admin(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.a, self.b = recipe("Gulasch"), recipe("Linsensuppe")
        self.d = day_in(3)

    def test_fix_fails_majority(self):
        va = plan.suggest(self.d, self.a, S)
        plan.vote(va, W, "yes")                       # majority for goulash
        vb = plan.suggest(self.d, self.b, B)
        self.assertEqual(plan.day(self.d)["winner"], va)
        t = plan.fix(vb, B)
        self.assertEqual((t["winner"], t["status"], t["fixed_by"]), (vb, "fixed", B))
        t = plan.fix(vb, B, fixed=False)             # release: the vote counts again
        self.assertEqual(t["winner"], va)

    def test_only_admin(self):
        v = plan.suggest(self.d, self.a, S)
        with self.assertRaises(plan.Error):
            plan.fix(v, S)
        with self.assertRaises(plan.Error):
            plan.day_empty(self.d, S)

    def test_day_empty(self):
        v = plan.suggest(self.d, self.a, S)
        plan.vote(v, W, "no")
        t = plan.day_empty(self.d, B)
        self.assertEqual((t["suggestions"], t["status"]), ([], "empty"))
        self.assertIsNone(db.one("SELECT 1 FROM votes WHERE suggestion_id=?", v))

    def test_plan_for_all(self):
        p = plan.manual_plan(S, {self.d: self.a, day_in(4): self.b})
        self.assertFalse(p["approved"])
        different = plan.change(self.d, self.b, W)          # Kim wants something else on the first day
        plan.vote(different, S, "yes")
        p = plan.for_all_approve(p["id"], B)
        self.assertTrue(p["approved"])
        self.assertEqual(p["missing"], [])
        self.assertEqual(plan.winner_recipe(self.d), self.a)   # the plan applies, the change loses
        self.assertEqual(plan.day(self.d)["status"], "fixed")



class SwipePoll(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        self.a, self.b = recipe("Gulasch"), recipe("Linsensuppe")

    def test_empty_period(self):
        with self.assertRaises(plan.Error):
            plan.poll_create(S, day_in(1), 3)

    def test_cards_pro_person(self):
        plan.suggest(day_in(1), self.a, S)               # Sam is already in favour
        vb = plan.suggest(day_in(2), self.b, S)
        a = plan.poll_create(S, day_in(0), 7)
        self.assertEqual(a["dishes"], 2)
        self.assertEqual(plan.open_cards(S)["cards"], [])          # Sam has already voted for both
        k = plan.open_cards(W)["cards"]
        self.assertEqual([x["title"] for x in k], ["Gulasch", "Linsensuppe"])
        plan.vote(vb, W, "no")
        self.assertEqual([x["title"] for x in plan.open_cards(W)["cards"]], ["Gulasch"])
        self.assertEqual(plan.open_cards("Kiosk")["cards"], [])

    def test_rejected_is_done_and_its_replacement_open(self):
        vid = plan.suggest(day_in(1), self.a, S)
        plan.poll_create(S, day_in(0), 7)
        with mock.patch.object(plan, "rejected", side_effect=lambda v: v["id"] == vid):
            self.assertEqual(plan.open_cards(W)["cards"], [])
            plan.suggest(day_in(1), self.b, S)
            self.assertEqual([k["title"] for k in plan.open_cards(W)["cards"]], ["Linsensuppe"])
        half = len(plan.voters()) // 2
        self.assertFalse(plan.rejected({"against": ["x"] * half}))
        self.assertTrue(plan.rejected({"against": ["x"] * (half + 1)}))

    def test_a_yes_settles_the_day_until_something_new_is_suggested(self):
        first, second = plan.suggest(day_in(1), self.a, S), plan.suggest(day_in(1), self.b, B)
        plan.poll_create(S, day_in(0), 7)
        self.assertEqual(len(plan.open_cards(W)["cards"]), 2)
        plan.vote(first, W, "yes")
        plan.vote(second, W, "yes")                       # takes the first yes back
        self.assertEqual(plan.open_cards(W)["cards"], [])
        with mock.patch.object(plan.time, "time", return_value=plan.time.time() + 5):
            plan.suggest(day_in(1), recipe("Curry"), S)
        self.assertEqual(len(plan.open_cards(W)["cards"]), 1)

    def test_a_yes_for_a_rejected_dish_settles_nothing(self):
        older, rejected = plan.suggest(day_in(1), self.a, S), plan.suggest(day_in(1), self.b, S)
        plan.poll_create(S, day_in(0), 7)
        plan.vote(rejected, W, "yes")
        self.assertEqual(plan.open_cards(W)["cards"], [])
        with mock.patch.object(plan, "rejected", side_effect=lambda v: v["id"] == rejected):
            self.assertEqual([k["suggestion_id"] for k in plan.open_cards(W)["cards"]], [older])

    def test_fixed_needs_no_vote(self):
        v = plan.suggest(day_in(1), self.a, S)
        plan.poll_create(S, day_in(0), 7)
        plan.fix(v, B)
        self.assertEqual(plan.open_cards(W)["cards"], [])

    def test_test_round_only_for_one(self):
        plan.suggest(day_in(1), self.a, S)
        plan.poll_create(B, day_in(0), 7, only=B)
        self.assertEqual(len(plan.open_cards(B)["cards"]), 1)
        self.assertEqual(plan.open_cards(W)["cards"], [])


if __name__ == "__main__":
    unittest.main()
