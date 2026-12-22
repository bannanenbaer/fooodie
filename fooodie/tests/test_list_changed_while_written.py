# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Someone changes the shopping list in the few seconds in which it is written (found on a real Home Assistant): every
entry is on it twice then. What they did to one of the two counts for both; in doubt both stay. And words someone gave an
entry of the app (“Ingwer (Bio)”) stay through every later fill."""
from unittest import mock

import db
import ha
from tests.test_shopping_list_write import Todo, Writing


class ChangedMeanwhile(Writing):
    def change(self, todo, what, new=("Eier", "Ingwer", "Brot"), n=3):
        """what(todo) just before the n-th entry goes on (3: the new “Ingwer” is on the list already)."""
        return sorted(self.write(todo.on("add_item", n, what), list(new)))

    def ticked(self, todo):
        return [e["summary"] for e in todo.done]

    def test_ticked_off(self):
        for n in (1, 2, 3):              # before the new one is there and after
            todo = Todo("Brot", "Ingwer")
            self.assertEqual(self.change(todo, lambda t: t.tick("Ingwer"), n=n), ["Brot", "Eier"])
            self.assertEqual(self.ticked(todo), ["Ingwer", "Ingwer"])
        todo = Todo("Brot", "Ingwer")                                               # the new one: the old one goes with it
        self.assertEqual(self.change(todo, lambda t: t.tick("Ingwer", "new2")), ["Brot", "Eier"])
        todo = Todo("Ingwer")                                                       # nothing else on the list
        self.assertEqual(self.write(todo.on("get_items", 4, lambda t: t.tick("Ingwer", "new1")), ["Ingwer"]), [])

    def test_renamed(self):
        for text in ("Ingwer (Bio)", "Ingwer: 200 g", "Zitronen"):
            for n in (1, 3):
                self.assertEqual(self.change(Todo("Brot", "Ingwer"), lambda t, x=text: t.rename("Ingwer", x), n=n),
                                 sorted(["Brot", "Eier", text]))
            self.assertEqual(self.change(Todo("Brot", "Ingwer"), lambda t, x=text: t.rename("Ingwer", x, last=True)),
                             sorted(["Brot", "Eier", text]))

    def test_in_doubt_both_stay(self):
        # the fill needs more than was ticked off or renamed
        new = ["Eier", "Ingwer: 20 g", "Brot"]
        self.assertEqual(self.change(Todo("Brot", "Ingwer"), lambda t: t.tick("Ingwer"), new), ["Brot", "Eier", "Ingwer: 20 g"])
        self.assertEqual(self.change(Todo("Brot", "Ingwer"), lambda t: t.rename("Ingwer", "Ingwer (Bio)"), new),
                         ["Brot", "Eier", "Ingwer (Bio)", "Ingwer: 20 g"])
        # one of two entries of the product: which one the new entry stands for is not known
        self.assertEqual(self.change(Todo("Ingwer", "Ingwer"), lambda t: t.tick("Ingwer")), ["Brot", "Eier", "Ingwer"])
        # both changed: both are someone's
        def both(todo):
            todo.rename("Ingwer", "Ingwer (Bio)")
            todo.rename("Ingwer", "Ingwer jung")
        self.assertEqual(self.change(Todo("Brot", "Ingwer"), both), ["Brot", "Eier", "Ingwer (Bio)", "Ingwer jung"])
        # deleted, not ticked off: the list may only not show it
        def gone(todo):
            todo.items = [e for e in todo.items if e["summary"] != "Ingwer"]
        self.assertEqual(self.change(Todo("Brot", "Ingwer"), gone, n=1), ["Brot", "Eier", "Ingwer"])

    def test_the_list_does_not_answer(self):
        # looking at both fails, is empty, or the other one cannot be ticked off: twice rather than gone
        for what in ("refuse", "empty"):
            todo = Todo("Brot", "Ingwer").on("get_items", 6, what)
            self.assertEqual(self.change(todo, lambda t: t.tick("Ingwer")), ["Brot", "Eier", "Ingwer"])
        todo = Todo("Brot", "Ingwer").always("update_item", "refuse")
        self.assertEqual(self.change(todo, lambda t: t.tick("Ingwer")), ["Brot", "Eier", "Ingwer"])


class OwnWords(Writing):
    def test_stay_through_every_fill(self):
        todo = Todo("Brot", "Ingwer")
        self.write(todo, ["Brot", "Ingwer"])
        todo.rename("Ingwer", "Ingwer (Bio)")
        seen = []
        def fill(pending):
            seen.append(pending)
            return [*pending, "Ingwer: 20 g"] if len(seen) == 1 else pending
        for fills in (True, False, True):
            self.assertEqual(sorted(self.write(todo, fill, fill=fills)), ["Brot", "Ingwer (Bio)", "Ingwer: 20 g"])
        self.assertEqual(seen, [["Brot"], ["Brot", "Ingwer: 20 g"], ["Brot", "Ingwer: 20 g"]])       # not added up
        todo.tick("Ingwer (Bio)")
        self.assertEqual(self.write(todo, fill), ["Brot", "Ingwer: 20 g"])

    def test_given_while_the_list_is_written(self):
        todo = Todo("Brot", "Ingwer").on("add_item", 1, lambda t: t.rename("Ingwer", "Ingwer (Bio)"))
        self.write(todo, ["Brot", "Ingwer"])
        self.assertEqual(sorted(self.write(todo, lambda pending: pending)), ["Brot", "Ingwer (Bio)"])
        self.assertEqual(sorted(self.write(todo, [])), ["Ingwer (Bio)"])

    def test_which_change_is_read_as_usual(self):
        for was, now, own in (("Ingwer", "Ingwer (Bio)", True), ("Ingwer", "Ingwer TEST geändert", True),
                              ("2 Becher Sahne (je 200 g)", "3 Becher Sahne (je 200 g)", False), ("Milch: 1 l", "Milch: 2 Liter", False),
                              ("Ingwer", "Ingwer: 200 g", False), ("Ingwer", "Zitronen", False), ("Zwiebel", "2 Zwiebeln", False), ("Ingwer", "Ingwer", False),
                              (None, "Ingwer (Bio)", False)):
            self.assertEqual(ha._own_words(was, now), own, now)

    def test_what_the_app_remembers(self):
        self.write(Todo("Brot"), ["Brot"])
        self.assertEqual(list(ha._written("todo.e").values()), ["Brot"])
        self.assertEqual(ha._written("todo.other"), {})
        db.run("UPDATE remembered SET value='{' WHERE name='list_written'")
        self.assertEqual(ha._written("todo.e"), {})
        with mock.patch.object(db, "run", side_effect=db.sqlite3.OperationalError("full")):
            ha._remember_written("todo.e", {})

