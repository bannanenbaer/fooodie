# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ticked off on the shopping list or “I still have it”: no reminder for it, not on the next list."""
import datetime as dt
import os
import time
import unittest
from unittest import mock

import ai
import api
import bought
import db as db
import ha
import pantry
import plan
import reminders
import settings
import shopping

B = "Alex Example"
CHECKED_IN = {"ingredient": "reis", "count": 1, "amount": 500, "unit": "g"}
THURSDAY = dt.date(2026, 12, 10)          # the week before: the curry was bought and ticked off
FRIDAY = dt.date(2026, 12, 18)            # the reminder for Saturday


def recipe(title, ingr):
    return db.save_recipe({"title": title, "ingredients": ingr, "steps": ["Kochen."]})


class Base(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.con().executescript("CREATE TABLE IF NOT EXISTS pantry (name TEXT PRIMARY KEY, staple INTEGER, used_up INTEGER DEFAULT 0);"
                               "CREATE TABLE IF NOT EXISTS stock (id INTEGER PRIMARY KEY, ingredient TEXT NOT NULL, ean TEXT, "
                               "name TEXT, amount REAL, unit TEXT, expiry TEXT, ts REAL, who TEXT);")
        settings.current.clear()

    def tearDown(self):
        settings.current.clear()

    def watch(self, at, open_now, ticked_now):
        bought.watch(at, lambda: ticked_now, lambda: open_now)


class Ticked(Base):
    def test_curry_ticked_off_seven_days_before_brings_no_reminder(self):
        rid = recipe("Curry", ["2 EL Currypaste", "1 TL Curry"])
        plan.suggest("2026-12-19", rid, B)
        # last week: on the list, then ticked off
        self.watch(dt.datetime(2026, 12, 11, 9, 0), ["1 Glas Currypaste", "Curry"], [])
        self.watch(dt.datetime(2026, 12, 11, 9, 5), [], ["1 Glas Currypaste", "Curry"])
        self.assertEqual(reminders.missing_shopping(FRIDAY, []), [])
        db.run("DELETE FROM bought")
        self.assertEqual(reminders.missing_shopping(FRIDAY, [])[0]["names"], ["curry", "currypaste"])

    def test_fresh_counts_until_sunday_and_is_used_up_by_the_first_meal(self):
        bought.note("Hähnchenbrust: 600 g", THURSDAY)
        self.assertTrue(bought.have("hähnchenbrust", dt.date(2026, 12, 13)))         # Sunday
        self.assertFalse(bought.have("hähnchenbrust", dt.date(2026, 12, 14)))        # the week after
        plan.suggest("2026-12-11", recipe("Curry", ["600 g Hähnchenbrust"]), B)
        self.assertTrue(bought.have("hähnchenbrust", dt.date(2026, 12, 11)))         # for the first meal
        self.assertFalse(bought.have("hähnchenbrust", dt.date(2026, 12, 12)))        # used up by it
        bought.note("Hähnchenbrust", THURSDAY, kept=True)                             # “I still have it”: no amount
        self.assertTrue(bought.have("hähnchenbrust", dt.date(2026, 12, 12)))
        self.assertFalse(bought.have("lachs", THURSDAY))

    def test_a_course_uses_it_up_too(self):
        bought.note("Hähnchenbrust: 600 g", THURSDAY)
        plan.course_add("2026-12-11", "side", B, text="600 g Hähnchenbrust")          # a course as text
        self.assertFalse(bought.have("hähnchenbrust", dt.date(2026, 12, 12)))
        db.run("DELETE FROM courses")
        side = recipe("Hähnchenspieße", ["600 g Hähnchenbrust"])
        plan.course_add("2026-12-11", "starter", B, recipe_id=side)                   # a course with a recipe
        self.assertFalse(bought.have("hähnchenbrust", dt.date(2026, 12, 12)))
        db.run("DELETE FROM courses")
        self.assertTrue(bought.have("hähnchenbrust", dt.date(2026, 12, 12)))

    def test_open_again_and_a_failed_look(self):
        self.watch(dt.datetime(2026, 12, 11, 9, 0), ["500 g Reis"], [])
        self.watch(dt.datetime(2026, 12, 11, 9, 5), ["500 g Reis"], ["500 g Reis"])  # an old ticked one, a new open one
        self.assertIsNone(db.one("SELECT * FROM bought"))

        def gone():
            raise RuntimeError("HA gone")
        with self.assertRaises(RuntimeError):
            bought.watch(dt.datetime(2026, 12, 11, 9, 10), lambda: ["500 g Reis"], gone)
        self.assertEqual([r["text"] for r in db.rows("SELECT text FROM list_open")], ["500 g Reis"])   # kept
        self.watch(dt.datetime(2026, 12, 11, 9, 15), [], ["500 g Reis"])
        self.assertEqual(db.one("SELECT name FROM bought")["name"], "reis")

    def test_a_scan_ticks_off_without_a_second_pantry_row(self):
        self.watch(dt.datetime(2026, 12, 11, 9, 0), ["500 g Reis"], [])
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}), \
                mock.patch("pantry.check_in", return_value=CHECKED_IN), \
                mock.patch.object(api, "shopping_tick_off", side_effect=["500 g Reis", None]):
            api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis"})
            api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis"})
        self.assertIsNone(db.one("SELECT * FROM list_open"))
        self.watch(dt.datetime(2026, 12, 11, 9, 5), [], ["500 g Reis"])
        self.assertIsNone(db.one("SELECT * FROM bought"))
        # ticked off first (the watch put it in the pantry), then scanned: one package, one row
        db.run("INSERT INTO stock (ingredient, name, amount, unit, ts, who) VALUES ('reis', 'Reis', 500, 'g', 1, 'shopping list')")
        db.run("INSERT INTO stock (ingredient, name, amount, unit, ts, who) VALUES ('reis', 'Reis', 500, 'g', ?, 'shopping list')",
               time.time())
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}), \
                mock.patch("pantry.check_in", return_value=CHECKED_IN), \
                mock.patch.object(api, "shopping_tick_off", return_value=None):
            api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis"})
        # the row of the tick shortly before goes; an older purchase of rice is another package and stays
        self.assertEqual([r["ts"] for r in db.rows("SELECT ts FROM stock WHERE who='shopping list'")], [1])

    def test_ticked_off_then_scanned_before_the_watch_looked(self):
        self.watch(dt.datetime(2026, 12, 11, 9, 0), ["400 ml Kokosmilch"], [])
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}):
            bought.scanned("kokosmilch", (400, "ml"))                      # the scan checked the package in
            self.watch(dt.datetime(2026, 12, 11, 9, 5), [], ["400 ml Kokosmilch"])
            self.assertIsNone(db.one("SELECT * FROM stock"))                # the watch adds no second row
            self.assertIsNone(db.one("SELECT * FROM scan_recent"))          # and the scan counted once
            self.assertEqual(db.one("SELECT name FROM bought")["name"], "kokosmilch")   # still bought for the reminder

    def scan(self, struck):
        with mock.patch("pantry.check_in", return_value=CHECKED_IN), \
                mock.patch.object(api, "shopping_tick_off", return_value=struck):
            api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis"})

    def test_two_lines_of_one_food_and_one_package_scanned(self):
        """“500 g” ticked by hand and its package scanned: the scan ticks off the other line, but it counts once."""
        pantry.setup()
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}):
            for seen in (True, False):
                for t in ("stock", "scan_recent", "list_open", "list_done", "list_skip"):
                    db.run("DELETE FROM " + t)
                self.watch(dt.datetime(2026, 12, 11, 9, 0), ["500 g Reis", "1 kg Reis"], [])
                if seen:
                    self.watch(dt.datetime(2026, 12, 11, 9, 5), ["1 kg Reis"], ["500 g Reis"])
                with mock.patch.object(api, "shopping_tick_off", return_value="1 kg Reis"):
                    api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis", "amount": 500,
                                                                               "unit": "g"})
                self.watch(dt.datetime(2026, 12, 11, 9, 10), [], ["500 g Reis", "1 kg Reis"])
                self.assertEqual([(r["amount"], r["who"]) for r in db.rows("SELECT * FROM stock")], [(500, B)], seen)

    def test_two_lines_of_the_same_amount_and_one_package_scanned(self):
        pantry.setup()
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}), \
                mock.patch.object(api, "shopping_tick_off", return_value="Reis: 500 g"):
            self.watch(dt.datetime(2026, 12, 11, 9, 0), ["500 g Reis", "Reis: 500 g"], [])
            self.watch(dt.datetime(2026, 12, 11, 9, 5), ["Reis: 500 g"], ["500 g Reis"])
            api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis", "amount": 500, "unit": "g"})
            self.watch(dt.datetime(2026, 12, 11, 9, 10), [], ["500 g Reis", "Reis: 500 g"])
        self.assertEqual([(r["amount"], r["who"]) for r in db.rows("SELECT * FROM stock")], [(500, B)])

    def test_a_purchase_of_the_day_before_stays_when_the_next_is_scanned(self):
        pantry.setup()
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}), \
                mock.patch.object(api, "shopping_tick_off", return_value="Reis: 500 g"):
            with mock.patch("time.time", return_value=time.time() - 24 * 3600):
                self.watch(dt.datetime(2026, 12, 10, 9, 0), ["500 g Reis"], [])
                self.watch(dt.datetime(2026, 12, 10, 9, 5), [], ["500 g Reis"])
            self.watch(dt.datetime(2026, 12, 11, 9, 0), ["Reis: 500 g"], ["500 g Reis"])
            api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis", "amount": 500, "unit": "g"})
            self.watch(dt.datetime(2026, 12, 11, 9, 5), [], ["500 g Reis", "Reis: 500 g"])
        self.assertEqual([(r["amount"], r["who"]) for r in db.rows("SELECT * FROM stock ORDER BY ts")],
                         [(500, "shopping list"), (500, B)])

    def test_a_scan_without_a_line_keeps_its_moment(self):
        """Scanned, looked at, then its line added and ticked off within the 15 minutes: one package."""
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}):
            for minutes, left in ((9, []), (20, [500])):
                for t in ("stock", "scan_recent", "list_open", "list_done", "list_skip"):
                    db.run("DELETE FROM " + t)
                start = time.time()
                self.watch(dt.datetime(2026, 12, 11, 9, 0), [], [])
                self.scan(None)
                with mock.patch("time.time", return_value=start + 4 * 60):
                    self.watch(dt.datetime(2026, 12, 11, 9, 5), [], [])
                with mock.patch("time.time", return_value=start + minutes * 60):
                    self.watch(dt.datetime(2026, 12, 11, 9, 10), [], ["500 g Reis"])
                self.assertEqual([r["amount"] for r in db.rows("SELECT amount FROM stock")], left, minutes)

    def test_another_line_ticked_right_after_the_scan(self):
        """The scan ticked off the line of its own package: the other one is a package of its own."""
        pantry.setup()
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}), \
                mock.patch.object(api, "shopping_tick_off", return_value="500 g Reis"):
            self.watch(dt.datetime(2026, 12, 11, 9, 0), ["500 g Reis", "1 kg Reis"], [])
            api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis", "amount": 500, "unit": "g"})
            self.watch(dt.datetime(2026, 12, 11, 9, 5), [], ["500 g Reis", "1 kg Reis"])
        self.assertEqual([r["amount"] for r in db.rows("SELECT amount FROM stock ORDER BY amount")], [500, 1000])

    def test_the_row_of_the_scanned_amount_goes(self):
        pantry.setup()
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}), \
                mock.patch.object(api, "shopping_tick_off", return_value=None):
            self.watch(dt.datetime(2026, 12, 11, 9, 0), ["500 g Reis", "1 kg Reis"], [])
            self.watch(dt.datetime(2026, 12, 11, 9, 5), [], ["500 g Reis", "1 kg Reis"])
            for amount, left in ((500, [500, 1000]), (750, [500, 750])):       # (750 g: the newest one, as ever)
                api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis", "amount": amount,
                                                                           "unit": "g"})
                self.assertEqual(sorted(r["amount"] for r in db.rows("SELECT amount FROM stock")), left)

    def test_another_scan_in_between_does_not_change_whose_row_goes(self):
        """While a scan ticks its line off, another package of the food is checked in: the first is still 500 g."""
        pantry.setup()

        def scan(amount):
            api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis", "amount": amount, "unit": "g"})

        def tick_off(*_args):
            with mock.patch.object(api, "shopping_tick_off", return_value="1 kg Reis"):
                scan(1000)

        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}):
            self.watch(dt.datetime(2026, 12, 11, 9, 0), ["1 kg Reis", "500 g Reis", "750 g Reis"], [])
            self.watch(dt.datetime(2026, 12, 11, 9, 5), ["1 kg Reis"], ["500 g Reis", "750 g Reis"])
            with mock.patch.object(api, "shopping_tick_off", side_effect=tick_off):
                scan(500)
        self.assertEqual([(r["amount"], r["who"]) for r in db.rows("SELECT * FROM stock ORDER BY amount")],
                         [(500, B), (750, "shopping list"), (1000, B)])

    def test_the_watch_looks_while_the_scan_ticks_its_line_off(self):
        """The look sees the tick before the scan says it was its own: the line adds no second package."""
        pantry.setup()
        for line, amount in (("1 kg Reis", 500), ("500 g Reis", 500), ("Reis", 500)):
            def tick_off(*_args, struck=line):
                self.watch(dt.datetime(2026, 12, 11, 9, 5), [], [struck])
                return struck

            for t in ("stock", "scan_recent", "list_open", "list_done", "list_skip"):
                db.run("DELETE FROM " + t)
            with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}), \
                    mock.patch.object(api, "shopping_tick_off", side_effect=tick_off):
                self.watch(dt.datetime(2026, 12, 11, 9, 0), [line], [])
                api.route(api.Caller(None, None, B), "POST", "/stock", {}, {"name": "Reis", "amount": amount,
                                                                           "unit": "g"})
            self.assertEqual([(r["amount"], r["who"]) for r in db.rows("SELECT * FROM stock")], [(500, B)], line)

    def test_a_scan_is_forgotten_with_its_line(self):
        """Ticked off without an amount, deleted, or still open: only then does the scan still stand for it."""
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}):
            for still, ticked, left in (([], ["Reis"], [1000]), ([], [], [1000]), (["Reis"], [], [])):
                for t in ("stock", "scan_recent", "list_open", "list_done", "list_skip"):
                    db.run("DELETE FROM " + t)
                self.watch(dt.datetime(2026, 12, 11, 9, 0), ["Reis"], [])
                self.scan(None)
                with mock.patch("time.time", return_value=time.time() + 3600):
                    self.watch(dt.datetime(2026, 12, 11, 10, 0), still, ticked)
                    self.watch(dt.datetime(2026, 12, 11, 10, 5), [], [*ticked, "1 kg Reis"])
                self.assertEqual([r["amount"] for r in db.rows("SELECT amount FROM stock")], left, (still, ticked))

    def test_a_second_purchase_after_a_scan_goes_to_the_pantry(self):
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}):
            for first in (["500 g Reis"], []):          # the scan ticked its line off, or there was none
                db.run("DELETE FROM stock")
                self.watch(dt.datetime(2026, 12, 11, 9, 0), first, [])
                self.scan(first[0] if first else None)
                later = time.time() + 3600
                with mock.patch("time.time", return_value=later):
                    self.watch(dt.datetime(2026, 12, 11, 10, 0), ["1 kg Reis"], [])
                    self.watch(dt.datetime(2026, 12, 11, 10, 5), [], ["1 kg Reis"])
                self.assertEqual([r["amount"] for r in db.rows("SELECT amount FROM stock")], [1000], first)

    def test_no_list_in_the_answer_keeps_what_was_known(self):
        entity = {"FOOODIE_LIST": "todo.einkaufsliste"}
        with mock.patch.dict(os.environ, entity), mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(ha, "call_service", return_value={"service_response": {}}):
            self.assertRaises(plan.Unavailable, api.ticked_shopping_list)

    def test_added_and_ticked_off_between_two_looks(self):
        self.watch(dt.datetime(2026, 12, 11, 9, 0), [], ["Altes"])                    # first look: from before
        self.watch(dt.datetime(2026, 12, 11, 9, 5), [], ["Altes", "500 g Reis"])      # new and ticked off in between
        self.assertEqual([r["name"] for r in db.rows("SELECT name FROM bought")], ["reis"])

    def test_a_scan_while_the_list_is_read(self):
        # the open list is read, then a scan ticks the line off and forgets it, then the ticked list is read
        self.watch(dt.datetime(2026, 12, 11, 9, 0), ["1 l Milch"], [])

        def open_then_scan():
            bought.forget("1 l Milch")
            return ["1 l Milch"]
        bought.watch(dt.datetime(2026, 12, 11, 9, 5), lambda: ["1 l Milch"], open_then_scan)
        self.assertIsNone(db.one("SELECT * FROM list_open"))                         # not brought back
        self.watch(dt.datetime(2026, 12, 11, 9, 10), [], ["1 l Milch"])
        self.assertIsNone(db.one("SELECT * FROM bought"))                            # never noted
        self.assertIsNone(db.one("SELECT * FROM list_skip"))                         # and no more care needed

    def test_used_up_after_it_was_left_off_the_list(self):
        # the list for Saturday left the chicken out (bought Thursday); then a Friday meal using it was planned
        bought.note("Hähnchenbrust: 600 g", THURSDAY)
        saturday = recipe("Curry", ["600 g Hähnchenbrust", "1 Dose Kokosmilch"])
        with mock.patch.object(plan, "today", return_value=dt.date(2026, 12, 11)), \
                mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI")):
            plan.suggest("2026-12-12", saturday, B)
            items = shopping.compute([], start="2026-12-12", days=1)["items"]
        self.assertFalse([x for x in items if "hnchen" in x])
        plan.suggest("2026-12-11", recipe("Spieße", ["600 g Hähnchenbrust"]), B)
        f = reminders.missing_shopping(dt.date(2026, 12, 11), ["1 Dose Kokosmilch"])
        self.assertEqual((f[0]["kind"], f[0]["ingredients"]), ("pending", ["1 Dose Kokosmilch", "Hähnchenbrust"]))
        with mock.patch.object(plan, "today", return_value=dt.date(2026, 12, 11)), \
                mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI")):
            items = shopping.new_compute([], start="2026-12-12", days=1)["items"]     # computed anew: on the list now
        self.assertTrue([x for x in items if "hnchen" in x])
        self.assertIsNone(db.one("SELECT * FROM left_out WHERE date='2026-12-12'"))
        course = plan.course_add("2026-12-13", "dessert", B, text="1 TL Zimt")         # a course: its own key
        bought.note("Zimt", THURSDAY)
        with mock.patch.object(plan, "today", return_value=dt.date(2026, 12, 11)), \
                mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI")):
            shopping.compute([], start="2026-12-13", days=1, remember=False)          # a preview: nothing remembered
            self.assertIsNone(db.one("SELECT * FROM left_out WHERE date='2026-12-13'"))
            shopping.compute([], start="2026-12-13", days=1)
        cid = course["id"] if isinstance(course, dict) else db.one("SELECT id FROM courses")["id"]
        self.assertEqual(db.one("SELECT recipe_id FROM left_out WHERE date='2026-12-13'")["recipe_id"], -cid)

    def test_lasting_things(self):
        for line in ("1 Dose Kokosmilch (je 400 ml)", "Currypulver", "1 Glas Currypaste", "TK-Himbeeren: 300 g",
                     "TK-Spinat: 300 g", "1 Dose Tomate", "1 Glas Himbeeren"):
            name = bought.note(line, THURSDAY)[0]
            self.assertEqual(db.one("SELECT until FROM bought WHERE name=?", name)["until"], "2027-02-08", line)

    def test_the_first_look_learns_only_and_a_line_counts_once(self):
        self.watch(dt.datetime(2026, 12, 11, 9, 0), [], ["Mais"])                    # ticked before Fooodie looked
        self.assertIsNone(db.one("SELECT * FROM bought"))
        self.watch(dt.datetime(2026, 12, 11, 9, 3), ["Mais"], [])                    # not a look: every 5 minutes
        self.watch(dt.datetime(2026, 12, 11, 9, 5), ["Mais", "Salz"], [])
        self.watch(dt.datetime(2026, 12, 11, 9, 10), ["Salz"], ["Mais"])          # Salz still open: not bought
        self.assertEqual(db.one("SELECT day FROM bought WHERE name='mais'")["day"], "2026-12-11")
        self.assertIsNone(db.one("SELECT * FROM bought WHERE name='salz'"))
        db.run("DELETE FROM bought")
        self.watch(dt.datetime(2026, 12, 11, 9, 15), [], ["Mais"])                   # still ticked: not again
        self.assertIsNone(db.one("SELECT * FROM bought"))

    def test_into_the_pantry_when_it_is_on(self):
        bought.note("400 ml Kokosmilch", THURSDAY)
        self.assertIsNone(db.one("SELECT * FROM stock"))
        with mock.patch.dict(os.environ, {"FOOODIE_PANTRY": "true"}):
            bought.note("400 ml Kokosmilch", THURSDAY)
            bought.note("Salz", THURSDAY)                                            # no amount to count
        rows = db.rows("SELECT ingredient, amount, unit, expiry, who FROM stock")
        self.assertEqual([(r["ingredient"], r["amount"], r["unit"], r["expiry"], r["who"]) for r in rows],
                         [("kokosmilch", 400.0, "ml", "2027-02-08", "shopping list")])

    def test_shopping_list_leaves_it_out(self):
        rid = recipe("Curry", ["2 EL Currypaste", "400 ml Kokosmilch"])
        bought.note("1 Glas Currypaste", THURSDAY)
        with mock.patch.object(plan, "today", return_value=FRIDAY), \
                mock.patch.object(ai, "question_json", side_effect=RuntimeError("no AI")):
            plan.suggest("2026-12-19", rid, B)
            r = shopping.compute([], start="2026-12-19", days=2, remember=False)
        self.assertEqual(len(r["items"]), 1, r["items"])
        self.assertTrue(r["left_out"])


