# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, findings 6, 8, 9): a course's shopping marks belong to it – a replaced or
removed course takes them along and its id is never given again; a rebuild of the list counts a course once. Courses
belong to the dish: they move with it and go when the day is emptied, with their marks."""
import datetime as dt
from unittest import mock

import db
import plan
import shopping
from tests.test_bought import B, Base, recipe

TODAY = dt.date(2026, 12, 21)


def day(n):
    return (TODAY + dt.timedelta(days=n)).isoformat()


class CourseKeys(Base):
    def setUp(self):
        super().setUp()
        p = mock.patch.object(plan, "today", return_value=TODAY)
        p.start()
        self.addCleanup(p.stop)
        self.curry = recipe("Curry", ["1 Zucchini"])
        plan.suggest(day(1), self.curry, B)

    def shopped(self, d):
        return sorted(r["recipe_id"] for r in db.rows("SELECT recipe_id FROM shopped WHERE date=?", d))

    def test_a_replaced_starter_inherits_nothing(self):
        first = plan.course_add(day(1), "starter", B, text="2 Eier")["id"]
        shopping.compute([], start=day(1), days=1)                         # taken over
        self.assertIn(-first, self.shopped(day(1)))
        second = plan.course_add(day(1), "starter", B, text="100 g Reis")["id"]
        self.assertNotEqual(second, first)
        self.assertNotIn(-first, self.shopped(day(1)))                     # its mark went with it
        res = shopping.compute([], start=day(1), days=1, only_days=True)
        self.assertIn("+ 100 g Reis", [x["title"] for x in res["days"]])  # the new one is new
        third = plan.course_add(day(2), "dessert", B, text="Pudding")["id"]
        plan.course_remove(third, B)
        self.assertGreater(plan.course_add(day(2), "dessert", B, text="Eis")["id"], third)   # not given again

    def test_an_older_databases_last_course_id_is_not_given_again(self):
        # independent review: the course went before the first new one was numbered, and with it the only trace of its id
        db.run("DELETE FROM remembered WHERE name='course_last_id'")
        db.run("INSERT INTO courses (id, date, kind, text, who, ts) VALUES (5, ?, 'starter', 'Suppe', ?, 1.0)", day(1), B)
        db._upgrade(db.con())                                               # what every start does
        self.assertEqual(plan.course_add(day(1), "starter", B, text="Salat")["id"], 6)

    def test_a_rebuild_counts_a_course_once(self):
        plan.course_add(day(1), "side", B, text="100 g Reis")
        recipe_side = recipe("Salat", ["1 Gurke"])
        plan.course_add(day(1), "side", B, recipe_id=recipe_side)
        first = shopping.compute([], start=day(1), days=1)
        for _ in range(2):
            again = shopping.new_compute(first["items"] + ["Kaffee"], start=day(1), days=1)
            self.assertEqual(sorted(again["items"]), sorted(first["items"] + ["Kaffee"]))

    def test_courses_and_their_marks_go_with_the_day(self):
        gid = plan.course_add(day(1), "side", B, text="100 g Reis")["id"]
        shopping.compute([], start=day(1), days=1)
        db.run("DELETE FROM shopped")
        self.mark(day(1), -gid)
        self.mark(day(1), self.curry)
        soup = recipe("Suppe", ["1 Lauch"])
        plan.suggest(day(3), soup, B)
        self.mark(day(3), soup)
        plan.move(day(1), day(3), B)
        self.assertEqual(([g["id"] for g in plan.courses(day(3))], plan.courses(day(1))), ([gid], []))
        for table in ("shopped", "fresh_later", "left_out"):
            self.assertEqual({(r["date"], r["recipe_id"]) for r in db.rows("SELECT date, recipe_id FROM %s" % table)},
                             {(day(3), -gid), (day(1), soup), (day(3), self.curry)})
        with mock.patch.object(plan, "check_admin"):
            t = plan.day_empty(day(3), B)
        self.assertEqual((t["suggestions"], t["courses"]), ([], []))
        self.assertEqual((self.marks(-gid), self.marks(self.curry), self.marks(soup)), ([0] * 3, [0] * 3, [1] * 3))

    def test_a_day_of_courses_only_moves_and_swaps(self):
        gid = plan.course_add(day(2), "dessert", B, text="Eis")["id"]
        plan.move(day(2), day(5), B)
        self.assertEqual([g["id"] for g in plan.courses(day(5))], [gid])
        plan.move(day(5), day(1), B)
        self.assertEqual((plan.winner_recipe(day(5)), [g["id"] for g in plan.courses(day(1))]), (self.curry, [gid]))

    def marks(self, key):
        return [db.one("SELECT COUNT(*) n FROM %s WHERE recipe_id=?" % t, key)["n"] for t in ("shopped", "fresh_later", "left_out")]

    def mark(self, d, key):
        db.run("INSERT INTO shopped VALUES (?,?,?)", d, key, 1.0)
        db.run("INSERT INTO fresh_later (date, recipe_id, name, title, ts, lang) VALUES (?,?,?,?,?,?)", d, key, "x", "t", 1.0, "de")
        db.run("INSERT INTO left_out VALUES (?,?,?)", d, key, "y")

    def test_removing_a_course_takes_only_its_marks(self):
        gid = plan.course_add(day(1), "side", B, text="Brot")["id"]
        self.mark(day(1), -gid)
        self.mark(day(1), self.curry)
        plan.course_remove(gid, B)
        self.assertEqual((self.marks(-gid), self.marks(self.curry)), ([0, 0, 0], [1, 1, 1]))

    def test_marks_left_under_the_next_id_are_cleared(self):
        top = (db.one("SELECT MAX(id) m FROM courses")["m"] or 0) + 1
        self.mark(day(1), -top)                                   # left by an older version under the next id
        gid = plan.course_add(day(1), "dessert", B, text="Eis")["id"]
        self.assertEqual((gid, self.marks(-gid)), (top, [0, 0, 0]))
        self.assertIn("+ Eis", [t["title"] for t in shopping.compute([], start=day(1), days=1, only_days=True)["days"]])

    def test_emptying_a_day_takes_the_dishs_marks(self):
        self.mark(day(1), self.curry)
        with mock.patch.object(plan, "check_admin"):
            plan.day_empty(day(1), B)
        self.assertEqual(self.marks(self.curry), [0, 0, 0])

    def test_a_deleted_suggestion_takes_the_dishs_marks(self):
        # independent review: held-back things of a dish deleted and suggested again were bought twice
        v = db.one("SELECT id FROM suggestions WHERE recipe_id=?", self.curry)["id"]
        gid = plan.course_add(day(1), "side", B, text="Brot")["id"]
        self.mark(day(1), self.curry)
        self.mark(day(1), -gid)
        with mock.patch.object(plan, "is_admin", return_value=True):
            plan.suggestion_delete(v, B)
        self.assertEqual((self.marks(self.curry), self.marks(-gid)), ([0, 0, 0], [1, 1, 1]))

    def test_withdrawn_and_suggested_again_is_not_bought_twice(self):
        first = shopping.compute([], start=day(1), days=1)["items"]
        v = db.one("SELECT id FROM suggestions WHERE recipe_id=?", self.curry)["id"]
        plan.withdraw(v, B)
        plan.suggest(day(1), self.curry, B)
        self.assertTrue(first)
        self.assertEqual(shopping.compute(first, start=day(1), days=1)["items"], first)

    def test_the_same_dish_twice_keeps_its_marks(self):
        v = db.run("INSERT INTO suggestions (date, recipe_id, author, ts) VALUES (?,?,?,?)", day(1), self.curry, "x", 1.0)
        self.mark(day(1), self.curry)
        with mock.patch.object(plan, "is_admin", return_value=True):
            plan.suggestion_delete(v, B)
        self.assertEqual(self.marks(self.curry), [1, 1, 1])

    def test_a_start_clears_marks_of_courses_that_are_gone(self):
        gid = plan.course_add(day(1), "side", B, text="Brot")["id"]
        self.mark(day(1), -gid)
        self.mark(day(1), -999)                                  # a course removed with its recipe
        db._upgrade(db.con())                                    # what every start does
        self.assertEqual((self.marks(-999), self.marks(-gid)), ([0, 0, 0], [1, 1, 1]))
