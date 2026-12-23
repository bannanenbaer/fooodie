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
        for text in ("Ingwer (Bio)", "Ingwer: 200 g"):
            for n in (1, 3):
                self.assertEqual(self.change(Todo("Brot", "Ingwer"), lambda t, x=text: t.rename("Ingwer", x), n=n),
                                 sorted(["Brot", "Eier", text]))
            self.assertEqual(self.change(Todo("Brot", "Ingwer"), lambda t, x=text: t.rename("Ingwer", x, last=True)),
                             sorted(["Brot", "Eier", text]))

    def test_in_doubt_both_stay(self):
        # another product now: a dish of this very fill may need the first one
        self.assertEqual(self.change(Todo("Brot", "Ingwer"), lambda t: t.rename("Ingwer", "Zitronen")),
                         ["Brot", "Eier", "Ingwer", "Zitronen"])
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

    def test_renamed_and_ticked_off(self):
        def bought(text):
            def what(todo):
                todo.rename("Ingwer", text)
                todo.tick(text)
            return what
        self.assertEqual(self.change(Todo("Brot", "Ingwer"), bought("Ingwer (Bio)")), ["Brot", "Eier"])
        # another product by then: the ginger was not bought (CodeRabbit)
        self.assertEqual(self.change(Todo("Brot", "Ingwer"), bought("Zitronen")), ["Brot", "Eier", "Ingwer"])

    def test_one_more_put_on_meanwhile(self):
        # which of the three a tick or a new name means is not known (CodeRabbit)
        def more(todo):
            todo.items.append({"summary": "Ingwer", "uid": "theirs"})
        def ticked(todo):
            more(todo)
            todo.tick("Ingwer")
        def renamed(todo):
            more(todo)
            todo.rename("Ingwer", "Ingwer (Bio)")
        self.assertEqual(self.change(Todo("Brot", "Ingwer"), ticked), ["Brot", "Eier", "Ingwer", "Ingwer"])
        self.assertEqual(self.change(Todo("Brot", "Ingwer"), renamed), ["Brot", "Eier", "Ingwer", "Ingwer", "Ingwer (Bio)"])

    def test_the_renamed_one_is_deleted_before_the_other_is_gone(self):
        # the first removal does nothing, then the renamed one goes: the last ginger stays (CodeRabbit)
        def gone(todo):
            todo.items = [e for e in todo.items if e["summary"] != "Ingwer (Bio)"]
            return "ignore"
        todo = Todo("Brot", "Ingwer").on("add_item", 3, lambda t: t.rename("Ingwer", "Ingwer (Bio)")).on("remove_item", 1, gone)
        self.assertEqual(sorted(self.write(todo, ["Eier", "Ingwer", "Brot"], seconds=1)), ["Brot", "Eier", "Ingwer"])
        todo.rename("Ingwer", "Ingwer (Bio)")                                       # the one that stayed gets words now
        self.assertEqual(sorted(self.write(todo, ["Brot"])), ["Brot", "Ingwer (Bio)"])

    def test_another_one_is_changed_while_the_first_goes(self):
        # taking the second ginger off takes a while: what someone does to the bread in it counts as well
        def first(what):
            def change(todo):
                what(todo)
                return "ignore"
            return Todo("Brot", "Ingwer", "Salz").on("add_item", 3, lambda t: t.rename("Ingwer", "Ingwer (Bio)")).on("remove_item", 1, change)
        def deleted(todo):
            todo.items = [e for e in todo.items if e["uid"] != "new1"]
        for what, left in ((deleted, ["Brot"]), (lambda t: t.rename("Brot", "Kuchen", last=True), ["Brot", "Kuchen"]),
                           (lambda t: t.rename("Brot", "Kuchen"), ["Brot", "Kuchen"]),
                           (lambda t: t.rename("Brot", "Brot (Bio)"), ["Brot", "Brot (Bio)"])):
            todo = first(what)
            self.assertEqual(sorted(self.write(todo, ["Brot", "Eier", "Ingwer"], seconds=1)), sorted([*left, "Eier", "Ingwer (Bio)"]))
        # words given to it just then stay through the next fill as well (CodeRabbit)
        self.assertEqual(sorted(self.write(todo, ["Brot"])), ["Brot", "Brot (Bio)", "Ingwer (Bio)"])

    def test_renamed_while_the_other_one_is_ticked_off(self):
        # ticking the second ginger off takes a while: the bread renamed in it is someone's (CodeRabbit)
        for text in ("Brot (Bio)", "Kuchen"):
            todo = Todo("Brot", "Ingwer").on("add_item", 3, lambda t: t.tick("Ingwer")).on("update_item", 1, lambda t, x=text: t.rename("Brot", x))
            self.assertEqual(sorted(self.write(todo, ["Eier", "Ingwer", "Brot"])), sorted(["Brot", "Eier", text]))

    def test_changed_while_another_one_is_ticked_off(self):
        # both bought; while the second bread is ticked off, the second ginger becomes lemons: they stay (CodeRabbit)
        def bought(todo):
            todo.tick("Brot")
            todo.tick("Ingwer")
        def write(todo, **more):
            return self.write(todo.on("add_item", 3, bought), ["Eier", "Ingwer", "Brot"], **more)
        self.assertEqual(write(Todo("Brot", "Ingwer")), ["Eier"])
        todo = Todo("Brot", "Ingwer").on("update_item", 1, lambda t: t.rename("Ingwer", "Zitronen"))
        self.assertEqual(sorted(write(todo)), ["Eier", "Zitronen"])
        # not to be read in between: what is not certain stays open; refused: looked at again all the same
        def unreadable(todo):
            todo.on("get_items", todo.count["get_items"] + 1, "refuse")
        self.assertEqual(sorted(write(Todo("Brot", "Ingwer").on("update_item", 1, unreadable))), ["Eier", "Ingwer"])
        self.assertEqual(sorted(write(Todo("Brot", "Ingwer").on("update_item", 1, "refuse"))), ["Brot", "Eier"])

    def test_the_last_one_stays_while_another_one_is_ticked_off(self):
        # the old salt renamed, so the new one is to go; while the bread is ticked off, the renamed one goes as well
        def changed(todo):
            todo.rename("Salz", "Salz (grob)")
            todo.tick("Brot")
        def deleted(todo):
            todo.items = [e for e in todo.items if e["summary"] != "Salz (grob)"]
        for what, left in ((deleted, ["Eier", "Salz"]), (lambda t: t.rename("Salz (grob)", "Pfeffer"), ["Eier", "Pfeffer", "Salz"]),
                           ("", ["Eier", "Salz (grob)"])):
            todo = Todo("Salz", "Brot").on("add_item", 3, changed).on("update_item", 1, what)
            self.assertEqual(sorted(self.write(todo, ["Brot", "Salz", "Eier"])), left)

    def test_an_amount_changed_while_another_one_gets_its_text(self):
        # a list that adds up: the bread is changed by hand while the eggs get their new amount
        def edited(todo):
            next(e for e in todo.items if e["summary"].endswith("Brot"))["summary"] = "9 Brot"
        todo = Todo("3 Eier", "2 Brot", sums=True).on("update_item", 1, edited)
        self.assertEqual(self.write(todo, ["5 Eier", "3 Brot"]), ["5 Eier", "9 Brot"])
        todo = Todo("3 Eier", "2 Brot", sums=True).on("add_item", 4, "refuse").on("update_item", 1, edited)
        self.assertIn("9 Brot", self.write(todo, ["5 Eier", "3 Brot", "1 Salz"], RuntimeError))
        todo = Todo("8 Eier", "6 Brot").on("update_item", 1, edited)
        ha._remember_left("todo.e", {"old0": ["8 Eier", "5 Eier", False], "old1": ["6 Brot", "3 Brot", False]})
        with mock.patch.object(ha, "call_service", todo):
            ha.tidy("todo.e")
        self.assertEqual(todo.names(), ["5 Eier", "9 Brot"])

    def test_theirs_is_never_the_second_one(self):
        # a text put on twice: an entry someone made their own reads the same by now (CodeRabbit)
        mine = {"uid": "old", "summary": "Brot"}
        write = ha._Write("todo.e", [mine], [mine, {"uid": "own", "summary": "Ingwer"}])
        write.ours, write.twice = {"new"}, ["Ingwer"]
        self.assertEqual(write._doubles({"own": "Ingwer", "new": "Ingwer"}), {"new": "Ingwer"})
        write.holds = {"new": "Ingwer"}
        self.assertEqual(write._doubles({"own": "Ingwer", "new": "Ingwer"}), {})

    def test_changed_while_a_write_that_fails(self):
        # ticked off, the old one or the new one: it does not come back with the list as it was
        for uid in ("old1", "new2"):
            todo = Todo("Brot", "Ingwer").on("add_item", 3, lambda t, x=uid: t.tick("Ingwer", x)).on("add_item", 4, "refuse")
            self.assertEqual(self.write(todo, ["Eier", "Ingwer", "Brot", "Salz"], RuntimeError), ["Brot"])
        todo = Todo("Ingwer").on("add_item", 3, lambda t: t.tick("Ingwer") or "refuse")       # nothing else on it: not waited for
        self.assertEqual(self.write(todo, ["Eier", "Ingwer", "Salz"], RuntimeError), [])
        self.assertEqual(ha._left_over("todo.e"), {})
        def deleted(todo):
            todo.items = [e for e in todo.items if e["uid"] != "old1"]
        for what, left in ((deleted, ["Brot", "Ingwer"]), (lambda t: t.rename("Ingwer", "Ingwer (Bio)"), ["Brot", "Ingwer (Bio)"])):
            todo = Todo("Brot", "Ingwer").on("add_item", 3, what).on("add_item", 4, "refuse")
            self.assertEqual(sorted(self.write(todo, ["Eier", "Ingwer", "Brot", "Salz"], RuntimeError)), left)

    def test_nothing_goes_unseen(self):
        # not to be read before the removal: waited for, and without an answer both stay
        todo = Todo("Salz").on("get_items", 5, "refuse").on("get_items", 6, "empty")
        self.assertEqual(self.write(todo, ["Milch"], seconds=60), ["Milch"])
        todo = Todo("Salz").always("get_items", "refuse", 5)
        self.assertEqual(sorted(self.write(todo, ["Milch"])), ["Milch", "Salz"])
        self.assertNotIn("remove_item", todo.count)

    def test_the_list_does_not_answer(self):
        # looking at both fails, is empty, or the other one cannot be ticked off: twice rather than gone
        for what in ("refuse", "empty"):
            todo = Todo("Brot", "Ingwer").on("get_items", 6, what)
            self.assertEqual(self.change(todo, lambda t: t.tick("Ingwer")), ["Brot", "Eier", "Ingwer"])
        # only the ticked ones are shown: the rest is not loaded yet
        def half(todo):
            todo.half, todo.items = todo.items, []
        def whole(todo):
            todo.items = todo.half
        todo = Todo("Brot", "Ingwer").on("get_items", 6, half).on("get_items", 7, whole)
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

    def test_on_a_list_that_merges_same_names(self):
        todo = Todo("Brot", "Ingwer", merges=True)
        self.write(todo, ["Brot", "Ingwer"])
        todo.rename("Ingwer", "Ingwer (Bio)")
        # a new entry of that very text lands on theirs: it stays theirs, and through the fill after that (CodeRabbit)
        for new in (["Brot", "Ingwer (Bio)"], ["Brot"], ["Brot"]):
            self.assertEqual(sorted(self.write(todo, new)), ["Brot", "Ingwer (Bio)"])

    def test_on_a_list_that_adds_up(self):
        todo = Todo("3 Eier", "2 Brot", sums=True)
        for _fill in range(2):
            self.write(todo, ["3 Eier", "2 Brot"])
        todo.rename("3 Eier", "3 Eier (Bio)")
        self.assertEqual(sorted(self.write(todo, lambda pending: pending)), ["2 Brot", "3 Eier (Bio)"])

    def test_is_never_taken_for_an_entry_of_the_app(self):
        def kept():
            todo = Todo("Brot", "Ingwer")
            self.write(todo, ["Brot", "Ingwer"])
            todo.rename("Ingwer", "Ingwer TEST")
            return todo
        # the write fails: what it added goes again, not theirs
        self.assertEqual(sorted(self.write(kept().on("add_item", 4, "refuse"), ["Ingwer", "Eier"], RuntimeError)), ["Brot", "Ingwer TEST"])
        # the new entry is deleted meanwhile: the old one stays, theirs is not its twin
        def gone(todo):
            todo.items = [e for e in todo.items if e["uid"] != "new6"]
        for look in (4, 5, 6):                       # (6: when the old ones were asked to go, but have not gone yet)
            todo = kept()
            self.write(todo, ["Brot", "Ingwer: 20 g"])
            self.assertEqual(len(todo.items), 3)
            todo.on("get_items", todo.count["get_items"] + look, gone)
            if look == 6:
                todo.on("remove_item", todo.count["remove_item"] + 1, "ignore")
            self.assertIn("Ingwer: 20 g", self.write(todo, ["Brot", "Ingwer: 20 g"], seconds=1))

    def test_does_not_count_as_the_other_one(self):
        def kept():
            todo = Todo("Brot", "Ingwer")
            self.write(todo, ["Brot", "Ingwer"])
            todo.rename("Ingwer", "Ingwer (Bio)")
            self.write(todo, ["Brot", "Ingwer"])
            return todo
        def uid(todo):
            return next(e["uid"] for e in todo.items if e["summary"] == "Ingwer")
        # the app's own one is ticked off meanwhile: the new one as well
        todo = kept()
        todo.on("add_item", todo.count["add_item"] + 2, lambda t: t.tick("Ingwer", uid(t)))
        self.assertEqual(sorted(self.write(todo, ["Ingwer", "Brot"])), ["Brot", "Ingwer (Bio)"])
        # … or renamed, and deleted before the new one is gone: that one stays
        def gone(todo):
            todo.items = [e for e in todo.items if e["summary"] != "Ingwer (Frisch)"]
            return "ignore"
        todo = kept()
        todo.on("add_item", todo.count["add_item"] + 2, lambda t: t.rename("Ingwer", "Ingwer (Frisch)"))
        todo.on("remove_item", todo.count["remove_item"] + 1, gone)
        self.assertEqual(sorted(self.write(todo, ["Ingwer", "Brot"], seconds=1)), ["Brot", "Ingwer", "Ingwer (Bio)"])

    def test_what_could_not_be_taken_off_goes_later(self):
        # renamed while the list was written, and the other one could not be taken off: it goes with the next fill, or
        # the job that tidies up – the renamed one is the one that stays
        for tidy in (False, True):
            todo = Todo("Brot", "Ingwer").on("add_item", 2, lambda t: t.rename("Ingwer", "Ingwer (Bio)")).always("remove_item", "ignore")
            self.write(todo, ["Brot", "Ingwer"])
            self.assertEqual(sorted(todo.names()), ["Brot", "Brot", "Ingwer", "Ingwer (Bio)"])
            with mock.patch.object(ha, "call_service", todo):
                self.assertEqual(sorted(ha.counted("todo.e", todo.items)), ["Brot", "Ingwer (Bio)"])
                todo.wrong = {}
                if tidy:
                    ha.tidy("todo.e")
                    self.assertEqual(sorted(todo.names()), ["Brot", "Ingwer (Bio)"])
            self.assertEqual(sorted(self.write(todo, lambda pending: pending)), ["Brot", "Ingwer (Bio)"])

    def test_from_before_is_not_the_other_one_of_what_is_left_over(self):
        # theirs is there since an earlier fill, the app's is there twice (not to be taken off), and someone deletes the
        # new one: the old one is the last of the app's and stays
        for tidy in (False, True):
            todo = Todo("Brot", "Ingwer")
            self.write(todo, ["Brot", "Ingwer"])
            todo.rename("Ingwer", "Ingwer (Bio)")
            self.write(todo, ["Brot", "Ingwer"])
            todo.always("remove_item", "ignore")
            self.write(todo, ["Brot", "Ingwer"])
            self.assertEqual(sorted(todo.names()), ["Brot", "Brot", "Ingwer", "Ingwer", "Ingwer (Bio)"])
            todo.wrong = {}
            todo.items.remove([e for e in todo.items if e["summary"] == "Ingwer"][-1])
            with mock.patch.object(ha, "call_service", todo):
                self.assertEqual(sorted(ha.counted("todo.e", todo.items)), ["Brot", "Ingwer", "Ingwer (Bio)"])
                if tidy:
                    ha.tidy("todo.e")
            self.assertEqual(sorted(self.write(todo, lambda pending: pending)), ["Brot", "Ingwer", "Ingwer (Bio)"])

    def test_the_other_one_is_deleted_while_the_job_tidies_up(self):
        # it gives the eggs their amount back first; meanwhile someone deletes the bread that was to stay
        def gone(todo):
            todo.items = [e for e in todo.items if e["uid"] != "old2"]
        for theirs in ([], ["Brot (Bio)"]):
            todo = Todo("5 Eier", "Brot", "Brot", *theirs).on("update_item", 1, gone)
            ha._remember_left("todo.e", {"old0": ["5 Eier", "3 Eier", False], "old1": ["Brot", None, True]})
            ha._remember_written("todo.e", {"old3": "Brot"}, ["old3"])
            with mock.patch.object(ha, "call_service", todo):
                ha.tidy("todo.e")
            self.assertEqual(todo.names(), ["3 Eier", "Brot", *theirs])

    def test_one_that_turns_up_late_beside_theirs(self):
        unsure = [["Ingwer", False, {"a": "Ingwer (Bio)", "b": "Brot"}, 0, True]]
        for own, twin in ((["a"], False), ([], True)):
            self.assertEqual(ha._shown_late(unsure, [{"uid": "new", "summary": "Ingwer"}], True, own), {"new": ["Ingwer", None, twin]})

    def test_a_leftover_beside_theirs_is_not_forgotten(self):
        # no meal brings ginger any more, and it cannot be taken off: tried again until it is gone (CodeRabbit)
        todo = Todo("Brot", "Ingwer (Bio)", "Ingwer").always("remove_item", "ignore")
        ha._remember_left("todo.e", {"old2": ["Ingwer", None, False]})
        ha._remember_written("todo.e", {"old1": "Ingwer"}, ["old1"])
        with mock.patch.object(ha, "call_service", todo):
            ha.tidy("todo.e")
            self.assertEqual(list(ha._left_over("todo.e")), ["old2"])
            todo.wrong = {}
            ha.tidy("todo.e")
        self.assertEqual((todo.names(), ha._left_over("todo.e")), (["Brot", "Ingwer (Bio)"], {}))

    def test_taking_a_failed_write_back_beside_theirs(self):
        # the new ginger does not go at first, and someone deletes the old one: the new one is the last of the app's (CodeRabbit)
        def gone(todo):
            todo.items = [e for e in todo.items if e["uid"] != old]
            return "ignore"
        todo = Todo("Brot", "Ingwer")
        self.write(todo, ["Brot", "Ingwer"])
        todo.rename("Ingwer", "Ingwer (Bio)")
        self.write(todo, ["Brot", "Ingwer"])
        old = next(e["uid"] for e in todo.items if e["summary"] == "Ingwer")
        todo.on("add_item", todo.count["add_item"] + 2, "refuse").on("remove_item", todo.count["remove_item"] + 1, gone)
        self.assertEqual(sorted(self.write(todo, ["Ingwer", "Brot"], RuntimeError, seconds=1)), ["Brot", "Ingwer", "Ingwer (Bio)"])

    def test_which_change_is_read_as_usual(self):
        for was, now, own in (("Ingwer", "Ingwer (Bio)", True), ("Ingwer", "Ingwer TEST geändert", True),
                              ("2 Becher Sahne (je 200 g)", "3 Becher Sahne (je 200 g)", False), ("Milch: 1 l", "Milch: 2 Liter", False),
                              ("Ingwer", "Ingwer: 200 g", False), ("Ingwer", "Zitronen", False), ("Zwiebel", "2 Zwiebeln", False),
                              ("Milch", "Milch 3,5 %", True), ("Milch: 1,5 l", "1 ¹/₂ Liter Milch", False),
                              ("Milch: 1,5 l", "1 ¹/₂ Liter Milch (Bio)", True), ("Mehl: 500 g", "¹/₂ kg Mehl", False), ("Ingwer", "Ingwer", False),
                              (None, "Ingwer (Bio)", False)):
            self.assertEqual(ha._own_words(was, now), own, now)

    def test_what_the_app_remembers(self):
        self.write(Todo("Brot"), ["Brot"])
        self.assertEqual(ha._written("todo.e"), {"old0": "Brot", "new1": "Brot"})        # also the one that went
        self.assertEqual(ha._written("todo.other"), {})
        db.run("UPDATE remembered SET value='{' WHERE name='list_written'")
        self.assertEqual(ha._written("todo.e"), {})
        with mock.patch.object(db, "run", side_effect=db.sqlite3.OperationalError("full")):
            ha._remember_written("todo.e", {}, [])

