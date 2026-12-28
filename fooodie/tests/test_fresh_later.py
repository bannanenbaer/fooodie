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
import i18n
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

    def test_other_list_languages(self):
        for language, lines in (("en", ("1 l milk", "200 ml cream", "1 lettuce", "1 bunch parsley")),
                                ("es", ("1 l de leche", "1 lechuga")), ("fr", ("1 l de lait", "1 bouquet de persil")),
                                ("nl", ("1 l melk", "1 krop sla")), ("it", ("1 l di latte", "prezzemolo"))):
            i18n.apply(language)
            self.addCleanup(i18n.apply, None)
            for line in lines:
                with self.subTest(line):
                    self.assertTrue(ingredients.fresh(ingredients.split(line)[0]["name"]))
        self.assertFalse(ingredients.fresh(ingredients.split("2 eggs")[0]["name"]))

    def test_a_fresh_herb_and_a_variety(self):
        # CodeRabbit on #194: “frisch” is split off, the line still says so; a variety counts like its base
        for line, fresh in (("1 Bund frischer Thymian", True), ("2 Zweige Rosmarin", True), ("1 TL getrockneter Thymian", False),
                            ("1 TL Thymian", False), ("125 g Büffel-Mozzarella", True)):
            with self.subTest(line):
                x = ingredients.split(line)[0]
                self.assertEqual(ingredients.fresh(x["name"], x["original"]), fresh)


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
        return [(r["date"], r["recipe_id"], r["name"]) for r in db.rows("SELECT * FROM fresh_later ORDER BY date, name")]

    def names(self, r):
        return [h["text"] for h in r["held"]]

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
        self.assertEqual(self.names(r), ["Hähnchenbrust", "Koriander"])
        self.assertEqual((r["held"][0]["recipe"], r["fresh_days"]), ("Curry", 2))
        self.assertEqual(self.held(), [(day(5), self.curry, "hähnchenbrust"), (day(5), self.curry, "koriander")])

    def test_unticked_in_the_preview_is_not_held_back(self):
        self.on(2)
        plan.suggest(day(5), self.curry, B)
        shopping.compute([], start=day(0), days=7, classify=["kokosmilch", "fresh:koriander", "hähnchenbrust",
                                                                     "shown:fresh:koriander", "shown:fresh:hähnchenbrust"])
        self.assertEqual(self.held(), [(day(5), self.curry, "koriander")])

    def test_a_ticked_held_box_counts_for_its_meals_only(self):
        # CodeRabbit on #194: a box ticked as held back reaches the list when its meal is near by the time the list is
        # made (or the setting is off); an unticked box of the same name for a nearer meal stays off
        self.on(2)
        plan.suggest(day(5), self.curry, B)
        plan.suggest(day(6), self.curry, B)
        near = recipe("Pfanne", ["300 g Hähnchenbrust"])
        plan.suggest(day(1), near, B)
        preview = shopping.compute([], start=day(0), days=7, remember=False)
        h = next(x for x in preview["held"] if x["name"] == "hähnchenbrust")
        self.assertEqual((h["recipe"], h["token"]), ("Curry", "fresh:hähnchenbrust@%s|%d,%s|%d" % (day(5), self.curry, day(6), self.curry)))
        ticks = ["kokosmilch", h["token"]]                                     # the near chicken unticked
        r = shopping.compute([], start=day(0), days=7, classify=ticks, remember=False)
        self.assertFalse([x for x in r["items"] if "hnchen" in x])
        with mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=3)):   # day 5 near meanwhile
            r = shopping.compute([], start=day(3), days=4, classify=ticks, remember=False)
        self.assertTrue([x for x in r["items"] if "hnchen" in x], r["items"])
        settings.current["fresh_later"] = False                                # switched off while the preview was open
        r = shopping.compute([], start=day(0), days=7, classify=ticks, remember=False)
        self.assertIn("Hähnchenbrust: 1 kg", r["items"])                       # both curries – not the near pan's 300 g
        self.assertFalse(shopping._ticked(["fresh:hähnchenbrust@%s|%d" % (day(5), self.curry), "milch"], "hähnchenbrust",
                                          day(1), near))
        self.assertTrue(shopping._ticked(["fresh:a@b@%s|%d" % (day(1), near)], "a@b", day(1), near))     # “@” in a name
        self.assertTrue(shopping._ticked(["fresh:hähnchenbrust"], "hähnchenbrust", day(1), near))      # an older card

    def test_ticked_for_the_list_and_held_back_meanwhile_is_held(self):
        # CodeRabbit on #194: the window shrank before confirming – a plain ticked name is held for the meal the preview
        # showed for the list, not for a meal whose held box the preview showed unticked
        self.on(2)
        plan.suggest(day(2), self.curry, B)
        plan.suggest(day(5), self.soup, B)
        far = "shown:fresh:sahne@%s|%d" % (day(5), self.soup)                  # shown held, unticked
        self.on(1)
        shopping.compute([], start=day(0), days=7, classify=["hähnchenbrust", "sahne", far])
        self.assertEqual(self.held(), [(day(2), self.curry, "hähnchenbrust")])
        # an older card (no “shown:”): a plain name is not taken as a held one
        db.run("DELETE FROM fresh_later")
        shopping.compute([], start=day(0), days=7, classify=["hähnchenbrust", "sahne"])
        self.assertEqual(self.held(), [])

    def test_a_day_marked_at_home_gets_nothing_later(self):
        # with “whole day at home” (#195): what was held back for a day marked at home since does not come – and comes
        # when the mark is taken back (independent review: the rows must not be forgotten meanwhile)
        self.on(2)
        settings.current["home_days"] = True
        plan.suggest(day(4), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        with mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=2)), \
                mock.patch.dict("os.environ", {"FOOODIE_LIST": "todo.list"}), mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(ha, "shopping_list_new", side_effect=lambda e, items, written, **_fill: [
                    written(t) for t in items([])["items"]]) as new:
            shopping.home(day(4), True, B)
            self.assertEqual(shopping.fresh_send(), 0)
            new.assert_not_called()
            self.assertEqual(len(self.held()), 2)
            shopping.home(day(4), False, B)
            self.assertEqual(shopping.fresh_send(), 2)
        self.assertEqual(self.held(), [])

    def test_a_preview_remembers_nothing(self):
        self.on(1)
        plan.suggest(day(3), self.curry, B)
        self.assertEqual(self.names(shopping.compute([], start=day(0), days=7, remember=False)), ["Hähnchenbrust", "Koriander"])
        self.assertEqual(self.held(), [])

    def test_courses_too_and_a_new_list_starts_again(self):
        self.on(2)
        course = plan.course_add(day(6), "dessert", B, recipe_id=self.soup)["id"]
        shopping.compute([], start=day(0), days=7)
        self.assertEqual(self.held(), [(day(6), -course, "sahne")])
        shopping.new_compute([], start=day(0), days=7)                         # rebuilt: held back again, once
        self.assertEqual(self.held(), [(day(6), -course, "sahne")])

    def test_chosen_again_when_near_takes_the_held_back_along(self):
        self.on(2)
        plan.suggest(day(5), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        with mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=4)):
            r = shopping.compute([], start=day(5), days=1, days_choice=[day(5)], classify=["hähnchenbrust", "kokosmilch"])
        self.assertTrue([x for x in r["items"] if "hnchen" in x])
        # CodeRabbit on #194: the rows go once their entry is on the list (the job does not add them a second time) – the
        # unticked coriander at once
        self.assertEqual(self.held(), [(day(5), self.curry, "hähnchenbrust")])
        self.assertEqual([x["name"] for x in r["release"]], ["hähnchenbrust"])
        rel = shopping.Release()
        rel.take(r, r["release"])
        rel.written("Kokosmilch: 1 Dose")
        self.assertEqual(len(self.held()), 1)
        rel.written(next(x for x in r["items"] if "hnchen" in x))
        self.assertEqual(self.held(), [])
        rel.finish()

    def test_a_fill_failing_half_way_keeps_the_rest_for_the_job(self):
        # Codex 3: a near meal's rows go only once the whole list is written – a failure half-way puts the list back
        # as it was (ha.shopping_list_new) and keeps every row
        import api
        self.on(2)
        plan.suggest(day(5), self.curry, B)
        shopping.compute([], start=day(0), days=7)

        def half(entity, items, written, **_fill):
            new = items([])
            written(next(x for x in new["items"] if "hnchen" in x))
            raise RuntimeError("down")
        with mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=4)), \
                mock.patch.object(ha, "available", return_value=True), mock.patch.object(api, "_items", return_value="todo.list"), \
                mock.patch.object(ha, "shopping_list_new", side_effect=half), self.assertRaises(RuntimeError):
            api.shopping_fill(days=3, start=day(4), days_choice=[day(5)])
        self.assertEqual(self.held(), [(day(5), self.curry, "hähnchenbrust"), (day(5), self.curry, "koriander")])
        with mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=4)), \
                mock.patch.object(ha, "available", return_value=True), mock.patch.object(api, "_items", return_value="todo.list"), \
                mock.patch.object(ha, "shopping_list_new", side_effect=lambda e, items, written, **_fill: items([])):
            self.assertTrue(api.shopping_fill(days=3, start=day(4), days_choice=[day(5)], new=True)["ok"])
        self.assertEqual(self.held(), [])                                      # written as a whole: gone

    def test_a_list_the_caller_writes_takes_the_held_along(self):
        # independent review: the /shopping route returns the list – a near meal's rows go at once, not in the answer
        self.on(2)
        plan.suggest(day(5), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        with mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=4)):
            r = shopping.compute([], start=day(5), days=1, days_choice=[day(5)])
        shopping.released(r)
        self.assertNotIn("release", r)
        self.assertEqual(self.held(), [])

    def test_a_rebuild_keeps_what_is_held_for_a_day_at_home(self):
        # CodeRabbit on #194: a rebuild does not delete what a day marked at home holds back
        self.on(2)
        settings.current["home_days"] = True
        plan.suggest(day(5), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        shopping.home(day(5), True, B)
        shopping.new_compute([], start=day(0), days=7)
        self.assertEqual(len(self.held()), 2)

    def test_moving_a_dish_takes_its_fresh_things_along(self):
        self.on(2)
        plan.suggest(day(2), self.soup, B)
        plan.suggest(day(5), self.curry, B)
        course = plan.course_add(day(5), "side", B, text="1 Baguette")["id"]
        shopping.compute([], start=day(0), days=7)
        plan.move(day(5), day(2), B)                                           # swapped: the curry is near now
        self.assertEqual(self.held(), [(day(2), self.curry, "hähnchenbrust"), (day(2), self.curry, "koriander"),
                                       (day(5), -course, "baguette")])          # the course stays on its day

    def test_the_same_dish_on_both_days_moves_too(self):
        self.on(1)
        plan.suggest(day(5), self.curry, B)
        plan.suggest(day(6), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        plan.move(day(5), day(6), B)
        self.assertEqual(len(self.held()), 4)

    def test_due_ones_from_the_recipe_as_it_is_now(self):
        self.on(2)
        plan.suggest(day(4), self.curry, B)
        course = plan.course_add(day(4), "side", B, recipe_id=self.soup)["id"]
        plan.suggest(day(9), recipe("Weg", ["300 g Lachs"]), B)
        shopping.compute([], start=day(0), days=10)
        # edited since: the chicken twice (both come), the coriander gone; the salad unticked then, now there – not held
        db.run("UPDATE recipes SET ingredients=? WHERE id=?",
               '["300 g Hähnchenbrust", "## Topping", "200 g Hähnchenbrust", "1 Kopfsalat"]', self.curry)
        db.run("INSERT INTO pantry (name, staple) VALUES ('sahne', 1)")          # always at home now: left out
        db.run("INSERT INTO fresh_later VALUES (?,?,?,?,?,?)", day(-1), self.curry, "brötchen", "Alt", 1.0, "de")      # past
        db.run("INSERT INTO fresh_later VALUES (?,?,?,?,?,?)", day(3), self.soup, "sahne", "Ersetzt", 1.0, "de")       # not planned
        db.run("INSERT INTO fresh_later VALUES (?,?,?,?,?,?)", day(3), -999, "sahne", "Gang", 1.0, "de")               # no course
        with mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=2)):
            r = shopping.fresh_due(["1 l Milch"])
        self.assertIn("Milch: 1 l", r["items"])                               # what is on the list stays
        self.assertIn("Hähnchenbrust: 500 g", r["items"])
        self.assertFalse([x for x in r["items"] if "Sahne" in x or "Koriander" in x or "Salat" in x or "Brötchen" in x
                          or "Lachs" in x])
        # all but the far one and the coriander the recipe no longer has (it stays until its day is past)
        self.assertEqual(len(r["due"]), 5)
        self.assertNotIn("koriander", [d["name"] for d in r["due"]])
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
        with shopping.FILL_LOCK:
            self.assertEqual(shopping.fresh_send(), 0)                         # a list being made: the next round
        self.assertEqual(len(self.held()), 2)                                  # kept for the next round

        def rewrite(entity, items, written, **_fill):
            self.assertEqual(entity, "todo.list")
            new = items(["Brot"])
            for t in new["items"]:
                written(t)
            return new
        with mock.patch.dict("os.environ", {"FOOODIE_LIST": "todo.list"}), mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(ha, "shopping_list_new", side_effect=rewrite) as new:
            self.assertEqual(shopping.fresh_send(), 2)
        new.assert_called_once()
        self.assertEqual(self.held(), [])

    def test_only_stale_rows_leave_the_list_alone(self):
        self.on(2)
        db.run("INSERT INTO fresh_later VALUES (?,?,?,?,?,?)", day(-1), self.curry, "brötchen", "Alt", 1.0, "de")
        with mock.patch.object(ha, "shopping_list_new") as new:
            self.assertEqual(shopping.fresh_send(), 0)
        new.assert_not_called()
        self.assertEqual(self.held(), [])

    def test_switched_off_what_is_held_back_comes_at_once(self):
        self.on(2)
        plan.suggest(day(6), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        settings.current["fresh_later"] = False
        with mock.patch.dict("os.environ", {"FOOODIE_LIST": "todo.list"}), mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(ha, "shopping_list_new", side_effect=lambda e, items, written, **_fill: [written(t) for t in items([])["items"]]) as new:
            self.assertEqual(shopping.fresh_send(), 2)
        self.assertTrue([x for x in new.call_args.args[1]([])["items"] if "hnchen" in x])
        self.assertEqual(self.held(), [])

    def test_the_reminder_round_runs_the_job(self):
        with mock.patch.object(shopping, "fresh_send") as job, mock.patch.object(reminders, "_due", return_value=False):
            reminders._quarter = None
            reminders.check(dt.datetime(2026, 12, 21, 9, 0), lambda *a: None, list)
            reminders.check(dt.datetime(2026, 12, 21, 9, 5), lambda *a: None, list)   # the same quarter: not again
        job.assert_called_once_with()


    def test_unticked_when_chosen_again_is_no_longer_held(self):
        # CodeRabbit on #194: choosing the meal again replaces what was held for it
        self.on(2)
        plan.suggest(day(5), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        shopping.compute([], start=day(5), days=1, days_choice=[day(5)], classify=["kokosmilch", "fresh:koriander"])
        self.assertEqual(self.held(), [(day(5), self.curry, "koriander")])

    def test_a_rebuild_of_some_days_keeps_the_others(self):
        # CodeRabbit on #194: day +5 not chosen keeps its held rows
        self.on(2)
        plan.suggest(day(5), self.curry, B)
        plan.suggest(day(6), recipe("Fisch", ["300 g Lachs"]), B)
        shopping.compute([], start=day(0), days=7)
        shopping.new_compute([], start=day(0), days=7, days_choice=[day(6)])
        self.assertEqual([h[2] for h in self.held()], ["hähnchenbrust", "koriander", "lachs"])

    def test_each_meal_in_its_list_language_the_list_as_it_is(self):
        # CodeRabbit on #194: the names were taken in the list language, the job splits each meal in it again; the
        # entries already on the list are read as now, not in the meal's language
        self.on(2)
        plan.suggest(day(4), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        en = recipe("Burger", ["500 g mince"])
        plan.suggest(day(3), en, B)
        db.run("INSERT INTO fresh_later VALUES (?,?,?,?,?,?)", day(3), en, "ground beef", "Burger", 1.0, "en")
        seen = []

        def rewrite(entity, items, written, **_fill):
            seen.append(items(["2 Zwiebeln"])["items"])
            for t in seen[-1]:
                written(t)
        later = mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=2))
        with later, mock.patch.dict("os.environ", {"FOOODIE_LIST": "todo.list"}), \
                mock.patch.object(ha, "available", return_value=True), mock.patch.object(ha, "shopping_list_new", side_effect=rewrite):
            self.assertEqual(shopping.fresh_send(), 3)                         # both languages in one round
        self.assertEqual(len(seen), 1)
        self.assertTrue([x for x in seen[0] if "beef" in x.lower()], seen)
        self.assertTrue([x for x in seen[0] if "hnchen" in x], seen)
        self.assertIn("2 Zwiebeln", seen[0])                                  # as it is on the list
        self.assertEqual(self.held(), [])

    def test_nothing_to_add_leaves_the_list_alone(self):
        # independent review: a name the recipe no longer has must not rewrite the list every quarter hour
        self.on(2)
        plan.suggest(day(4), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        db.run("UPDATE recipes SET ingredients=? WHERE id=?", '["1 Dose Kokosmilch", "1 Bund Koriander"]', self.curry)
        db.run("INSERT INTO pantry (name, staple) VALUES ('koriander', 1)")
        later = mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=2))
        with later, mock.patch.object(ha, "shopping_list_new") as new:
            self.assertEqual(shopping.fresh_send(), 0)
        new.assert_not_called()
        self.assertEqual(self.held(), [(day(4), self.curry, "hähnchenbrust")])  # stays until its day is past

    def test_a_row_without_language_is_split_in_the_app_language(self):
        self.on(2)
        plan.suggest(day(2), self.curry, B)
        db.run("INSERT INTO fresh_later VALUES (?,?,?,?,?,?)", day(2), self.curry, "hähnchenbrust", "Curry", 1.0, None)
        r = shopping.fresh_due([])
        self.assertTrue([x for x in r["items"] if "hnchen" in x])
        self.assertEqual(len(r["due"]), 1)

    def test_a_write_failing_half_way_keeps_every_row_for_the_next_round(self):
        # Codex 3: the rows go once the whole list is written – a failure half-way keeps every row (the list is put
        # back as it was, so nothing is added twice)
        self.on(2)
        plan.suggest(day(4), self.curry, B)
        shopping.compute([], start=day(0), days=7)

        def before(entity, items, written, **_fill):
            items([])
            raise RuntimeError("down")

        first = []

        def during(entity, items, written, **_fill):
            first.append(items([])["items"][0])
            written(first[0])
            raise RuntimeError("down")
        later = mock.patch.object(plan, "today", return_value=TODAY + dt.timedelta(days=2))
        with later, mock.patch.dict("os.environ", {"FOOODIE_LIST": "todo.list"}), mock.patch.object(ha, "available", return_value=True):
            with mock.patch.object(ha, "shopping_list_new", side_effect=before), self.assertRaises(RuntimeError):
                shopping.fresh_send()
            self.assertEqual(len(self.held()), 2)                              # nothing written: kept
            with mock.patch.object(ha, "shopping_list_new", side_effect=during), self.assertRaises(RuntimeError):
                shopping.fresh_send()
        self.assertEqual(len(self.held()), 2)                                  # written half-way: all kept
        again = []
        with later, mock.patch.dict("os.environ", {"FOOODIE_LIST": "todo.list"}), mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(ha, "shopping_list_new", side_effect=lambda e, items, written, **_fill: again.append(items([])) or again[0]):
            shopping.fresh_send()
        self.assertEqual(again[0]["items"][0], first[0])                       # the next round brings the same, once
        self.assertEqual(self.held(), [])

    def test_moving_is_one_step(self):
        # CodeRabbit on #194: a failing move leaves the dishes and their held rows as they were
        self.on(2)
        plan.suggest(day(5), self.curry, B)
        shopping.compute([], start=day(0), days=7)
        before = self.held()
        real = db.run

        def run(sql, *a):
            if sql.startswith("DELETE FROM fresh_later"):
                raise RuntimeError("disk")
            return real(sql, *a)
        with mock.patch.object(db, "run", side_effect=run), self.assertRaises(RuntimeError):
            plan.move(day(5), day(3), B)
        self.assertEqual(self.held(), before)
        self.assertEqual(plan.winner_recipe(day(5)), self.curry)


