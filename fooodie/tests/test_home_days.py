# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Whole day at home (off by default): a button per day – everything for it is there, the day does not come onto the
shopping list again; tapping again takes it back (Benno, 20.12.2026)."""
import datetime as dt
import unittest
from unittest import mock

import ai
import api
import db
import plan
import reminders
import settings
import shopping
from tests.test_bought import B, Base, recipe

TODAY = dt.date(2026, 12, 21)


def day(n):
    return (TODAY + dt.timedelta(days=n)).isoformat()


class AtHome(Base):
    def setUp(self):
        super().setUp()
        for p in (mock.patch.object(plan, "today", return_value=TODAY),
                  mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI"))):
            p.start()
            self.addCleanup(p.stop)
        self.curry = recipe("Curry", ["500 g Hähnchenbrust", "1 Dose Kokosmilch"])
        self.soup = recipe("Suppe", ["1 kg Kartoffeln"])
        plan.suggest(day(1), self.curry, B)
        plan.course_add(day(1), "dessert", B, text="1 Becher Joghurt")
        plan.suggest(day(2), self.soup, B)

    def test_off_by_default(self):
        self.assertEqual(settings.value("home_days"), False)
        db.run("INSERT INTO home_days VALUES (?,?,?,?)", day(1), plan.meals_of(day(1)), B, 1.0)   # a mark from before: nothing
        self.assertEqual(shopping.home_dates(), set())
        self.assertFalse(plan.day(day(1))["at_home"])
        with self.assertRaises(plan.Error):
            shopping.home(day(1), True, B)
        self.assertTrue([x for x in shopping.compute([], start=day(0), days=3)["items"] if "hnchen" in x])

    def test_the_day_is_done_and_comes_back_when_taken_back(self):
        settings.current["home_days"] = True
        self.assertEqual(shopping.home("2026-12-22", True, B), {"home": True})
        self.assertTrue(plan.day(day(1))["at_home"])
        steps = shopping.compute([], start=day(0), days=3, only_days=True, remember=False)
        self.assertEqual([t["date"] for t in steps["days"]], [day(2)])
        self.assertEqual(steps["at_home"], [{"date": day(1), "title": "Curry + 1 Becher Joghurt"}])
        items = shopping.compute([], start=day(0), days=3)["items"]
        self.assertFalse([x for x in items if "hnchen" in x or "Joghurt" in x])
        self.assertTrue([x for x in items if "Kartoffeln" in x])
        self.assertIsNone(db.one("SELECT 1 FROM shopped WHERE date=?", day(1)))   # not taken over: it can come back
        self.assertEqual(shopping.home(day(1), False, B), {"home": False})
        self.assertTrue([x for x in shopping.compute([], start=day(0), days=3)["items"] if "hnchen" in x])

    def test_a_marked_day_without_dishes_is_not_listed(self):
        settings.current["home_days"] = True
        shopping.home(day(3), True, B)
        self.assertEqual(shopping.compute([], start=day(0), days=5, only_days=True, remember=False)["at_home"], [])

    def test_only_people_who_plan(self):
        settings.current["home_days"] = True
        with self.assertRaises(plan.Error):
            shopping.home(day(1), True, "Nobody Known")

    def test_no_reminder_for_a_day_at_home(self):
        settings.current["home_days"] = True
        self.assertTrue(reminders.missing_shopping(TODAY, []))
        shopping.home(day(1), True, B)
        self.assertEqual([m["date"] for m in reminders.missing_shopping(TODAY, [])], [])

    def test_the_route_takes_only_true_as_on(self):
        settings.current["home_days"] = True
        with mock.patch.object(shopping, "home", return_value={"home": True}) as h:
            for value, on in ((True, True), ("false", False), (1, False)):
                api.route(api.Caller(None, None, B), "POST", "/shopping/home", {}, {"date": day(1), "home": value})
                self.assertEqual(h.call_args.args, (day(1), on, B))
        with self.assertRaises(plan.Error):
            shopping.home(None, True, B)

    def test_another_dish_on_the_day_is_shopped_for_again(self):
        settings.current["home_days"] = True
        shopping.home(day(1), True, B)
        self.assertEqual(shopping.home_dates(), {day(1)})
        plan.fix(plan.suggest(day(1), self.soup, B), B)                       # an admin fixes the soup
        self.assertEqual(shopping.home_dates(), set())                       # the soup now: not marked
        self.assertFalse(plan.day(day(1))["at_home"])
        self.assertTrue([x for x in shopping.compute([], start=day(1), days=1)["items"] if "Kartoffeln" in x])

    def test_past_marks_count_for_nothing_and_go(self):
        settings.current["home_days"] = True
        db.run("INSERT INTO home_days VALUES (?,?,?,?)", day(-2), plan.meals_of(day(-2)), B, 1.0)
        self.assertEqual(shopping.home_dates(), set())
        self.assertFalse(plan.day(day(-2))["at_home"])                       # CodeRabbit on #195: the plan says so too
        with self.assertRaises(plan.Error):                                    # … and no new mark for a past day
            shopping.home(day(-1), True, B)
        with self.assertRaises(plan.Error):
            shopping.home(day(-1), False, B)
        self.assertEqual(shopping.home(day(0), True, B), {"home": True})       # today still counts
        shopping.home(day(0), False, B)
        shopping.home(day(1), True, B)
        self.assertEqual([r["date"] for r in db.rows("SELECT date FROM home_days")], [day(1)])

    def test_an_emptied_day_planned_again_is_shopped_for(self):
        # CodeRabbit on #195: the same recipe again after the day was emptied is another meal
        settings.current["home_days"] = True
        shopping.home(day(2), True, B)
        with mock.patch.object(plan, "is_admin", return_value=True):
            plan.day_empty(day(2), B)
        self.assertIsNone(db.one("SELECT 1 FROM home_days WHERE date=?", day(2)))
        plan.suggest(day(2), self.soup, B)
        db.run("INSERT OR REPLACE INTO home_days VALUES (?,?,?,?)", day(2), "%s|" % self.soup, B, 1.0)   # recipe only
        self.assertFalse(plan.day(day(2))["at_home"])
        shopping.home(day(2), True, B)
        self.assertEqual(shopping.home_dates(), {day(2)})
        first = plan.day(day(2))["suggestions"][0]["id"]
        db.run("DELETE FROM votes WHERE suggestion_id=?", first)
        db.run("DELETE FROM suggestions WHERE id=?", first)                    # withdrawn another way, suggested again
        with mock.patch.object(plan.time, "time", return_value=4e9):
            again = plan.suggest(day(2), self.soup, B)
        self.assertGreater(again, first)
        db.run("UPDATE suggestions SET id=? WHERE id=?", first, again)   # only the time differs
        self.assertEqual(shopping.home_dates(), set())

    def test_the_mark_goes_with_the_meals(self):
        settings.current["home_days"] = True
        plan.course_add(day(3), "dessert", B, text="1 Becher Pudding")
        shopping.home(day(3), True, B)
        plan.move(day(3), day(4), B)
        self.assertEqual((shopping.home_dates(), plan.day(day(4))["at_home"]), ({day(4)}, True))
        with mock.patch.object(plan, "is_admin", return_value=True):
            plan.day_empty(day(4), B)
        self.assertEqual((shopping.home_dates(), plan.courses(day(4))), (set(), []))

    def test_a_course_with_a_reused_id_is_another_meal(self):
        # CodeRabbit on #195: SQLite may give a new course the id of the removed one (since Codex 6 it is not given again)
        settings.current["home_days"] = True
        gid = plan.courses(day(1))[0]["id"]
        shopping.home(day(1), True, B)
        plan.course_remove(gid, B)
        # given again (older versions, or a database put back): another meal all the same – by its time
        db.run("INSERT INTO courses (id, date, kind, text, who, ts) VALUES (?,?,?,?,?,?)", gid, day(1), "dessert",
               "1 Becher Pudding", B, 4e9)
        self.assertFalse(plan.day(day(1))["at_home"])
        self.assertEqual(shopping.home_dates(), set())

    def test_a_day_whose_meals_change_while_preparing_is_shopped_for(self):
        # CodeRabbit on #195: the marks are looked at again after the (slow) preparation, its lines prepared too
        settings.current["home_days"] = True
        shopping.home(day(1), True, B)
        seen = []

        def prepare(lines):
            seen.append(sorted(x for v in lines.values() for x in v))
            if len(seen) == 1:
                plan.course_add(day(1), "starter", B, text="1 Baguette")
        with mock.patch.object(shopping.ingredients_ai, "prepare", side_effect=prepare):
            items = shopping.compute([], start=day(0), days=3)["items"]
        self.assertTrue([x for x in items if "hnchen" in x], items)
        self.assertTrue([x for x in items if "Baguette" in x], items)
        self.assertEqual(len(seen), 2)
        self.assertIn("1 Baguette", seen[1])
        self.assertNotIn("500 g Hähnchenbrust", seen[0])                       # the marked day was not prepared at first
        # a day not chosen is not prepared late either
        seen.clear()
        shopping.home(day(1), True, B)
        with mock.patch.object(shopping.ingredients_ai, "prepare", side_effect=prepare):
            shopping.compute([], start=day(0), days=3, days_choice=[day(2)], remember=False)
        self.assertEqual(len(seen), 1)

    def test_a_new_course_too(self):
        settings.current["home_days"] = True
        shopping.home(day(1), True, B)
        plan.course_add(day(1), "starter", B, text="1 Baguette")
        self.assertEqual(shopping.home_dates(), set())

    def test_an_activity_is_no_dish_to_list(self):
        settings.current["home_days"] = True
        out = db.save_recipe({"title": "Essen gehen", "ingredients": [], "steps": [], "status": "activity"})
        plan.suggest(day(4), out, B)
        shopping.home(day(4), True, B)
        self.assertEqual(shopping.compute([], start=day(4), days=1, only_days=True, remember=False)["at_home"], [])

    def test_the_voice_assistant_says_so(self):
        import assist
        settings.current["home_days"] = True
        shopping.home(day(1), True, B)
        fill = mock.Mock()
        self.assertIn("Curry", assist.shopping("morgen", "de", fill))
        fill.assert_not_called()


class Settings(unittest.TestCase):
    def test_off_by_default(self):
        self.assertIs({x[0]: x for x in settings.LIST}["home_days"][2], False)


if __name__ == "__main__":
    unittest.main()
