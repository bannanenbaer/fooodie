# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Writing the shopping list is cut off – the app or Home Assistant restarts, the disk is full: whatever the moment, the next
write ends with the amounts one uninterrupted write gives. Nothing counts twice, nothing is lost."""
import contextlib
import json
import os
import pathlib
import re
import sqlite3
import tempfile
from unittest import mock

import api
import db
import ha
import pantry
import plan
import scanner
import shopping
from tests.test_shopping_list_write import Todo, Writing


class CutOff(BaseException):
    """The process is gone: nothing in the app catches it, no clean-up runs."""


OLD, MEAL = ["8 Eier", "1 Brot"], {"Eier": 2, "Reis": 3}
DONE = {"Eier": 10, "Brot": 1, "Reis": 3}


def i18n_texts(text):
    """The text in every language of the app."""
    folder = pathlib.Path(ha.__file__).parent
    files = [folder / "de.json", *(folder / "languages").glob("*.json")]
    return [text, *(t for f in files if (t := json.loads(f.read_text(encoding="utf-8")).get(text)))]


def amounts(texts):
    res: dict[str, int] = {}
    for t in texts:
        number, name = t.split()
        res[name] = res.get(name, 0) + int(number)
    return res


class Apart(Todo):
    """A list that adds amounts up, but only of entries with the same note: “2 Eier (vom Hof)” stays beside “3 Eier”."""
    def __call__(self, domain, service, data=None, answer=False):
        if service == "add_item":
            amount, name = re.match(r"(?:(\d+) )?(.+)", data["item"]).groups()
            for e in self.items:
                there = re.match(r"(?:(\d+) )?(.+)", e["summary"]).groups()
                if there[1] == name:
                    self.count[service] = self.count.get(service, 0) + 1
                    e["summary"] = "%d %s" % (int(there[0] or 1) + int(amount or 1), name)
                    return None
        return super().__call__(domain, service, data, answer)


class Interrupted(Writing):
    def fill(self, todo, meal=True):
        """One fill as the app does it: what is on the list, and a meal that is only taken over once."""
        def items(pending):
            res = amounts(pending)
            if meal and not db.one("SELECT 1 FROM remembered WHERE name='meal'"):
                for name, n in MEAL.items():
                    res[name] = res.get(name, 0) + n
                shopping._write("INSERT INTO remembered VALUES ('Anna','meal','1')")
            return {"items": ["%d %s" % (n, name) for name, n in res.items()]}
        with mock.patch.object(ha, "call_service", todo), shopping.deferred():
            ha.shopping_list_new("todo.e", items, fill=meal)

    def cut(self, service, n, after, kind, meal=True, todo=None):
        """A write cut off at the n-th call of a service (after: it was still carried out) -> the list; None: not that many.
        todo: this list as it is, not a new one."""
        if todo is None:
            db.reconnect(":memory:")
            shopping._unstored.clear()
            todo = Todo(*OLD, **kind)
        before = todo.count.get(service, 0)

        def call(domain, name, data=None, answer=False):
            here = name == service and todo.count.get(name, 0) + 1 == before + n
            if here and not after:
                raise CutOff
            res = todo(domain, name, data, answer)
            if here:
                raise CutOff
            return res
        try:
            self.fill(call, meal)
        except CutOff:
            return todo
        return None

    def each(self, meal=True):
        """The list after each way to cut the write off."""
        for kind in ({}, {"merges": True}, {"sums": True}):
            for service in ("get_items", "add_item", "remove_item", "update_item"):
                for after in (False, True):
                    for n in range(1, 40):
                        todo = self.cut(service, n, after, kind, meal)
                        if todo is None:
                            break
                        self.where = (service, n, after, kind, todo.names())
                        yield todo

    def test_the_next_fill_counts_nothing_twice(self):
        seen = 0
        for todo in self.each():
            seen += 1
            self.fill(todo)
            self.assertEqual(amounts(todo.names()), DONE, self.where)
            self.fill(todo)                              # and it stays that way
            self.assertEqual(amounts(todo.names()), DONE, self.where)
        self.assertGreater(seen, 40)

    def test_sorting_cut_off_changes_no_amount(self):
        for todo in self.each(meal=False):
            self.fill(todo, meal=False)
            self.assertEqual(amounts(todo.names()), amounts(OLD), self.where)

    def test_the_job_that_tidies_up_first(self):
        for todo in self.each():
            with mock.patch.object(ha, "call_service", todo):
                ha.tidy("todo.e")
            self.fill(todo)
            self.assertEqual(amounts(todo.names()), DONE, self.where)

    def test_cut_off_twice(self):
        seen = 0
        for kind in ({}, {"merges": True}, {"sums": True}):
            for first in (("add_item", 1), ("add_item", 2), ("add_item", 3), ("add_item", 4), ("get_items", 4), ("remove_item", 1)):
                for second in (("add_item", 1), ("add_item", 2), ("add_item", 3), ("add_item", 5), ("get_items", 5), ("remove_item", 1), ("update_item", 1)):
                    for tidy in (False, True):
                        todo = self.cut(*first, True, kind)
                        if todo is None:
                            continue
                        if tidy:
                            with mock.patch.object(ha, "call_service", todo):
                                ha.tidy("todo.e")
                        between = todo.names()
                        seen += self.cut(*second, True, kind, todo=todo) is not None
                        after = todo.names()
                        self.fill(todo)
                        self.assertEqual(amounts(todo.names()), DONE, (kind, first, second, tidy, between, after))
        self.assertGreater(seen, 60)                     # (not every second write gets that far)

    def test_a_sort_or_an_hour_in_between(self):
        for todo in self.each():
            self.fill(todo, meal=False)
            self.fill(todo)
            self.assertEqual(amounts(todo.names()), DONE, self.where)
        for todo in self.each():
            with mock.patch.object(ha.time, "time", return_value=ha.time.time() + 5 * 3600):
                with mock.patch.object(ha, "call_service", todo):
                    ha.tidy("todo.e")
                self.fill(todo)
            self.assertEqual(amounts(todo.names()), DONE, self.where)

    def test_what_someone_does_after_it_counts(self):
        """An entry changed or added after the write was cut off is theirs, also when it looks like twice the amount."""
        for text in ("2 Brot", "3 Brot"):
            todo = self.cut("add_item", 1, False, {}, meal=False)
            todo.rename("1 Brot", text)
            with mock.patch.object(ha, "call_service", todo):
                ha.tidy("todo.e")
            self.assertEqual(todo.names(), ["8 Eier", text])
            self.fill(todo, meal=False)
            self.assertEqual(todo.names(), ["8 Eier", text])
        todo = self.cut("add_item", 1, False, {}, meal=False)
        todo.items.append({"summary": "1 Brot", "uid": "theirs"})
        with mock.patch.object(ha, "call_service", todo):
            ha.tidy("todo.e")
        self.assertEqual(todo.names(), ["8 Eier", "1 Brot", "1 Brot"])

    def test_a_change_after_the_list_was_seen_not_to_add_up(self):
        """The first entry already stood beside the old one: a list like that adds nothing up, a “2 Brot” is someone's."""
        for text in ("2 Brot", "3 Brot"):
            todo = self.cut("add_item", 2, False, {}, meal=False)
            todo.rename("1 Brot", text)
            self.fill(todo, meal=False)
            self.assertEqual(todo.names(), ["8 Eier", text])

    def gone(self, todo, n, after):
        """Home Assistant stops at the n-th entry put on (after: that one still arrived), the app goes on."""
        start, down = todo.count.get("add_item", 0), []

        def call(domain, name, data=None, answer=False):
            if down:
                raise ConnectionRefusedError
            if name == "add_item" and todo.count.get(name, 0) + 1 == start + n:
                down.append(1)
                if after:
                    todo(domain, name, data, answer)
                raise ConnectionResetError
            return todo(domain, name, data, answer)
        with contextlib.suppress(OSError, plan.Unavailable):
            self.fill(call)
        return bool(down)

    def test_home_assistant_stops_and_the_app_goes_on(self):
        seen = 0
        for kind in ({}, {"merges": True}, {"sums": True}):
            for between in ((), ("sort",), ("tidy",), ("tidy", "sort")):
                for n in range(1, 8):
                    for after in (False, True):
                        db.reconnect(":memory:")
                        shopping._unstored.clear()
                        todo = Todo(*OLD, **kind)
                        if not self.gone(todo, n, after):
                            continue
                        seen += 1
                        left = todo.names()
                        for what in between:
                            if what == "sort":
                                self.fill(todo, meal=False)
                            else:
                                with mock.patch.object(ha, "call_service", todo):
                                    ha.tidy("todo.e")
                        self.fill(todo)
                        self.assertEqual(amounts(todo.names()), DONE, (kind, between, n, after, left))
        self.assertGreater(seen, 60)

    def test_a_fill_and_then_a_sort_cut_off(self):
        seen = 0
        for kind, tidy in (({}, False), ({}, True), ({"sums": True}, False), ({"sums": True}, True)):
            for second in (("add_item", 3), ("add_item", 4), ("update_item", 1)):
                todo = self.cut("add_item", 3, True, kind)
                between = todo.names()
                seen += self.cut(*second, True, kind, meal=False, todo=todo) is not None
                if tidy:
                    with mock.patch.object(ha, "call_service", todo):
                        ha.tidy("todo.e")
                after = todo.names()
                self.fill(todo)
                self.assertEqual(amounts(todo.names()), DONE, (kind, tidy, second, between, after))
        self.assertGreater(seen, 4)

    def test_a_new_thing_put_on_twice_and_a_sort_cut_off(self):
        """A list that adds up shows “2 Reis” where one was to be found out about: with the fill it is still the new thing."""
        for tidy in (False, True):
            db.reconnect(":memory:")
            left = {"new": ["6 Reis", "3 Reis", False]}
            ha._store_left("todo.e", left, [["3 Reis", True, {}, ha.time.time(), True]])
            todo = Todo(*OLD, sums=True)
            todo.items.append({"summary": "6 Reis", "uid": "new"})
            if tidy:
                with mock.patch.object(ha, "call_service", todo):
                    ha.tidy("todo.e")
            self.fill(todo)
            self.assertEqual(amounts(todo.names()), DONE, tidy)

    def apart(self, old, meal, cut_at, sort_first, sort_again=False, wrong=None):
        """As the app fills: cut off right after the cut_at-th entry was put on (0: not at all), then the fill (again).
        sort_first: it is a sort that is cut off; sort_again: another one before the fill. wrong: how the first new text
        after that goes wrong."""
        db.reconnect(":memory:")
        shopping._unstored.clear()
        todo, seen = Apart(*old), []

        def call(domain, service, data=None, answer=False):
            res = todo(domain, service, data, answer)
            if service == "add_item" and todo.count[service] == cut_at:
                raise CutOff
            return res

        def fill(pending):
            parts = [*pending]
            if not db.one("SELECT 1 FROM remembered WHERE name='meal'"):
                parts += meal
                shopping._write("INSERT INTO remembered VALUES ('Anna','meal','1')")
            return shopping.compute(parts, days=0, remember=False)
        with mock.patch.object(shopping.ai, "question_json", side_effect=RuntimeError("no AI")):
            if cut_at:
                with contextlib.suppress(CutOff), mock.patch.object(ha, "call_service", call), shopping.deferred():
                    ha.shopping_list_new("todo.e", shopping.resort if sort_first else fill, fill=not sort_first, sorting=sort_first)
                    self.fail("not cut off")
                seen = ha.counted("todo.e", todo.items)
                todo.on("update_item", todo.count.get("update_item", 0) + 1, wrong)
            with mock.patch.object(ha, "call_service", todo):
                if sort_again:
                    with shopping.deferred():
                        ha.shopping_list_new("todo.e", shopping.resort, sorting=True)
                for _again in range(2):
                    with shopping.deferred():
                        ha.shopping_list_new("todo.e", fill, fill=True)
        return sorted(todo.names()), seen

    def test_a_list_that_adds_up_but_keeps_notes_apart(self):
        """The app's own “(je 200 ml)” beside the old entry does not mean that the list adds nothing up."""
        old, meal = ["1 Becher Sahne", "200 g Käse", "2 Eier"], ["1 Becher Sahne"]
        want, _seen = self.apart(old, meal, 0, False)
        self.assertIn("2 Eier", want)
        for n in range(1, 5):
            names, seen = self.apart(old, meal, n, False)
            self.assertEqual(names, want, n)
            self.assertIn("2 Eier", seen, n)

    def test_an_entry_with_a_note_added_up_by_a_sort_that_was_cut_off(self):
        for own in ("2 Eier (vom Hof)", "Ingwer (Bio)", "Milch (laktosefrei)"):
            old = [own, "Brot"]
            want, _seen = self.apart(old, ["500 g Mehl"], 0, True)
            self.assertIn(own, want)
            for cut_at in (1, 2, 3):
                for how in ((False,), (True,), (False, "refuse"), (False, "ignore")):          # (tried again by the next fill)
                    names, seen = self.apart(old, ["500 g Mehl"], cut_at, True, *how)
                    self.assertEqual(names, want, (own, cut_at, how))
                    self.assertIn(own, seen)

    def test_another_unit_beside_says_nothing(self):
        write = ha._Write("todo.e", [{"uid": "a", "summary": "500 ml Sahne"}], [])
        write.ours, write.holds = {"b"}, {"b": "3 Becher Sahne"}
        self.assertFalse(write.beside())
        write.holds = {"b": "200 ml Sahne"}
        self.assertTrue(write.beside())
        write.holds = {"b": "2 ml Sahne (je 200 ml)"}
        self.assertFalse(write.beside())

    def test_the_unit_behind_an_x(self):
        self.assertEqual([ha._unit(t) for t in ("3x Eier", "1 x Brot", "2x 400 g Tomaten", "2 Eier")], ["", "", "g", ""])

    def test_an_x_is_no_word_of_someones_own(self):
        for now, own in (("4x Salbeitee", False), ("4x Salbeitee (Bio)", True)):
            self.assertIs(ha._own_words("4 Salbeitee", now), own, now)

    def test_a_long_list_is_read_once(self):
        """What counts on a list of many entries, all still open for the write that was cut off: each text is read once."""
        names = ["%d Ding%s" % (i % 9 + 1, "".join(chr(97 + int(c)) for c in "%03d" % i)) for i in range(60)]
        there = [{"uid": "n%d" % i, "summary": t} for i, t in enumerate(names)]
        writing = [[t + " (x)", False, {}, ha.time.time(), True, []] for t in reversed(names)]
        ha._store_left("todo.e", {}, [], writing)
        with mock.patch.object(ha, "_parts", side_effect=ha._parts) as read:
            ha.counted("todo.e", there)
        self.assertLess(read.call_count, 1000)

    def test_a_list_known_not_to_add_up(self):
        todo = Todo(*OLD)
        db.reconnect(":memory:")
        self.fill(todo, meal=False)
        self.assertIs(ha._kept("todo.e", "list_written")["adds_up"], False)
        self.cut("add_item", 1, False, {}, meal=False, todo=todo)
        todo.rename("8 Eier", "16 Eier")
        self.fill(todo, meal=False)
        self.assertEqual(todo.names(), ["16 Eier", "1 Brot"])

    def test_a_list_that_merges_is_known_not_to_add_up(self):
        todo = Todo(*OLD, merges=True)
        self.fill(todo, meal=False)
        self.assertIs(ha._kept("todo.e", "list_written")["adds_up"], False)
        for text in ("Brot", "Tee"):                   # without an amount merging says nothing about adding up
            db.reconnect(":memory:")
            self.write(Todo(text, merges=True), [text])
            self.assertIsNone(ha._kept("todo.e", "list_written")["adds_up"])

    def test_a_list_known_to_add_up_stays_so_when_adds_get_lost(self):
        todo = Todo("8 Eier", sums=True)
        self.fill(todo, meal=False)
        self.assertIs(ha._kept("todo.e", "list_written")["adds_up"], True)
        lost = Todo("8 Eier", sums=True).always("add_item", "ignore")
        self.fill(lost, meal=False)
        self.assertIs(ha._kept("todo.e", "list_written")["adds_up"], True)

    def test_the_second_add_is_refused(self):
        """On a list that adds up an entry is put on twice to find that out: the second one refused, the sum is not taken
        for what was there."""
        for service, n in (("add_item", 2), ("add_item", 3), ("add_item", 4)):
            db.reconnect(":memory:")
            shopping._unstored.clear()
            todo = Todo(*OLD, sums=True).on(service, n, "refuse")
            with contextlib.suppress(plan.Unavailable, RuntimeError):
                self.fill(todo)
            self.fill(todo, meal=not db.one("SELECT 1 FROM remembered WHERE name='meal'"))
            self.assertEqual(amounts(todo.names()), DONE, n)

    def test_ticked_off_and_the_other_one_cannot_be_taken_off(self):
        for failing in ("refuse", "ignore"):
            db.reconnect(":memory:")
            todo = Todo("8 Eier", "1 Brot").on("add_item", 2, lambda t: t.tick("8 Eier")).always("remove_item", failing)
            self.fill(todo, meal=False)
            self.assertIn("8 Eier", todo.names())
            todo.wrong.clear()
            with mock.patch.object(ha, "call_service", todo):
                ha.tidy("todo.e")
            self.assertEqual(todo.names(), ["1 Brot"], failing)
            # the same when the write fails as well
            db.reconnect(":memory:")
            todo = Todo("8 Eier", "1 Brot").on("add_item", 2, lambda t: t.tick("8 Eier") or "refuse").always("remove_item", failing)
            with self.assertRaises(RuntimeError):
                self.fill(todo, meal=False)
            todo.wrong.clear()
            with mock.patch.object(ha, "call_service", todo):
                ha.tidy("todo.e")
            self.assertEqual(todo.names(), ["1 Brot"], failing)

    def test_ticked_off_and_cut_off_before_the_other_one_goes(self):
        todo = Todo("8 Eier", "1 Brot").on("add_item", 2, lambda t: t.tick("8 Eier"))
        with mock.patch.object(ha, "_take_off", side_effect=CutOff), self.assertRaises(CutOff):
            self.fill(todo, meal=False)
        self.assertIn("8 Eier", todo.names())
        with mock.patch.object(ha, "call_service", todo):
            ha.tidy("todo.e")
        self.assertEqual(todo.names(), ["1 Brot"])

    def test_one_ticked_one_changed_and_cut_off(self):
        """Both are noted: the other one of the eggs and the old bread go the next time."""
        def hand(todo):
            todo.tick("8 Eier")
            todo.rename("1 Brot", "4 Brot", last=True)
        todo = Todo("8 Eier", "1 Brot", "2 Tee").on("add_item", 3, hand)
        with mock.patch.object(ha, "_take_off", side_effect=CutOff), self.assertRaises(CutOff):
            self.fill(todo, meal=False)
        with mock.patch.object(ha, "call_service", todo):
            ha.tidy("todo.e")
        self.assertEqual(sorted(todo.names()), ["2 Tee", "4 Brot"])

    def test_one_of_the_two_changed_and_cut_off_before_the_other_one_goes(self):
        for last in (True, False):
            db.reconnect(":memory:")
            todo = Todo("8 Eier", "1 Brot").on("add_item", 2, lambda t, last=last: t.rename("8 Eier", "9 Eier", last=last))
            with mock.patch.object(ha, "_take_off", side_effect=CutOff), self.assertRaises(CutOff):
                self.fill(todo, meal=False)
            with mock.patch.object(ha, "call_service", todo):
                ha.tidy("todo.e")
            self.assertEqual(sorted(todo.names()), ["1 Brot", "9 Eier"], last)

    def test_cut_off_while_a_failed_write_is_taken_back(self):
        """One of the two eggs ticked off or changed by hand, the next add is refused: from the moment the app has seen that,
        a crash at any call leaves the other one noted."""
        def change(last):
            return lambda todo: todo.rename("8 Eier", "9 Eier", last=last)
        for hand, there in ((lambda t: t.tick("8 Eier"), ["1 Brot"]), (lambda t: t.tick("8 Eier", "new1"), ["1 Brot"]),
                            (change(True), ["1 Brot", "9 Eier"]), (change(False), ["1 Brot", "9 Eier"])):
            for service, n in (("get_items", 5), ("remove_item", 1), ("get_items", 6), ("get_items", 99)):
                db.reconnect(":memory:")
                todo = Todo("8 Eier", "1 Brot").on("add_item", 2, lambda t, hand=hand: hand(t) or "refuse")

                def call(domain, name, data=None, answer=False, todo=todo, at=(service, n)):
                    if (name, todo.count.get(name, 0) + 1) == at:
                        raise CutOff
                    return todo(domain, name, data, answer)
                with mock.patch.object(ha, "call_service", call), self.assertRaises(RuntimeError if n == 99 else CutOff):
                    self.fill(call, meal=False)
                self.assertEqual(todo.count["add_item"], 2)
                with mock.patch.object(ha, "call_service", todo):
                    ha.tidy("todo.e")
                self.assertEqual(sorted(todo.names()), there, (service, n))

    def test_another_list_in_between(self):
        todo = self.cut("remove_item", 1, False, {})
        other = Todo("2 Salz")

        def call(domain, name, data=None, answer=False):
            r = other(domain, name, data, answer)
            return {"service_response": {"todo.b": r["service_response"]["todo.e"]}} if answer else r
        with mock.patch.object(ha, "call_service", call), shopping.deferred():
            ha.shopping_list_new("todo.b", lambda pending: {"items": pending})
        self.assertEqual(ha.counted("todo.e", todo.items), ["10 Eier", "1 Brot", "3 Reis"])

    def test_the_note_of_an_older_version(self):
        db.run("INSERT OR REPLACE INTO remembered VALUES ('_system','list_left_over',?)",
               '{"entity": "todo.e", "entries": {"old0": ["Tee", null, false]}, "unsure": []}')
        self.assertEqual(ha.counted("todo.e", [{"summary": "Tee", "uid": "old0"}]), [])

    def test_a_note_in_brackets_typed_by_hand(self):
        """“Ingwer (Bio)” typed by hand keeps its note, next to what a meal brings; without a note an entry is read as usual."""
        for text, own in (("Ingwer (Bio)", True), ("2 Eier (vom Hof)", True), ("2 Eier", False), ("2 Becher Sahne (je 200 g)", False),
                          ("500 g Mehl", False), ("Salz und Pfeffer (grob)", False)):
            db.reconnect(":memory:")
            todo, counted = Todo("1 Brot", text), []
            with mock.patch.object(ha, "call_service", todo), shopping.deferred():
                ha.shopping_list_new("todo.e", lambda pending, c=counted: c.extend(pending) or {"items": pending}, fill=True)
            self.assertEqual(text not in counted, own, text)
            self.assertIn(text, todo.names())

    def test_a_note_in_brackets_when_sorting(self):
        """It goes to its section with the others, two of the same become one – and the next fill still leaves it alone."""
        todo, seen = Todo("Klopapier", "Ingwer (Bio)", "Butter", "Ingwer (Bio)", "Zwiebeln"), []

        def fill(pending):
            seen.append(pending)
            return shopping.compute([*pending, "20 g Ingwer"], days=0, remember=False)
        with mock.patch.object(ha, "call_service", todo), mock.patch.object(shopping.ai, "question_json", side_effect=RuntimeError("no AI")):
            for _again in range(2):
                with shopping.deferred():
                    ha.shopping_list_new("todo.e", shopping.resort, sorting=True)
                self.assertEqual(todo.names(), ["Ingwer (Bio)", "Zwiebeln", "Butter", "Klopapier"])
            for _again in range(2):
                with shopping.deferred():
                    ha.shopping_list_new("todo.e", fill, fill=True)
                self.assertNotIn("Ingwer (Bio)", seen[-1])
                self.assertEqual(todo.names().count("Ingwer (Bio)"), 1)

    def test_a_sort_cut_off_leaves_no_copy_of_a_note(self):
        """“Ingwer (Bio)” is on the list twice then: the next fill takes the copy off, and so does the job that tidies up."""
        old = ["Klopapier", "Ingwer (Bio)", "Butter"]
        for service, after, n in (("add_item", False, 2), ("add_item", False, 3), ("add_item", True, 2), ("add_item", True, 3),
                                  ("remove_item", False, 1), ("remove_item", True, 1)):
            for error in (CutOff, ConnectionResetError):
                for filled in (False, True):
                    for tidied in (False, True):
                        db.reconnect(":memory:")
                        shopping._unstored.clear()
                        todo, count = Todo(*old), []

                        def write(call, items, todo=todo, **kind):
                            with mock.patch.object(ha, "call_service", call), shopping.deferred():
                                ha.shopping_list_new("todo.e", items, **kind)
                            return todo.names()

                        def call(domain, name, *a, todo=todo, count=count, service=service, after=after, n=n, error=error, **k):
                            count.append(name)
                            here = name == service and count.count(name) == n
                            if here and not after:
                                raise error
                            res = todo(domain, name, *a, **k)
                            if here:
                                raise error
                            return res
                        if filled:
                            write(todo, lambda pending: {"items": pending}, fill=True)
                        with contextlib.suppress(CutOff, ConnectionResetError):
                            write(call, lambda pending: {"items": pending[::-1]}, sorting=True)
                        with self.subTest(service=service, after=after, error=error, filled=filled, tidied=tidied):
                            self.assertGreaterEqual(len(todo.names()), 3)
                            if tidied:
                                with mock.patch.object(ha, "call_service", todo):
                                    ha.tidy("todo.e")
                                self.assertEqual(todo.names().count("Ingwer (Bio)"), 1)
                            self.assertEqual(sorted(write(todo, lambda pending: {"items": [*pending, "2 Eier"]}, fill=True)),
                                             sorted([*old, "2 Eier"]))

    def test_a_copy_that_turns_up_late(self):
        """Sorting failed, and its entry is only shown afterwards."""
        todo = Todo("Brot", "Ingwer (Bio)", "Ingwer (Bio)")
        first, second = (e["uid"] for e in todo.items[1:])
        ha._store_left("todo.e", {}, [["Ingwer (Bio)", False, {first: "Ingwer (Bio)"}, ha.time.time(), False]])
        with mock.patch.object(ha, "call_service", todo), shopping.deferred():
            ha.shopping_list_new("todo.e", lambda pending: {"items": [*pending, "2 Eier"]}, fill=True)
        self.assertEqual(sorted(todo.names()), ["2 Eier", "Brot", "Ingwer (Bio)"])
        self.assertNotIn(second, [e["uid"] for e in todo.items])

    def test_sorting_says_so(self):
        for only_sort in (True, False):
            with mock.patch.object(ha, "shopping_list_new", return_value={"items": []}) as new, mock.patch.object(api, "_items", return_value="todo.e"), \
                    mock.patch.object(ha, "available", return_value=True), contextlib.suppress(Exception):
                api.shopping_fill(only_sort=only_sort)
            self.assertEqual([new.call_args.kwargs[x] for x in ("sorting", "fill")], [only_sort, not only_sort])

    def test_a_scanned_entry_gets_its_name(self):
        """The list is worked out anew for it, not just sorted: a note of someone's stays all the same."""
        for text in i18n_texts(scanner.UNKNOWN):
            self.assertFalse(ha._own_words(ha._as_written(text % "4001"), text % "4001"), text)
        todo = Todo("Brot", "Ingwer (Bio)", "Unbekannt")
        with mock.patch.object(ha, "call_service", todo), shopping.deferred():
            ha.shopping_list_new("todo.e", lambda p: scanner.new_list([x for x in p if x != "Unbekannt"], "Milch"))
        self.assertEqual(sorted(todo.names()), ["Brot", "Ingwer (Bio)", "Milch"])

    def test_a_database_that_cannot_be_written_when_sorting(self):
        """The real thing: its own transaction fails as well."""
        with tempfile.TemporaryDirectory() as folder:
            db.reconnect(os.path.join(folder, "x.db"))
            self.addCleanup(db.reconnect, ":memory:")
            todo = Todo(*OLD)
            db.con().execute("PRAGMA query_only=ON")
            with mock.patch.object(ha, "call_service", todo), shopping.deferred():
                ha.shopping_list_new("todo.e", lambda pending: {"items": pending[::-1]}, sorting=True)
            db.con().execute("PRAGMA query_only=OFF")
            db.reconnect(":memory:")
        self.assertEqual(todo.names(), OLD[::-1])

    def test_what_someone_noted_is_there(self):
        """Milk run out or below its minimum stock: “Milch (laktosefrei)” is on the list already."""
        for fill in (True, False):
            for own in (["Milch (laktosefrei)", "Butter (weich)"], []):
                db.reconnect(":memory:")
                pantry.setup()
                db.run("INSERT INTO pantry (name,used_up) VALUES ('milch',1)")
                db.run("INSERT INTO min_stock VALUES ('butter',250,'g')")
                todo = Todo("1 Brot", *own)
                with mock.patch.object(ha, "call_service", todo), shopping.deferred():
                    ha.shopping_list_new("todo.e", lambda p, fill=fill: shopping.compute(p, days=0) if fill else shopping.resort(p),
                                         fill=fill, sorting=not fill)
                with self.subTest(fill=fill, own=own):
                    self.assertEqual([sum(x in t for t in todo.names()) for x in ("Brot", "Milch", "Butter")], [1, 1, 1], todo.names())
                    self.assertLessEqual({*own}, {*todo.names()})

    def test_a_full_disk_when_sorting(self):
        """Sorting has no meals to keep: it goes on without its note. Full only in the middle: the list as it was."""
        real = db.run
        for full, names in ((lambda n: True, ["1 Brot", "8 Eier"]), (lambda n: n > 1, OLD)):
            db.reconnect(":memory:")
            todo, count = Todo(*OLD), []

            def run(sql, *a, full=full, count=count):
                count.append(sql)
                if full(len(count)):
                    raise sqlite3.OperationalError("database or disk is full")
                return real(sql, *a)
            with mock.patch.object(db, "run", run), mock.patch.object(ha, "call_service", todo), shopping.deferred(), \
                    contextlib.suppress(sqlite3.OperationalError):
                ha.shopping_list_new("todo.e", lambda pending: {"items": pending[::-1]})
            self.assertEqual(todo.names(), names)

    def test_one_that_was_to_go_itself_is_no_other_one(self):
        """Cut off with an old “3 Reis” still to be taken off: the new one is the only one of it that counts."""
        now, there = ha.time.time(), [{"uid": "b", "summary": "3 Reis"}]
        for gone, other in ((["a"], False), ([], True)):
            writing = [["3 Reis", False, {"a": "3 Reis"}, now, True, gone]]
            ha._store_left("todo.e", {}, [], writing)
            self.assertEqual("b" in ha._left_over("todo.e", there), other)
            self.assertEqual(ha._shown_late(writing, there, True)["b"][2], other)
        ha._store_left("todo.e", {"a": ["3 Reis", None, False]}, [], writing)              # (left over by an earlier write)
        self.assertNotIn("b", ha._left_over("todo.e", there))

    def test_nor_when_the_new_one_cannot_be_taken_back(self):
        old, both = [{"uid": "a", "summary": "3 Reis"}], [{"uid": "a", "summary": "3 Reis"}, {"uid": "b", "summary": "3 Reis"}]
        for gone, other in (({"a"}, False), ((), True)):
            write = ha._Write("todo.e", old, old, gone)
            write.ours, write.holds = {"b"}, {"b": "3 Reis"}
            with mock.patch.object(ha, "_open_entries", return_value=both), mock.patch.object(write, "settle", return_value={}), \
                    mock.patch.object(ha, "_take_off", side_effect=lambda _e, entries, **_k: entries):
                self.assertEqual(write.take_back(lambda _entries: None), {"b": ["3 Reis", None, other]})

    def test_without_an_amount(self):
        """A list that counts what has no amount: “Zwiebeln”, then “2 Zwiebeln”."""
        for now, grown in (("2 Zwiebeln", True), ("3 Zwiebeln", True), ("5 Zwiebeln", False)):
            ha._store_left("todo.e", {}, [], [["Zwiebeln", True, {"a": "Zwiebeln"}, ha.time.time(), True, []]])
            self.assertEqual(ha.counted("todo.e", [{"summary": now, "uid": "a"}]), ["Zwiebeln" if grown else now])

    def test_who_reads_the_list_meanwhile_sees_each_thing_once(self):
        todo = self.cut("add_item", 2, True, {})
        self.assertEqual(todo.names(), ["8 Eier", "1 Brot", "10 Eier", "1 Brot"])
        self.assertEqual(ha.counted("todo.e", todo.items), ["8 Eier", "1 Brot"])

    def test_much_later_an_entry_counts_like_any_other(self):
        todo = self.cut("add_item", 1, True, {})
        with mock.patch.object(ha.time, "time", return_value=ha.time.time() + ha.CUT_OFF_TIME + 60):
            self.assertEqual(ha.counted("todo.e", todo.items), ["8 Eier", "1 Brot", "10 Eier"])

    def test_a_full_disk(self):
        """Not to be noted before it starts: nothing is written. Not to be stored at the end: the list as it was."""
        real = db.run
        for n in (1, 2):
            db.reconnect(":memory:")
            todo, count = Todo(*OLD), []

            def run(sql, *a, n=n, count=count):
                count.append(sql)
                if len(count) == n:
                    raise sqlite3.OperationalError("database or disk is full")
                return real(sql, *a)
            with self.subTest(n=n):
                with mock.patch.object(db, "run", run), self.assertRaises(sqlite3.OperationalError):
                    self.fill(todo)
                self.assertEqual(todo.names(), OLD)
                self.assertEqual("add_item" in todo.count, n == 2)
                self.fill(todo)
                self.assertEqual(amounts(todo.names()), DONE)