class OneWriter(unittest.TestCase):
    """CodeRabbit on #194: every path that rewrites the Home Assistant list shares the lock of the fill route and the
    fresh-things job – busy for longer, it gives up instead of adding the same entries twice."""
    def setUp(self):
        import api
        self.api = api
        for p in (mock.patch.object(api, "FILL_WAIT", 0.01), mock.patch.object(api, "shopping_fill", return_value={"entries": 3}),
                  mock.patch.object(ha, "shopping_list_new"), mock.patch.object(ha, "available", return_value=True)):
            p.start()
            self.addCleanup(p.stop)

    def busy(self):
        shopping.FILL_LOCK.acquire()
        self.addCleanup(shopping.FILL_LOCK.release)

    def test_sorting_and_the_minimum_stock(self):
        with mock.patch.object(self.api.pantry, "low", return_value=[{"ingredient": "milch"}]):
            self.assertTrue(self.api.min_check())
            self.api._resort()
            self.assertEqual(self.api.shopping_fill.call_count, 2)
            self.busy()
            with mock.patch("traceback.print_exc") as logged:
                self.assertFalse(self.api.min_check())                     # busy: quietly the next fill's job
            logged.assert_not_called()
        self.assertEqual(self.api.shopping_fill.call_count, 2)
        # sorting in the background waits for the list instead of giving up – one at a time, a second scan meanwhile
        # is sorted along (independent review: three scans must not hold all three workers)
        import threading
        waiting = threading.Thread(target=self.api._resort)
        waiting.start()
        while not self.api._RESORT_QUEUED.locked() and waiting.is_alive():     # never hangs: a dead thread fails below
            waiting.join(0.01)
        self.api._resort()                                                     # returns at once
        shopping.FILL_LOCK.release()
        waiting.join()
        shopping.FILL_LOCK.acquire()                                           # for the cleanup's release
        self.assertEqual(self.api.shopping_fill.call_count, 3)
        self.assertFalse(self.api._RESORT_QUEUED.locked())

    def test_renaming_a_scanned_product(self):
        with mock.patch.object(self.api.scanner, "set_name", return_value="Hafermilch"), \
                mock.patch.object(self.api.scanner, "text_of", return_value="Hafermilch"), \
                mock.patch.object(self.api.scanner, "unknown", return_value=[]), \
                mock.patch.object(self.api, "_items", return_value="todo.list"), \
                mock.patch.object(self.api, "open_shopping_list",
                                  return_value=["Unbekannter Artikel (EAN 4000000000000)"]):
            self.api.barcode_name("4000000000000", "Hafermilch")
            self.assertEqual(ha.shopping_list_new.call_count, 1)
            self.busy()
            with self.assertRaises(plan.Unavailable):          # CodeRabbit on #194: not renamed on the list – try again
                self.api.barcode_name("4000000000000", "Hafermilch")
        self.assertEqual(ha.shopping_list_new.call_count, 1)

    def test_the_voice_assistant(self):
        seen = []

        def answer(d, fill, speaker, changed):
            seen.append(fill("2026-12-22"))
            return "ok"
        with mock.patch.object(self.api.assist, "answer", side_effect=answer):
            self.api.assist_answer({})
            self.assertEqual(seen, [{"entries": 3}])
            self.busy()
            with self.assertRaises(plan.Error):
                self.api.assist_answer({})


class Settings(unittest.TestCase):
    def test_off_and_the_days_only_with_it(self):
        entry = {x[0]: x for x in settings.LIST}
        self.assertIs(entry["fresh_later"][2], False)
        self.assertEqual((entry["fresh_days"][2], entry["fresh_days"][5]), (2, (1, 4)))
        self.assertEqual(settings.REQUIRES["fresh_days"], "fresh_later")


if __name__ == "__main__":
    unittest.main()
