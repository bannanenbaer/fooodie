# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Reminders and configurable rules (1.13.0)."""
import datetime as dt
import unittest
from unittest import mock

import db as db
import plan
import reminders
import settings

B, S, W = "Alex Example", "Sam Example", "Kim Example"
SATURDAY = dt.date(2026, 11, 21)


def recipe(title, ingr):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."]})


class Reminder(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);")
        settings.current.clear()

    def tearDown(self):
        settings.current.clear()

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

    def test_leftovers_and_other_activities_need_no_shopping(self):
        mo = "2026-11-23"
        rid = recipe("Reste", ["Reste vom Vortag"])
        db.run("UPDATE recipes SET status='activity' WHERE id=?", rid)
        with mock.patch.object(plan, "today", return_value=SATURDAY):
            plan.suggest(mo, rid, B)
            self.assertEqual(reminders.missing_shopping(SATURDAY, []), [])

    def test_ticked_off_counts_as_bought(self):
        mo = "2026-11-23"
        rid = recipe("Albondigas", ["500 g Hackfleisch"])
        with mock.patch.object(plan, "today", return_value=SATURDAY):
            plan.suggest(mo, rid, B)
            db.run("INSERT INTO shopped VALUES (?,?,?)", mo, rid, 0)
            # the list hands over only open entries: once ticked off, the meat is bought and nothing is reminded
            self.assertEqual(reminders.missing_shopping(SATURDAY, []), [])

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
        settings.current.update(vote_remind=True, thaw_remind=True, shopping_check=True)   # off by default since 0.9.3.3
        sent = []
        now = dt.datetime.combine(dt.date.today(), dt.time(19, 5))
        tomorrow = (now.date() + dt.timedelta(days=1)).isoformat()
        plan.suggest(tomorrow, recipe("Gulasch", ["800 g Rindfleisch"]), B)
        settings.current.update(vote_remind=False, shopping_check=False)
        reminders.check(now, lambda n, t, x, z: sent.append(t), list)
        reminders.check(now, lambda n, t, x, z: sent.append(t), list)
        self.assertEqual(sent, ["🧊 Ans Auftauen denken"])

    def test_missed_in_the_evening_the_thaw_reminder_comes_once_in_the_morning(self):
        settings.current.update(thaw_remind=True)
        day = dt.date.today()
        plan.suggest(day.isoformat(), recipe("Gulasch", ["800 g Rindfleisch"]), B)
        said = []

        def at(hour, days=0, reached=(B,)):
            said.clear()
            now = dt.datetime.combine(day + dt.timedelta(days=days), dt.time(hour, 5))
            reminders.check(now, lambda n, t, x, z: said.append(x) or list(reached), list)
            return list(said)
        self.assertEqual((at(3), at(6), at(12), at(15)), ([], [], [], []))         # Fooodie was off in the evening
        self.assertEqual(at(8), ["Heute gibt es Gulasch – Rindfleisch aus dem Tiefkühler holen, falls eingefroren."])
        self.assertEqual((at(8), at(9)), ([], []))
        db.run("DELETE FROM reminded")                                             # the phones are not there yet
        tries = [len(at(h, 0, reached)) for h, reached in ((8, ()), (8, ()), (9, (B,)), (10, (B,)))]
        self.assertEqual(tries, [1, 0, 1, 0])
        for reached, morning in ((), 1), ((B,), 0):
            with self.subTest(reached=reached):
                db.run("DELETE FROM reminded")
                self.assertIn("Morgen gibt es Gulasch", at(19, -1, reached)[0])
                self.assertEqual(len(at(8)), morning)
        db.run("DELETE FROM reminded")
        with mock.patch.object(reminders, "thaw", side_effect=ValueError):         # it failed in the evening
            self.assertEqual(at(19, -1), [])
        self.assertEqual(len(at(8)), 1)
        settings.current.update(thaw_remind=False)
        db.run("DELETE FROM reminded")
        self.assertEqual(at(9), [])
        settings.current.update(thaw_remind=True)
        self.assertEqual(len(at(9, 0, ())), 1)                                     # switched on in the same quarter
        self.assertEqual(at(9), [])                                                # nobody reached: not every minute
        with mock.patch.object(reminders, "_due", side_effect=lambda kind, now: kind == "thaw"), \
                mock.patch.object(reminders, "thaw", return_value={"title": "Gulasch", "ingredients": ["Rindfleisch"]}):
            self.assertEqual([x.split()[0] for x in at(11)], ["Morgen", "Heute"])          # both are due at once

    def test_nothing_to_thaw_in_the_evening_is_not_missed(self):
        settings.current.update(thaw_remind=True)
        day, said = dt.date.today(), []
        for days, hour in ((-1, 19), (0, 8)):
            now = dt.datetime.combine(day + dt.timedelta(days=days), dt.time(hour, 5))
            reminders.check(now, lambda n, t, x, z: said.append(x), list)
            plan.suggest(day.isoformat(), recipe("Gulasch", ["800 g Rindfleisch"]), B)        # planned only later
        self.assertEqual(said, [])

    def test_rule_all_must_agree(self):
        d = (plan.today() + dt.timedelta(days=5)).isoformat()
        v = plan.suggest(d, recipe("Suppe", ["1 Zwiebel"]), B)
        plan.vote(v, S, "yes")
        self.assertEqual(plan.day(d)["status"], "majority")
        settings.current["decision"] = "all"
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
