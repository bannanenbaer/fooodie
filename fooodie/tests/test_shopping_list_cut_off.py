# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Writing the shopping list is cut off – the app or Home Assistant restarts, the disk is full: whatever the moment, the next
write ends with the amounts one uninterrupted write gives. Nothing counts twice, nothing is lost."""
import contextlib
import sqlite3
from unittest import mock

import db
import ha
import plan
import shopping
from tests.test_shopping_list_write import Todo, Writing


class CutOff(BaseException):
    """The process is gone: nothing in the app catches it, no clean-up runs."""


OLD, MEAL = ["8 Eier", "1 Brot"], {"Eier": 2, "Reis": 3}
DONE = {"Eier": 10, "Brot": 1, "Reis": 3}


def amounts(texts):
    res: dict[str, int] = {}
    for t in texts:
        number, name = t.split()
        res[name] = res.get(name, 0) + int(number)
    return res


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
                        self.cut(*second, True, kind, todo=todo)
                        after = todo.names()
                        self.fill(todo)
                        self.assertEqual(amounts(todo.names()), DONE, (kind, first, second, tidy, between, after))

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
                ha.shopping_list_new("todo.e", lambda pending, c=counted: c.extend(pending) or {"items": pending})
            self.assertEqual(text not in counted, own, text)
            self.assertIn(text, todo.names())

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


if __name__ == "__main__":
    import unittest
    unittest.main()