class Einkaufsliste(Writing):
    """The Einkaufsliste integration: entries are put on and checked off by name."""
    def setUp(self):
        super().setUp()
        self.there = [{"name": "Brot", "quantity": "1"}]
        self.stop = self.down = None

    def call(self, _domain, name, data=None, answer=False):
        if self.down:
            raise ConnectionRefusedError
        if name == "add_item":
            number, thing = data["name"].split()
            self.there.append({"name": thing, "quantity": number})
            if self.stop:
                self.down = self.stop is ConnectionResetError
                raise self.stop
        elif name == "check_item":
            self.there = [x for x in self.there if x["name"].casefold() != data["name"].casefold()]
        return {"service_response": {"items": [dict(x) for x in self.there]}} if answer else None

    def fill(self, fill=True, meal=("Reis", "Eier")):
        def items(pending):
            res = amounts(pending)
            if fill:
                for thing in meal:
                    res[thing] = res.get(thing, 0) + 3
            return {"items": ["%d %s" % (n, thing) for thing, n in res.items()]}
        with mock.patch.object(ha, "call_service", self.call), shopping.deferred():
            ha.shopping_list_new(ha.EINKAUFSLISTE, items, fill=fill)

    def names(self):
        return ["%s %s" % (x["quantity"], x["name"]) for x in self.there]

    def test_cut_off_or_home_assistant_gone(self):
        for stop in (CutOff, ConnectionResetError):
            with self.subTest(stop=stop):
                db.reconnect(":memory:")
                self.there, self.stop = [{"name": "Brot", "quantity": "1"}], stop
                self.assertRaises(stop, self.fill)
                self.assertEqual(self.names(), ["1 Brot", "3 Reis"])
                self.stop = self.down = None
                self.fill(False)                         # sorting does not bring the meal: it stays
                self.assertEqual(self.names(), ["1 Brot", "3 Reis"])
                self.fill()
                self.assertEqual(self.names(), ["1 Brot", "3 Reis", "3 Eier"])
                self.assertFalse(ha._kept(ha.EINKAUFSLISTE, "list_left_over")["added"])

    def cut(self, fill=True):
        """The fill is cut off once “3 Reis” is on the list."""
        db.reconnect(":memory:")
        self.there, self.stop = [{"name": "Brot", "quantity": "1"}], CutOff
        self.assertRaises(CutOff, self.fill, fill)
        self.stop = None

    def test_amounts_that_cannot_be_compared_both_stay(self):
        """“500 g” is not replaced by “1 Tasse”, nor by less in two units; by more of the same it is (CodeRabbit)."""
        def call(domain, name, data=None, answer=False):
            if name != "add_item":
                return self.call(domain, name, data, answer)
            thing, colon, amount = data["name"].partition(": ")
            self.there.append({"name": thing, "quantity": amount} if colon else {"name": "Reis", "quantity": data["name"].removesuffix(" Reis")})
        for old, new, there in (("500 g", "Reis: 1 Tasse", True), ("500 g", "Reis: 200 g + 2 Tassen", True), ("", "500 g Reis", False),
                                ("500 g", "Reis: 600 g + 2 Tassen", False), ("500 g", "Reis: 600 g", False), ("3", "500 g Reis", True),
                                ("½ Tasse", "100 g Reis", True)):
            with self.subTest(old=old, new=new):
                self.cut()
                self.there[-1]["quantity"] = old
                ha._store_added(ha.EINKAUFSLISTE, ["Brot"], [(old + " Reis").strip()])
                self.write(new, call=call)
                self.assertEqual({"name": "Reis", "quantity": old} in self.there, there)
                self.assertEqual(len(self.there), 3 if there else 2)

    def test_cut_off_between_the_old_and_the_new_amount(self):
        """“3 Reis” is off, “6 Reis” never got there: the next fill puts it back, whatever its meals are (CodeRabbit)."""
        for meal, there in ((("Tee",), ["1 Brot", "3 Reis", "3 Tee"]), (("Reis",), ["1 Brot", "3 Reis"]), (("Reis", "Reis"), ["1 Brot", "6 Reis"])):
            for refused in (False, True):
                with self.subTest(meal=meal, refused=refused):
                    self.cut()

                    def call(domain, name, data=None, answer=False, refused=refused):
                        if name == "add_item":
                            raise ValueError if refused else CutOff
                        return self.call(domain, name, data, answer)
                    self.assertRaises(ValueError if refused else CutOff, self.write, "6 Reis", call=call)
                    self.assertEqual(self.names(), ["1 Brot"])              # (refused: neither the new one nor the old one back)
                    self.fill(False)
                    self.assertEqual(self.names(), ["1 Brot"])
                    self.fill(meal=meal)
                    self.assertEqual(self.names(), there)
                    self.fill(meal=())                                         # once only
                    self.assertEqual(self.names(), there)

    def test_put_back_once_however_late_and_beside_someones_own(self):
        """Put back, it is one to tick off; a day later it still comes back; someone's “10 Zwiebeln” is not its larger amount."""
        def cut():
            def call(domain, name, data=None, answer=False):
                if name == "add_item":
                    raise CutOff
                return self.call(domain, name, data, answer)
            self.assertRaises(CutOff, self.write, "6 Reis", call=call)
        self.cut()
        cut()
        with mock.patch.object(ha, "call_service", self.call), self.assertRaises(ValueError):
            ha.shopping_list_new(ha.EINKAUFSLISTE, mock.Mock(side_effect=ValueError), fill=True)
        self.assertEqual(self.names(), ["1 Brot", "3 Reis"])
        self.there.pop()
        self.write()
        self.assertEqual(self.names(), ["1 Brot"])
        self.cut()
        cut()
        self.there.append({"name": "Tee", "quantity": "4"})            # typed since: what an old note says is not known of it
        kept, counted = ha._kept(ha.EINKAUFSLISTE, "list_left_over"), []
        ha._store_added(ha.EINKAUFSLISTE, kept["names"], [*kept["added"], "4 Tee"], kept["back"])
        with mock.patch.object(ha.time, "time", return_value=ha.time.time() + 2 * ha.CUT_OFF_TIME), \
                mock.patch.object(ha, "call_service", self.call):
            ha.shopping_list_new(ha.EINKAUFSLISTE, lambda pending: counted.extend(pending) or {"items": pending}, fill=True)
        self.assertEqual((self.names(), counted), (["1 Brot", "4 Tee", "3 Reis"], ["1 Brot", "4 Tee"]))
        for name in ("Zwiebeln", "zwiebeln"):                  # (also written another way since, CodeRabbit)
            db.reconnect(":memory:")
            self.there = [{"name": name, "quantity": "10"}]
            ha._store_added(ha.EINKAUFSLISTE, ["Zwiebeln"], ["3 Zwiebel", "6 Zwiebel"], ["3 Zwiebel"])
            self.write()
            self.assertEqual(self.names(), ["10 " + name, "3 Zwiebel"])
        long = {"name": "Zwiebel (" + "x" * 500 + ")", "quantity": "9"}              # too long to be read: nobody's product
        self.there = [long]
        ha._store_added(ha.EINKAUFSLISTE, [], ["3 Zwiebel", "6 Zwiebel"], ["3 Zwiebel"])
        self.write()
        self.assertEqual(self.there, [long, {"name": "Zwiebel", "quantity": "3"}])

    def test_cut_off_once_the_new_amount_is_there(self):
        """Ticked off since, nothing comes back; cut off while the list is put back, the old amount does."""
        self.cut()

        def call(domain, name, data=None, answer=False):
            if name == "add_item" and data["name"] == "2 Tee":
                raise CutOff
            return self.call(domain, name, data, answer)
        self.assertRaises(CutOff, self.write, "6 Reis", "2 Tee", call=call)
        self.assertEqual(self.names(), ["1 Brot", "6 Reis"])
        self.there.pop()
        self.write()
        self.assertEqual(self.names(), ["1 Brot"])
        self.cut()

        def back(domain, name, data=None, answer=False):
            if name == "add_item" and data["name"] in ("2 Tee", "3 Reis"):
                raise ValueError if data["name"] == "2 Tee" else CutOff
            return self.call(domain, name, data, answer)
        self.assertRaises(CutOff, self.write, "6 Reis", "2 Tee", call=back)
        self.assertEqual(self.names(), ["1 Brot"])
        self.write()
        self.assertEqual(self.names(), ["1 Brot", "3 Reis"])

    def test_what_someone_typed_since_is_not_lost(self):
        """An entry of the same text may be someone's: other meals leave it, the same one does not put it on again."""
        for own in ({}, {"store": "Markt"}, {"note": "Bio"}):
            for meal, there in ((("Tee",), ["1 Brot", "3 Reis", "3 Tee"]), (("Reis",), ["1 Brot", "3 Reis"])):
                with self.subTest(own=own, meal=meal):
                    self.cut()
                    self.there[-1].update(own)
                    self.fill(meal=meal)
                    self.assertEqual([x for x in self.names() if x in there], there)
                    self.assertIn({"name": "Reis", "quantity": "3", **own}, self.there)

    def test_nor_by_a_larger_amount(self):
        """One with a store is someone's: it is not checked off for the larger amount."""
        for own, there in (({"store": "Markt"}, True), ({}, False)):
            self.cut()
            self.there[-1].update(own)
            self.fill(meal=("Reis", "Reis"))
            self.assertEqual({"name": "Reis", "quantity": "3", **own} in self.there, there)

    def test_changed_while_the_new_list_is_worked_out(self):
        """It was “3 Reis” when the list was read: changed since, it is someone's and stays."""
        reis = {"name": "Reis", "quantity": "3"}
        for change, there in ((lambda: self.there[-1].update(quantity="9"), ["1 Brot", "9 Reis"]),             # enough as it is
                              (lambda: self.there[-1].update(quantity="4"), ["1 Brot", "4 Reis", "6 Reis"]),
                              (lambda: self.there[-1].update(store="Markt"), ["1 Brot", "3 Reis", "6 Reis"]),
                              (lambda: self.there.append({**reis, "note": "Bio"}), ["1 Brot", "3 Reis", "3 Reis", "6 Reis"]),
                              (lambda: self.there.append({"name": "Reis", "quantity": "9", "for_whom": "Oma"}),
                               ["1 Brot", "3 Reis", "9 Reis", "6 Reis"]),                                          # not for the meals
                              (lambda: self.there.append({"name": "Reis", "quantity": "9"}), ["1 Brot", "3 Reis", "9 Reis", "6 Reis"]),
                              (lambda: self.there.pop(), ["1 Brot", "6 Reis"]),
                              (lambda: None, ["1 Brot", "6 Reis"])):
            self.cut()

            def items(pending, change=change):
                change()
                return {"items": [*pending, "6 Reis"]}
            with mock.patch.object(ha, "call_service", self.call):
                ha.shopping_list_new(ha.EINKAUFSLISTE, items, fill=True)
            self.assertEqual(self.names(), there)

    def test_changed_meanwhile_and_a_later_add_is_refused(self):
        self.cut()

        def call(domain, name, data=None, answer=False):
            if name == "add_item" and data["name"] == "2 Tee":
                raise ValueError
            return self.call(domain, name, data, answer)

        def items(pending):
            self.there[-1]["quantity"] = "4"
            return {"items": [*pending, "6 Reis", "2 Tee"]}
        with mock.patch.object(ha, "call_service", call), self.assertRaises(ValueError):
            ha.shopping_list_new(ha.EINKAUFSLISTE, items, fill=True)
        self.assertEqual(self.names(), ["1 Brot", "4 Reis", "6 Reis"])             # by its name both would go
        self.assertIn("6 Reis", ha._kept(ha.EINKAUFSLISTE, "list_left_over")["added"])         # noted for the next fill

    def test_a_thing_the_app_does_not_know_with_an_x(self):
        """“4x Salbeitee” is the app's “4 Salbeitee”: taken off again when the write fails, and not counted when it is cut off."""
        def writes_x(domain, name, data=None, answer=False):
            if name == "add_item" and data["name"] == "2 Salz" and refused:
                raise refused
            res = self.call(domain, name, data, answer)
            for x in self.there:
                x["quantity"] = x["quantity"].rstrip("x") + "x"
            return res
        for refused, there in ((ValueError(), ["1x Brot"]), (CutOff(), ["1x Brot", "4x Salbeitee"])):
            db.reconnect(":memory:")
            self.there = [{"name": "Brot", "quantity": "1x"}]
            with self.assertRaises(type(refused)):
                self.write("4 Salbeitee", "2 Salz", call=writes_x)
            self.assertEqual(self.names(), there)
            refused = None
            self.write("4 Salbeitee", "2 Salz", call=writes_x)
            self.assertEqual(self.names(), ["1x Brot", "4x Salbeitee", "2x Salz"])

    def test_the_new_amount_given_a_store_and_a_later_add_is_refused(self):
        """“6 Reis” took the place of “3 Reis”; given a store, a note or a person since, it is someone's and stays."""
        for own in ({"store": "Markt"}, {"note": "Bio"}, {"for_whom": "Oma"}):
            self.cut()

            def call(domain, name, data=None, answer=False, own=own):
                if name == "add_item" and data["name"] == "2 Tee":
                    self.there[-1].update(own)
                    raise ValueError
                return self.call(domain, name, data, answer)
            with self.assertRaises(ValueError):
                self.write("6 Reis", "2 Tee", call=call)
            self.assertEqual(self.there, [{"name": "Brot", "quantity": "1"}, {"name": "Reis", "quantity": "6", **own}])

    def test_someones_entry_of_the_same_text_beside_the_apps_own(self):
        """“3 Reis” for Oma, put on meanwhile, does not hide the app's own one: both stay, and the next fill knows which is whose."""
        for own in ({"store": "Markt"}, {"for_whom": "Oma"}):
            db.reconnect(":memory:")
            self.there = [{"name": "Brot", "quantity": "1"}]

            def call(domain, name, data=None, answer=False):
                if name == "add_item" and data["name"] == "2 Tee":
                    raise ValueError
                return self.call(domain, name, data, answer)

            def items(pending, own=own):
                self.there.append({"name": "Reis", "quantity": "3", **own})
                return {"items": [*pending, "3 Reis", "2 Tee"]}
            with mock.patch.object(ha, "call_service", call), self.assertRaises(ValueError):
                ha.shopping_list_new(ha.EINKAUFSLISTE, items, fill=True)
            self.assertEqual(self.names(), ["1 Brot", "3 Reis", "3 Reis"])
            counted = []
            with mock.patch.object(ha, "call_service", self.call):
                ha.shopping_list_new(ha.EINKAUFSLISTE, lambda pending, counted=counted: counted.extend(pending) or {"items": pending}, fill=True)
            self.assertEqual(counted, ["1 Brot", "3 Reis"])

    def test_someones_entry_in_another_spelling(self):
        """It is checked off by its name: “reis” of someone's would go, too."""
        self.cut()
        theirs = {"name": "reis", "quantity": "1", "store": "Markt"}
        self.there.append(theirs)
        self.write("6 Reis")
        self.assertIn(theirs, self.there)
        self.assertEqual(self.names(), ["1 Brot", "3 Reis", "1 reis", "6 Reis"])

    def test_renamed_meanwhile_it_covers_nothing(self):
        for text, there in (("2 Reis", "3 Reis"), ("3 Reis", "3 Reis"), ("9 Reis", "9 Reis")):
            for name, after in (("Tee", ["1 Brot", "3 Tee", text]), ("Reis", ["1 Brot", there])):        # (as it was: it covers what it did)
                self.cut()

                def items(pending, name=name, text=text):
                    self.there[-1]["name"] = name
                    return {"items": [*pending, text]}
                with mock.patch.object(ha, "call_service", self.call):
                    ha.shopping_list_new(ha.EINKAUFSLISTE, items, fill=True)
                self.assertEqual(self.names(), after)

    def test_the_list_cannot_be_looked_at_again(self):
        """Nothing is put on beside what may be the same, and the next try still knows what it is."""
        self.cut()
        reads = []

        def call(domain, name, data=None, answer=False):
            if name == "get_items":
                reads.append(name)
                if len(reads) == 2:
                    raise ValueError
            return self.call(domain, name, data, answer)
        with self.assertRaises(ValueError):
            self.write("6 Reis", call=call)
        self.assertEqual(self.names(), ["1 Brot", "3 Reis"])
        self.write("6 Reis")
        self.assertEqual(self.names(), ["1 Brot", "6 Reis"])

    def test_one_that_could_not_be_checked_off(self):
        """Put on, the next one refused, and so is checking it off: the next fill still knows it."""
        def refuse(domain, name, data=None, answer=False):
            if name == "check_item" or (name == "add_item" and data["name"] == "1 Tee"):
                raise ValueError
            return self.call(domain, name, data, answer)
        with self.assertRaises(ValueError):
            self.write("3 Reis", "1 Tee", call=refuse)
        self.write("6 Reis", "1 Tee")
        self.assertEqual(self.names(), ["1 Brot", "6 Reis", "1 Tee"])

    def test_another_amount_takes_its_place(self):
        self.cut()
        self.fill(meal=("Reis", "Reis"))
        self.assertEqual(self.names(), ["1 Brot", "6 Reis"])

    def test_the_integration_writes_an_x(self):
        """“3x Reis” is as much as “3 Reis”: only more takes its place."""
        for meal, there in ((("Reis",), ["1 Brot", "3x Reis"]), (("Reis", "Reis"), ["1 Brot", "6 Reis"])):
            self.cut()
            self.there[-1]["quantity"] = "3x"
            self.fill(meal=meal)
            self.assertEqual(self.names(), there)
        self.cut()
        self.there[-1]["quantity"] = "3x"
        self.write("2 Reis")
        self.assertEqual(self.names(), ["1 Brot", "3x Reis"])

    def test_its_new_amount_does_not_get_there(self):
        for checked in (True, False):
            self.cut()

            def call(domain, name, data=None, answer=False, checked=checked):
                if name == "add_item" and data["name"] == "6 Reis":
                    raise ValueError
                return self.call(domain, name, data, answer) if checked or name != "check_item" else None
            with mock.patch.object(ha, "call_service", call), self.assertRaises(ValueError):
                ha.shopping_list_new(ha.EINKAUFSLISTE, lambda pending: {"items": [*pending, "6 Reis"]}, fill=True)
            self.assertEqual(self.names(), ["1 Brot", "3 Reis"], checked)
            self.fill(meal=("Reis", "Reis"))             # still known to be of the fill that was cut off
            self.assertEqual(self.names(), ["1 Brot", "6 Reis"])

    def test_not_put_back_beside_itself_in_another_spelling(self):
        """Neither ticked off nor replaced, and someone writes it small meanwhile: it is there, once (CodeRabbit)."""
        self.cut()

        def call(domain, name, data=None, answer=False):
            if name == "check_item":
                self.there[-1]["name"] = "reis"
            elif name == "add_item" and data["name"] == "6 Reis":
                raise ValueError
            else:
                return self.call(domain, name, data, answer)
        with self.assertRaises(ValueError):
            self.write("6 Reis", call=call)
        self.assertEqual(self.names(), ["1 Brot", "3 reis"])

    def write(self, *new, call=None, fill=True):
        with mock.patch.object(ha, "call_service", call or self.call):
            ha.shopping_list_new(ha.EINKAUFSLISTE, lambda pending: {"items": [*pending, *new]}, fill=fill)

    def test_a_failure_after_its_new_amount(self):
        self.cut()

        def call(domain, name, data=None, answer=False):
            if name == "add_item" and data["name"] == "3 Eier":
                raise ValueError
            return self.call(domain, name, data, answer)
        with self.assertRaises(ValueError):
            self.write("6 Reis", "3 Eier", call=call)
        self.assertEqual(self.names(), ["1 Brot", "3 Reis"])
        self.write("6 Reis", "3 Eier")
        self.assertEqual(self.names(), ["1 Brot", "6 Reis", "3 Eier"])

    def test_the_fresh_things_in_between(self):
        self.cut()
        self.write("2 Salz", fill="fresh")
        self.write("6 Reis")
        self.assertEqual(self.names(), ["1 Brot", "2 Salz", "6 Reis"])

    def test_less_than_what_is_there_and_a_refusal(self):
        self.cut()
        self.write("2 Reis")
        self.assertEqual(self.names(), ["1 Brot", "3 Reis"])
        self.cut()

        def call(domain, name, data=None, answer=False):
            if name == "check_item":
                raise ValueError
            return self.call(domain, name, data, answer)
        self.write("6 Reis", call=call)
        self.assertEqual(self.names(), ["1 Brot", "3 Reis", "6 Reis"])

    def test_an_amount_in_two_units_is_more(self):
        self.there = [{"name": "Reis: 200 g"}]
        ha._store_added(ha.EINKAUFSLISTE, [], ["Reis: 200 g"])
        put_on = []

        def call(domain, name, data=None, answer=False):
            put_on.extend([data["name"]] if name == "add_item" else [])
            return None if name == "add_item" else self.call(domain, name, data, answer)
        self.write("Reis: 200 g + 2 Tassen", call=call)
        self.assertEqual((put_on, self.there), (["Reis: 200 g + 2 Tassen"], []))

    def test_one_entry_for_two_texts_of_the_note(self):
        there = [{"name": "Reis"}]
        self.assertEqual(ha._of_ours(there, [], ["3 Reis", "5 Reis"]), there)

    def test_the_list_cannot_be_made_up(self):
        self.cut()
        with mock.patch.object(ha, "call_service", self.call), self.assertRaises(ValueError):
            ha.shopping_list_new(ha.EINKAUFSLISTE, mock.Mock(side_effect=ValueError), fill=True)
        self.assertEqual(self.names(), ["1 Brot", "3 Reis"])

    def test_the_fresh_things_and_cut_off_twice(self):
        self.cut("fresh")
        self.stop = CutOff
        self.assertRaises(CutOff, self.fill, "fresh")
        self.assertEqual(self.names(), ["1 Brot", "3 Reis", "3 Eier"])
        self.stop = None
        self.fill("fresh")
        self.assertEqual(self.names(), ["1 Brot", "3 Reis", "3 Eier"])

    def test_much_later_it_is_an_entry_like_any_other(self):
        self.stop = CutOff
        self.assertRaises(CutOff, self.fill)
        self.stop = None
        with mock.patch.object(ha.time, "time", return_value=ha.time.time() + ha.CUT_OFF_TIME + 60):
            self.fill()
        self.assertEqual(self.names(), ["1 Brot", "3 Reis", "6 Reis", "3 Eier"])

    def test_a_failure_is_cleared_up_at_once(self):
        self.stop = ValueError
        self.assertRaises(ValueError, self.fill)
        self.assertEqual(self.names(), ["1 Brot"])
        self.assertFalse(ha._kept(ha.EINKAUFSLISTE, "list_left_over")["added"])


if __name__ == "__main__":
    import unittest
    unittest.main()
