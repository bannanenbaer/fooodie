# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Reminders and configurable rules (1.13.0)."""
import datetime as dt
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")   # the tests check the German texts
os.environ["FOOODIE_VOTERS"] = "Alex Example,Sam Example,Kim Example"

import settings  # noqa: E402
import reminders  # noqa: E402
import plan  # noqa: E402
import db as db  # noqa: E402

B, S, W = "Alex Example", "Sam Example", "Kim Example"
SATURDAY = dt.date(2026, 11, 21)


def recipe(title, ingr):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."]})


class Reminder(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        settings._values.clear()

    def tearDown(self):
        settings._values.clear()

    def test_saturday_checks_also_monday(self):
        self.assertEqual(reminders.to_to_check_days(SATURDAY), [dt.date(2026, 11, 22), dt.date(2026, 11, 23)])
        self.assertEqual(reminders.to_to_check_days(dt.date(2026, 11, 18)), [dt.date(2026, 11, 19)])

    def test_shopping_missing(self):
        mo = "2026-11-23"
        rid = recipe("Albondigas", ["500 g Hackfleisch", "1 Paprika"])
        with mock.patch.object(plan, "today", return_value=SATURDAY):
            plan.suggest(mo, rid, B)
            f = reminders.missing_shopping(SATURDAY, [])
            self.assertEqual((f[0]["title"], f[0]["kind"]), ("Albondigas", "not_on_list"))
            db.run("INSERT INTO shopped VALUES (?,?,?)", mo, rid, 0)
            f = reminders.missing_shopping(SATURDAY, ["500 g Hackfleisch", "Milch"])
            self.assertEqual((f[0]["kind"], f[0]["ingredients"]), ("pending", ["500 g Hackfleisch"]))
            self.assertEqual(reminders.missing_shopping(SATURDAY, ["Milch"]), [])

    def test_thaw(self):
        tomorrow = dt.date.today() + dt.timedelta(days=1)
        plan.suggest(tomorrow.isoformat(), recipe("Gulasch", ["800 g Rindfleisch", "2 Zwiebeln"]), B)
        a = reminders.thaw(tomorrow)
        self.assertEqual(a["title"], "Gulasch")
        self.assertTrue(any("Rind" in z for z in a["ingredients"]))
        db.reconnect(":memory:")
        plan.suggest(tomorrow.isoformat(), recipe("Linsensuppe", ["250 g Linsen"]), B)
        self.assertIsNone(reminders.thaw(tomorrow))

    def test_only_once_at_day(self):
        sent = []
        now = dt.datetime.combine(dt.date.today(), dt.time(19, 5))
        tomorrow = (now.date() + dt.timedelta(days=1)).isoformat()
        plan.suggest(tomorrow, recipe("Gulasch", ["800 g Rindfleisch"]), B)
        settings._values.update(vote_remind=False, shopping_check=False)
        reminders.check(now, lambda n, t, x, z: sent.append(t), lambda: [])
        reminders.check(now, lambda n, t, x, z: sent.append(t), lambda: [])
        self.assertEqual(sent, ["🧊 Ans Auftauen denken"])

    def test_rule_all_must_agree(self):
        d = (plan.today() + dt.timedelta(days=5)).isoformat()
        v = plan.suggest(d, recipe("Suppe", ["1 Zwiebel"]), B)
        plan.vote(v, S, "yes")
        self.assertEqual(plan.day(d)["status"], "majority")
        settings._values["decision"] = "all"
        self.assertEqual(plan.day(d)["status"], "pending")
        plan.vote(v, W, "yes")
        self.assertEqual(plan.day(d)["status"], "majority")

    def test_setting_check(self):
        with self.assertRaises(ValueError):
            settings.apply({"max_meat_days": 9})
        with self.assertRaises(ValueError):
            settings.apply({"voters": []})
        r = settings.apply({"thaw_time": "7:5", "no_shopping_days": ["Sun", "Sat", "xx"]})
        self.assertEqual(r["values"]["thaw_time"], "07:05")
        self.assertEqual(r["values"]["no_shopping_days"], ["Sat", "Sun"])
        self.assertFalse(r["saved"])           # without Supervisor only in memory


if __name__ == "__main__":
    unittest.main()
