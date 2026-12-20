# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fresh things shortly before (off by default): meat, fish, bread, salad, fresh herbs and short-lived dairy are held back
for days further away and come onto the list by themselves a few days before the meal (Benno, 20.12.2026)."""
import datetime as dt
import unittest
from unittest import mock

import ai
import db
import ha
import ingredients
import plan
import reminders
import settings
import shopping
from tests.test_bought import B, Base, recipe

TODAY = dt.date(2026, 12, 21)


def day(n):
    return (TODAY + dt.timedelta(days=n)).isoformat()


class Fresh(unittest.TestCase):
    def test_what_keeps_only_a_few_days(self):
        for line, fresh in (("500 g Rinderhack", True), ("200 g Lachs", True), ("2 Brötchen", True), ("1 Kopfsalat", True),
                            ("1 Bund Petersilie", True), ("1 Bund Schnittlauch", True), ("200 ml Sahne", True),
                            ("1 l Milch", True), ("1 Kugel Mozzarella", True), ("250 g Butter", False), ("2 Eier", False),
                            ("100 g Parmesan", False), ("1 Zwiebel", False), ("1 Dose Tomaten", False), ("Gibtsnicht", False)):
            with self.subTest(line):
                self.assertEqual(ingredients.fresh(ingredients.split(line)[0]["name"]), fresh)


class Later(Base):
    def setUp(self):
        super().setUp()
        for p in (mock.patch.object(plan, "today", return_value=TODAY),
                  mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI"))):
            p.start()
            self.addCleanup(p.stop)
        self.curry = recipe("Curry", ["500 g Hähnchenbrust", "1 Dose Kokosmilch", "1 Bund Koriander"])
        self.soup = recipe("Suppe", ["1 kg Kartoffeln", "200 ml Sahne"])

    def on(self, days=2):
        settings.current.update(fresh_later=True, fresh_days=days)

    def held(self):
        return [(r["date"], r["recipe_id"], r["line"]) for r in db.rows("SELECT * FROM fresh_later ORDER BY date, line")]

    def test_off_by_default_nothing_is_held_back(self):
        self.assertIsNone(shopping.fresh_days())
        plan.suggest(day(5), self.curry, B)
        r = shopping.compute([], start=day(0), days=7)
        self.assertTrue([x for x in r["items"] if "hnchen" in x])
        self.assertEqual((r["held"], r["fresh_days"], self.held()), ([], None, []))
        self.assertEqual(shopping.fresh_send(), 0)                             # the job does nothing either

    def test_held_back_for_far_days_and_near_ones_come_now(self):
        self.on(2)
        plan.suggest(day(2), self.soup, B)                                     # near: all of it now
        plan.suggest(day(5), self.curry, B)                                    # far: the fresh things later
        r = shopping.compute([], start=day(0), days=7)
        self.assertTrue([x for x in r["items"] if "Sahne" in x])
        self.assertTrue([x for x in r["items"] if "Kokosmilch" in x])
        self.assertFalse([x for x in r["items"] if "hnchen" in x or "Koriander" in x])
        self.assertEqual(r["held"], ["Hähnchenbrust", "Koriander"])
        self.assertEqual(r["fresh_days"], 2)
        self.assertEqual(self.held(), [(day(5), self.curry, "1 Bund Koriander"), (day(5), self.curry, "500 g Hähnchenbrust")])

    def test_a_preview_remembers_nothing(self):
        self.on(1)
        plan.suggest(day(3), self.curry, B)
        self.assertEqual(shopping.compute([], start=day(0), days=7, remember=False)["held"], ["Hähnchenbrust", "Koriander"])
        self.assertEqual(self.held(), [])

    def test_courses_too_and_a_new_list_starts_again(self):
        self.on(2)
        course = plan.course_add(day(6), "dessert", B, recipe_id=self.soup)["id"]
        shopping.compute([], start=day(0), days=7)
        self.assertEqual(self.held(), [(day(6), -course, "200 ml Sahne")])
        shopping.new_compute([], start=day(0), days=7)                         # rebuilt: held back again, once
        self.assertEqual(self.held(), [(day(6), -course, "200 ml Sahne")])

    def test_chosen_again_when_near_takes_the_held_back_along(self):
        self.on(2)
        plan.suggest(day(5), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        with mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=4)):
            r = shopping.compute([], start=day(5), days=1, days_choice=[day(5)])
        self.assertTrue([x for x in r["items"] if "hnchen" in x])
        self.assertEqual(self.held(), [])                                      # the job does not add them a second time

    def test_due_ones_onto_the_list(self):
        self.on(2)
        plan.suggest(day(4), self.curry, B)
        course = plan.course_add(day(4), "side", B, recipe_id=self.soup)["id"]
        gone = recipe("Weg", ["300 g Lachs"])
        plan.suggest(day(9), gone, B)
        shopping.compute([], start=day(0), days=10)
        db.run("INSERT INTO fresh_later VALUES (?,?,?,?,?,?)", day(-1), self.curry, "2 Brötchen", "", "Alt", 1.0)   # past
        db.run("INSERT INTO fresh_later VALUES (?,?,?,?,?,?)", day(3), self.soup, "1 Kopfsalat", "", "Ersetzt", 1.0)  # not planned
        db.run("INSERT INTO fresh_later VALUES (?,?,?,?,?,?)", day(3), -999, "1 Kopfsalat", "", "Gang", 1.0)          # no course
        db.run("INSERT INTO fresh_later VALUES (?,?,?,?,?,?)", day(4), self.curry, "1 Zwiebel", "", "Curry", 1.0)    # not fresh
        with mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=2)):
            r = shopping.fresh_due(["1 l Milch"])
        self.assertIn("Milch: 1 l", r["items"])                               # what is on the list stays
        self.assertTrue([x for x in r["items"] if "hnchen" in x])
        self.assertTrue([x for x in r["items"] if "Sahne" in x])
        self.assertFalse([x for x in r["items"] if "Kokosmilch" in x or "Salat" in x or "Brötchen" in x or "Lachs" in x
                          or "Zwiebel" in x])
        self.assertEqual(len(r["due"]), 7)                                     # all but the far one
        self.assertIn(-course, [d["recipe_id"] for d in r["due"]])

    def test_the_job(self):
        self.on(2)
        plan.suggest(day(4), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        self.assertEqual(shopping.fresh_send(), 0)                             # nothing due yet
        later = mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=2))
        later.start()
        self.addCleanup(later.stop)
        with mock.patch.dict("os.environ", {"FOOODIE_LIST": ""}):
            self.assertEqual(shopping.fresh_send(), 0)                         # no shopping list set
        with mock.patch.dict("os.environ", {"FOOODIE_LIST": "todo.list"}), mock.patch.object(ha, "available", return_value=False):
            self.assertEqual(shopping.fresh_send(), 0)                         # Home Assistant not reachable
        self.assertEqual(len(self.held()), 2)                                  # kept for the next round

        def rewrite(entity, items):
            self.assertEqual(entity, "todo.list")
            return items(["Brot"])
        with mock.patch.dict("os.environ", {"FOOODIE_LIST": "todo.list"}), mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(ha, "shopping_list_new", side_effect=rewrite) as new:
            self.assertEqual(shopping.fresh_send(), 2)
        new.assert_called_once()
        self.assertEqual(self.held(), [])

    def test_the_reminder_round_runs_the_job(self):
        with mock.patch.object(shopping, "fresh_send") as job, mock.patch.object(reminders, "_due", return_value=False):
            reminders._quarter = None
            reminders.check(dt.datetime(2026, 12, 21, 9, 0), lambda *a: None, list)
            reminders.check(dt.datetime(2026, 12, 21, 9, 5), lambda *a: None, list)   # the same quarter: not again
        job.assert_called_once_with()


class Settings(unittest.TestCase):
    def test_off_and_the_days_only_with_it(self):
        entry = {x[0]: x for x in settings.LIST}
        self.assertIs(entry["fresh_later"][2], False)
        self.assertEqual((entry["fresh_days"][2], entry["fresh_days"][5]), (2, (1, 4)))
        self.assertEqual(settings.REQUIRES["fresh_days"], "fresh_later")


if __name__ == "__main__":
    unittest.main()