class Api(Base):
    def test_routes(self):
        rid = recipe("Curry", ["2 EL Currypaste"])
        plan.suggest((plan.today() + dt.timedelta(days=1)).isoformat(), rid, B)
        with mock.patch.object(ha, "available", return_value=False):
            self.assertEqual(api.route(api.Caller(None, None, B), "GET", "/shopping/missing", {}, {})["missing"][0]["names"], ["currypaste"])
            self.assertEqual(api.route(api.Caller(None, None, B), "POST", "/bought", {}, {"names": ["Currypaste"]}), {"names": ["currypaste"]})
            self.assertEqual(api.route(api.Caller(None, None, B), "GET", "/shopping/missing", {}, {}), {"missing": []})
            for wrong in ({}, {"names": "Curry"}, {"names": []}, {"names": ["x"] * 51}):
                with self.assertRaises(plan.Error):
                    api.route(api.Caller(None, None, B), "POST", "/bought", {}, wrong)
        with mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(api, "open_shopping_list", side_effect=RuntimeError("HA busy")):
            self.assertEqual(api.route(api.Caller(None, None, B), "GET", "/shopping/missing", {}, {}), {"missing": []})     # without the list

    def test_ticked_list_from_home_assistant(self):
        answer = {"service_response": {"todo.einkaufsliste": {"items": [{"summary": "Mais"}]}}}
        with mock.patch.dict(os.environ, {"FOOODIE_LIST": "todo.einkaufsliste"}), \
                mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(ha, "call_service", return_value=answer) as call:
            self.assertEqual(api.ticked_shopping_list(), ["Mais"])
        self.assertEqual(call.call_args[0][2]["status"], "completed")
        for env, up in (({"FOOODIE_LIST": ""}, True), ({"FOOODIE_LIST": ha.EINKAUFSLISTE}, True),
                        ({"FOOODIE_LIST": "todo.einkaufsliste"}, False)):
            with mock.patch.dict(os.environ, env), mock.patch.object(ha, "available", return_value=up):
                self.assertEqual(api.ticked_shopping_list(), [])

    def test_shopping_reminder_opens_what_is_missing(self):
        sent = []
        with mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(api, "_phones", return_value={B: ["mobile_app_x"]}), \
                mock.patch.object(ha, "call_service", side_effect=lambda *a, **k: sent.append(a[2]["data"]["url"])):
            api.message([B], "t", "x", "shopping")
            api.message([B], "t", "x", "vote")
            with mock.patch.dict(os.environ, {"FOOODIE_VARIANT": "integration"}):   # has no voting dashboard
                api.message([B], "t", "x", "shopping")
                api.message([B], "t", "x", "vote")
                api.message([B], "t", "x", "plan")
        self.assertEqual(sent, [api.POLL_PATH + "?fooodie=missing", api.POLL_PATH + "?fooodie=vote",
                                "/fooodie?fooodie=missing", "/fooodie?fooodie=vote", "/fooodie"])

    def test_reminder_round_looks_at_the_list(self):
        seen = []
        reminders.check(dt.datetime(2026, 12, 11, 9, 5), lambda *a: None, lambda: seen.append("open") or [],
                        lambda: seen.append("ticked") or [])
        reminders.check(dt.datetime(2026, 12, 11, 9, 5), lambda *a: None, list)      # without: as before
        with mock.patch.object(bought, "watch", side_effect=RuntimeError("HA gone")):
            reminders.check(dt.datetime(2026, 12, 11, 9, 5), lambda *a: None, list, list)   # a failure stops nothing
        self.assertEqual(seen, ["open", "ticked"])


if __name__ == "__main__":
    unittest.main()
