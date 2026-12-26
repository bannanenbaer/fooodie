# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Writing the shopping list to a To-do list of Home Assistant (external review Codex 2, Copilot on #202, a test on a
real Home Assistant): the new entries go on first, the old ones come off only once the list shows the new ones; what
counts is what the list shows, never the answer to a call. Whatever fails: never less on the list than before."""
import re
import unittest
from unittest import mock

import api
import assist
import db
import ha
import plan
import shopping


class Todo:
    """A To-do list as Home Assistant keeps it. on(service, n, what): the n-th call of a service goes wrong – "refuse"
    (error, nothing done), "late" (done, but an error), "ignore" (answered, nothing done: an unavailable list), or a
    function called before it. merges: an added entry goes into one of the same name (Bring!). sums: … into the one of
    the same product, the amounts added up (Mealie, “3 Eier”). own_names: the list stores names its own way."""
    def __init__(self, *entries, merges=False, sums=False, own_names=None):
        self.items = [{"summary": e, "uid": "old%d" % i} for i, e in enumerate(entries)]
        self.merges, self.sums, self.own_names = merges, sums, own_names or (lambda t: t)
        self.wrong, self.count, self.notes, self.done = {}, {}, {}, []

    def on(self, service, n, what):
        self.wrong[(service, n)] = what
        return self

    def always(self, service, what, start=1):
        for n in range(start, 60):
            self.on(service, n, what)
        return self

    def names(self):
        return [e["summary"] for e in self.items]

    def tick(self, text, uid=None):
        e = next(e for e in self.items if e["summary"] == text and uid in (None, e["uid"]))
        self.items.remove(e)
        self.done.append(dict(e, status="completed"))

    def rename(self, old, new, last=False):
        """last: the entry just added, not the old one."""
        next(e for e in (self.items[::-1] if last else self.items) if e["summary"] == old)["summary"] = new

    def __call__(self, domain, service, data=None, answer=False):
        n = self.count[service] = self.count.get(service, 0) + 1
        what = self.wrong.get((service, n), "")
        if callable(what):
            what = what(self) or ""
        if what == "refuse":
            raise RuntimeError("refused %s %d" % (service, n))
        if service == "get_items":
            more = self.done if "completed" in data["status"] else []
            return {"service_response": {} if what == "missing" else
                    {"todo.e": {"items": [] if what == "empty" else [dict(e) for e in self.items + more]}}}
        if what != "ignore":
            if service == "remove_item":
                gone = data["item"][:1] if what == "one" else data["item"]
                self.items = [e for e in self.items if e["uid"] not in gone]
            elif service == "update_item" and data.get("status") == "completed":
                self.tick(next(e["summary"] for e in self.items if e["uid"] == data["item"]), data["item"])
            elif service == "update_item":
                for e in self.items:
                    if e["uid"] == data["item"]:
                        e["summary"] = data["rename"]
            elif self.sums and (e := next((e for e in self.items if e["summary"].split()[-1] == data["item"].split()[-1]), None)):
                e["summary"] = "%d %s" % (int(e["summary"].split()[0]) + int(data["item"].split()[0]), e["summary"].split()[-1])
            else:
                name = self.own_names(data["item"])
                self.notes[name] = data.get("description")
                if not (self.merges and name in self.names()):
                    self.items.append({"summary": name, "uid": "new%d" % n})
        if what in ("late", "one"):
            raise TimeoutError("late %s %d" % (service, n))
        return None


class Writing(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        for p in (mock.patch("time.sleep"), mock.patch.object(ha, "state", return_value={}), mock.patch.object(ha, "LOOK_TIME", 0)):
            p.start()
            self.addCleanup(p.stop)

    def write(self, todo, new, fails=None, seconds=0, fill=True):
        """Write new (or what it makes of the open entries) onto todo -> the names on it afterwards. fails: the error
        expected."""
        def items(pending):
            return {"items": new(pending) if callable(new) else new}
        with mock.patch.object(ha, "call_service", todo), mock.patch.object(ha, "LOOK_TIME", seconds):
            if fails:
                with self.assertRaises(fails) as e:
                    ha.shopping_list_new("todo.e", items, fill=fill)
                self.error = e.exception
            else:
                ha.shopping_list_new("todo.e", items, fill=fill)
        return todo.names()


class Write(Writing):
    def test_the_new_list_in_its_order(self):
        self.assertEqual(self.write(Todo("Milch", "Brot"), ["Brot", "Milch", "Eier"]), ["Brot", "Milch", "Eier"])
        self.assertEqual(self.write(Todo("Milch", "Milch"), ["Milch"]), ["Milch"])                  # an old duplicate goes
        self.assertEqual(self.write(Todo("Milch"), []), [])
        todo = Todo()
        self.assertEqual(self.write(todo, ["Milch"]), ["Milch"])
        self.assertNotIn("remove_item", todo.count)                                              # nothing to take off

    def test_sorting_alone_changes_no_amount(self):
        # the automation that sorts after every entry typed by hand: run again and again, the same entries
        def only_sort(pending):
            return shopping.resort(pending)["items"]
        old = ["3 Kartoffeln", "Party:", "300 ml Sahne", "2 Äpfel (rote)", "300 ml Sahne", "10 g Pfeffer", "2 Kartoffeln", "Salz und Pfeffer"]
        with mock.patch.object(shopping.ai, "question_json", side_effect=RuntimeError("no AI")):
            todo = Todo(*old)
            first = self.write(todo, only_sort, fill=False)
            self.assertEqual(sorted(first), sorted(old))
            self.assertEqual(self.write(todo, only_sort, fill=False), first)
            for how in ({"merges": True}, {"sums": True}):
                todo = Todo("3 Kartoffeln", "2 Eier", **how)
                for _i in range(3):
                    self.assertEqual(sorted(self.write(todo, only_sort, fill=False)), ["2 Eier", "3 Kartoffeln"])

    def test_a_list_that_merges_same_names(self):
        self.assertEqual(sorted(self.write(Todo("Milch", "Brot", "Salz", merges=True), ["Brot", "Milch", "Eier"])),
                         ["Brot", "Eier", "Milch"])
        self.assertEqual(self.write(Todo("Milch", merges=True), ["Milch", "Milch"]), ["Milch"])

    def test_a_list_that_adds_the_amounts_up(self):
        # review: Mealie adds a new entry's amount to the one it has of that product – every fill failed and doubled it
        self.assertEqual(self.write(Todo("3 Eier", "2 Zwiebeln", sums=True), ["1 Brot", "3 Eier"]), ["3 Eier", "1 Brot"])
        self.assertEqual(self.write(Todo("3 Eier", sums=True), ["5 Eier"]), ["5 Eier"])
        # the write fails: the old entry has its old amount again
        todo = Todo("3 Eier", sums=True).on("add_item", 3, "refuse")
        self.assertEqual(self.write(todo, ["5 Eier", "1 Brot"], RuntimeError), ["3 Eier"])

    def test_a_sum_that_keeps_its_text(self):
        # Copilot: two sums, the first got its smaller text, then the list stopped following: the write failed and could
        # not put the amount back – 1 egg instead of 3. Now all is on the list first: it counts, the text comes later
        for what in ("ignore", "refuse"):
            todo = Todo("3 Eier", "4 Milch", sums=True).always("update_item", what, 2)
            names = self.write(todo, ["1 Eier", "2 Milch"])
            self.assertEqual((names[0], len(names)), ("1 Eier", 2))
            self.assertGreater(int(names[1].split()[0]), 4)
            with mock.patch.object(ha, "call_service", todo):
                self.assertEqual(ha.counted("todo.e", todo.items), ["1 Eier", "2 Milch"])          # what it stands for
                todo.wrong = {}
                ha.tidy("todo.e")
            self.assertEqual(todo.names(), ["1 Eier", "2 Milch"])
        # the list cannot be read any more after the new text: written, as far as known
        class Gone(Todo):
            def __call__(self, domain, service, data=None, answer=False):
                if service == "get_items" and self.count.get("update_item"):
                    raise TimeoutError("offline")
                return super().__call__(domain, service, data, answer)
        self.assertEqual(self.write(Gone("3 Eier", sums=True), ["1 Eier"]), ["1 Eier"])
        self.assertEqual(ha._left_over("todo.e"), {"old0": ["5 Eier", "1 Eier", False]})

    def test_products_alike_on_a_list_that_adds_up(self):
        # review: paired by their words afterwards, “Rote Zwiebeln” took the entry of “Zwiebeln” – every fill failed; an
        # entry that is only a unit or a number (“Becher”, “7”) was not recognised either
        class Counts(Todo):
            """Adding the same text again: “2 Zwiebeln” (Mealie)."""
            def __call__(self, domain, service, data=None, answer=False):
                if service == "add_item" and self.wrong.get((service, self.count.get(service, 0) + 1)) != "refuse":
                    for e in self.items:
                        count, name = re.fullmatch(r"(?:(\d+) )?(.+)", e["summary"]).groups()
                        if name == data["item"]:
                            e["summary"] = "%d %s" % (int(count or 1) + 1, name)
                            self.count[service] = self.count.get(service, 0) + 1
                            return None
                return super().__call__(domain, service, data, answer)
        old = ["Zwiebeln", "Rote Zwiebeln", "Weiße Zwiebeln", "Becher", "7"]
        self.assertEqual(self.write(Counts(*old), old[::-1]), old)
        self.assertEqual(self.write(Counts(*old).on("add_item", 1, "refuse"), [*old, "Tee"], RuntimeError), old)
        # edited by someone after the new amount went into it: the edit stays when the write fails
        def edited(todo):
            todo.items[0]["summary"] = "9 Eier (Bio)"
            return "refuse"
        self.assertEqual(self.write(Todo("3 Eier", sums=True).on("add_item", 3, edited), ["5 Eier", "1 Brot"], RuntimeError), ["9 Eier (Bio)"])
        # two new texts the list keeps as one: the sum of both stays
        self.assertEqual(self.write(Todo("1 Brot", sums=True), ["2 Eier", "3 Eier"]), ["5 Eier"])
        self.assertEqual(self.write(Todo("1 Eier", sums=True), ["2 Eier", "3 Eier"]), ["8 Eier"])      # rather more than less

    def test_an_edit_that_looks_like_a_sum(self):
        # Copilot on #202: the add got lost and someone changed the entry at that moment – renamed as if the list had added up
        def edited(todo):
            todo.items[0]["summary"] = "Milch: 3 l"
            return "ignore"
        todo = Todo("Milch: 1 l").on("add_item", 1, edited)
        self.assertEqual(self.write(todo, ["Milch: 2 l"]), ["Milch: 3 l", "Milch: 2 l"])
        todo = Todo("Milch: 1 l").on("add_item", 1, edited).on("add_item", 3, "refuse")
        self.assertEqual(self.write(todo, ["Milch: 2 l", "Brot"], RuntimeError), ["Milch: 3 l"])
        todo = Todo("Milch: 1 l").on("add_item", 1, edited).on("add_item", 2, "refuse")        # not to be told: nothing touched
        self.assertEqual(self.write(todo, ["Milch: 2 l"], plan.Unavailable), ["Milch: 3 l"])

    def test_someone_elses_entry_the_list_added_to(self):
        # … gets the text it had back when the write fails
        def partner(todo):
            todo.items.append({"summary": "4 Eier", "uid": "theirs"})
        new = ["1 Brot", "2 Eier", "1 Tee"]
        self.assertEqual(self.write(Todo("1 Salz", sums=True).on("add_item", 1, partner), new), ["6 Eier", "1 Brot", "1 Tee"])
        todo = Todo("1 Salz", sums=True).on("add_item", 1, partner).on("add_item", 4, "refuse")
        self.assertEqual(self.write(todo, new, RuntimeError), ["1 Salz", "4 Eier"])

    def test_entries_edited_while_the_write_fails(self):
        # Copilot on #202: one of the new entries renamed by someone, then an add refused – the edited entry was deleted
        def edited(todo):
            todo.items[-1]["summary"] = "Milch (laktosefrei)"
            return "refuse"
        self.assertEqual(self.write(Todo("Salz").on("add_item", 2, edited), ["Milch", "Brot"], RuntimeError), ["Salz", "Milch (laktosefrei)"])

    def test_an_old_entry_edited_between_two_tries_to_remove_it(self):
        # Copilot on #202: the first removal got lost, then renamed by someone – the second one deleted it
        def edited(todo):
            next(e for e in todo.items if e["uid"] == "old0")["summary"] = "Tee"
        todo = Todo("Salz", "Mehl").on("remove_item", 1, "ignore")
        todo.on("get_items", 4, edited)
        self.assertEqual(self.write(todo, ["Brot"], seconds=30), ["Tee", "Brot"])

    def test_an_empty_first_look(self):
        # Copilot on #202: only loading – the old entries then counted as the write's own, and came off when it failed
        todo = Todo("Milch: 1 l").on("get_items", 1, "empty").on("add_item", 1, "ignore").on("add_item", 2, "refuse")
        self.assertEqual(self.write(todo, ["Milch: 1 l", "Brot"], RuntimeError), ["Milch: 1 l"])
        todo = Todo("Milch").on("get_items", 1, "empty").on("get_items", 2, "empty")
        with mock.patch.object(ha, "state", return_value={"state": "1"}):       # Home Assistant counts an open entry
            self.assertEqual(self.write(todo, ["Brot"], plan.Unavailable), ["Milch"])
        self.assertNotIn("add_item", todo.count)

    def test_someone_elses_product_with_a_word_in_common(self):
        # Copilot on #202: “Salz und Pfeffer” was taken for the lost “2 Salz” – the old salt came off
        def partner(todo):
            todo.items.append({"summary": "Salz und Pfeffer", "uid": "theirs"})
            return "ignore"
        self.assertEqual(self.write(Todo("1 Salz").on("add_item", 1, partner), ["2 Salz"], plan.Unavailable), ["1 Salz", "Salz und Pfeffer"])

        def onions(todo):
            todo.items.append({"summary": "Zwiebeln", "uid": "theirs"})
            return "ignore"
        self.assertEqual(self.write(Todo("2 Rote Zwiebeln").on("add_item", 1, onions), ["4 Rote Zwiebeln"], plan.Unavailable),
                         ["2 Rote Zwiebeln", "Zwiebeln"])

    def test_a_list_with_its_own_spelling_that_adds_up(self):
        # review: Mealie reads amount, unit and food out of an entry and shows them its own way – healthy writes failed
        foods, units = {"zwiebel": "Zwiebel", "zwiebeln": "Zwiebel", "mehl": "Mehl", "milch": "Milch"}, {"g": "Gramm", "gramm": "Gramm", "l": "Liter"}

        class Mealie(Todo):
            def spelled(self, amount, unit, food):
                whole = {1.5: "1 ¹/₂", 1.1: "1 ¹/₁₀"}.get(amount) or "%d" % amount
                return " ".join(filter(None, (whole, unit, food + ("n" if food == "Zwiebel" and amount > 1 else ""))))

            def read(self, text):
                m = re.fullmatch(r"(1 ¹/₂|[\d,]+) (?:(\w+) )?(\w+)", text)
                if not m or m[3].lower() not in foods:
                    return None
                return float({"1 ¹/₂": "1.5"}.get(m[1]) or m[1].replace(",", ".")), units.get((m[2] or "").lower()), foods[m[3].lower()]

            def __call__(self, domain, service, data=None, answer=False):
                got = self.read((data or {}).get("rename") or str((data or {}).get("item")))
                if service == "update_item" and got:
                    data = {**data, "rename": self.spelled(*got)}
                if service == "add_item" and got:
                    for e in self.items:
                        there = self.read(e["summary"])
                        if there and there[1:] == got[1:]:
                            self.count[service] = self.count.get(service, 0) + 1
                            e["summary"] = self.spelled(there[0] + got[0], *got[1:])
                            return None
                    data = {**data, "item": self.spelled(*got)}
                return super().__call__(domain, service, data, answer)
        for old, new, after in ((["1 Zwiebel"], ["1 Zwiebel"], ["1 Zwiebel"]), (["1 Zwiebel"], ["3 Zwiebeln"], ["3 Zwiebeln"]),
                                (["500 Gramm Mehl"], ["500 g Mehl"], ["500 Gramm Mehl"]), ([], ["1,1 l Milch"], ["1 ¹/₁₀ Liter Milch"]),
                                ([], ["1,5 l Milch"], ["1 ¹/₂ Liter Milch"]),
                                (["1 ¹/₂ Liter Milch"], ["1,5 l Milch"], ["1 ¹/₂ Liter Milch"]),
                                (["4 Zwiebeln", "Tee"], ["500 g Mehl", "Tee", "1 Zwiebel"], ["1 Zwiebel", "500 Gramm Mehl", "Tee"])):
            self.assertEqual(self.write(Mealie(*old), new, seconds=30 if len(old) < 2 else 0), after, (old, new))
        # one new text lost: the entry keeps the sum for now
        todo = Mealie("900 Gramm Mehl", "2 Zwiebeln").on("update_item", 2, "ignore")
        self.assertEqual(self.write(todo, ["700 g Mehl", "1 Zwiebel"]), ["700 Gramm Mehl", "3 Zwiebeln"])
        self.assertEqual([x[1] for x in ha._left_over("todo.e").values()], ["1 Zwiebel"])

    def test_entries_that_read_the_same(self):
        for a, b, same in (("500 Gramm Mehl", "500 g Mehl", True), ("8 Salz und Pfeffer", "4 Salz und Pfeffer", False), ("Tee", "tee ", True),
                           ("3 Eier", "4 Eier", False), ("Bio Milch", "Milch", False)):
            self.assertEqual(ha._reads_same(a, b), same, (a, b))
        self.assertTrue(ha._alike("8 Öl", "Öl (8)"))                       # an amount in brackets is no one's note

    def test_ticked_off_while_the_list_adds_up(self):
        def ticked(todo):
            todo.items.pop(0)
        todo = Todo("3 Eier", "1 Brot", sums=True).on("get_items", 4, ticked)
        self.write(todo, ["3 Eier", "1 Brot"])
        self.assertEqual(todo.names(), ["1 Brot"])

    def test_a_list_that_shows_new_entries_late(self):
        # review: CalDAV and Habitica refresh in the background – the old “Milch” was taken for the new one and stayed
        class Late(Todo):
            def __call__(self, domain, service, data=None, answer=False):
                if service == "get_items":
                    self.looks = [*getattr(self, "looks", [])[-1:], [dict(e) for e in self.items]]
                    return {"service_response": {"todo.e": {"items": self.looks[0]}}}
                return super().__call__(domain, service, data, answer)
        clock = [0.0]

        def sleep(seconds):
            clock[0] += seconds
        with mock.patch("time.monotonic", lambda: clock[0]), mock.patch("time.sleep", sleep):
            self.assertEqual(self.write(Late("Milch"), ["Milch"], seconds=30), ["Milch"])
            self.assertEqual(self.write(Late("2 Eier", "Brot", "Milch"), ["Brot", "2 Eier", "Milch"], seconds=30), ["Brot", "2 Eier", "Milch"])
            clock[0] = 0
            self.assertEqual(self.write(Todo("Milch", merges=True), ["Milch"], seconds=30), ["Milch"])
            self.assertLess(clock[0], 10)                        # one that merges only takes a few seconds longer
            # someone's edit shown before our entry: put on a second time to see whether the list adds up – one goes again
            todo = Late("Milch: 1 l")
            real = todo.__call__

            def edited(domain, service, data=None, answer=False):
                if service == "add_item" and not todo.count.get("add_item"):
                    for e in [*todo.items, *(e for look in todo.looks for e in look)]:
                        e["summary"] = "Milch: 3 l"
                return real(domain, service, data, answer)
            self.assertEqual(self.write(mock.Mock(side_effect=edited, names=todo.names), ["Milch: 2 l"], seconds=30), ["Milch: 3 l", "Milch: 2 l"])

    def test_an_entry_gone_again_is_looked_for_once_more(self):
        # review: loading again just then (empty, or without it) – nothing old comes off for it
        gone = []

        def hides(todo):
            gone.append(todo.items.pop())

        def back(todo):
            todo.items.append(gone.pop())
        todo = Todo("Milch: 1 l", "Salz").on("get_items", 4, hides).on("get_items", 5, back)
        self.assertEqual(self.write(todo, ["Milch: 2 l", "Salz"], seconds=60), ["Milch: 2 l", "Salz"])
        todo = Todo("Salz").on("get_items", 3, "empty")
        self.assertEqual(self.write(todo, ["Milch"], seconds=60), ["Milch"])

    def test_someone_elses_similar_entry_shown_with_ours(self):
        # review: “Zwiebeln” added by someone, shown with the first look – taken for “Rote Zwiebeln”, which came off
        def partner(todo):
            todo.items.append({"summary": "Zwiebeln", "uid": "theirs"})
        todo = Todo("Rote Zwiebeln", "Brot", merges=True).on("add_item", 1, partner)
        self.assertEqual(self.write(todo, ["Rote Zwiebeln", "Brot", "Eier"]), ["Rote Zwiebeln", "Brot", "Zwiebeln", "Eier"])
        # there since an earlier look: not what a later text became – the sum “16 Salz” stayed on the list
        def salt(todo):
            todo.items.append({"summary": "Salz und Pfeffer", "uid": "theirs"})
        todo = Todo("9 Salz", "1 Brot", sums=True).on("add_item", 1, salt)
        self.assertEqual(sorted(self.write(todo, ["1 Brot", "7 Salz"])), ["1 Brot", "7 Salz", "Salz und Pfeffer"])

    def test_an_edit_while_an_entry_got_lost(self):
        # review: the edit of the old entry looked like the sum the list had made: overwritten, the write “done”
        def edited(todo):
            todo.items[0]["summary"] = "Milch: 3 l"
        todo = Todo("Milch: 1 l").on("add_item", 1, "ignore").on("get_items", 3, edited)
        self.assertEqual(self.write(todo, ["Milch: 2 l"], plan.Unavailable), ["Milch: 3 l"])
        # and someone's “Salz und Pfeffer” is not the salt that never arrived
        todo = Todo("Salz: 1 kg").on("add_item", 1, "ignore")
        todo.on("get_items", 3, lambda t: t.items.append({"summary": "Salz und Pfeffer", "uid": "theirs"}))
        self.assertEqual(self.write(todo, ["Salz: 2 kg"], plan.Unavailable), ["Salz: 1 kg", "Salz und Pfeffer"])

    def test_someone_elses_entry_does_not_stand_for_a_lost_one(self):
        # review: “Tee” added meanwhile counted as the milk that never arrived – and the old milk came off
        def tea(todo):
            todo.items.append({"summary": "Tee", "uid": "theirs"})
            return "ignore"
        todo = Todo("Milch: 1 l", "Salz").on("add_item", 1, tea)
        self.assertEqual(self.write(todo, ["Milch: 2 l", "Salz"], plan.Unavailable), ["Milch: 1 l", "Salz", "Tee"])

    def test_edited_by_someone_meanwhile(self):
        def edited(todo):
            todo.items[0]["summary"] = "Salz (grob)"
        self.assertEqual(self.write(Todo("Salz", "Brot").on("add_item", 1, edited), ["Eier"]), ["Salz (grob)", "Eier"])
        todo = Todo("Salz", "Brot").on("add_item", 1, edited).on("add_item", 2, "refuse")           # also when it fails
        self.assertEqual(self.write(todo, ["Eier", "Mehl"], RuntimeError), ["Salz (grob)", "Brot"])

    def test_lists_that_cannot_be_written_now(self):
        # not loaded yet (missing in the first answer); no removing at all: every write would only add
        self.assertEqual(self.write(Todo("Salz").on("get_items", 1, "missing"), ["Eier"], plan.Unavailable), ["Salz"])
        with mock.patch.object(ha, "state", return_value={"attributes": {"supported_features": 5}}):
            self.assertEqual(self.write(Todo("Salz"), ["Eier"], plan.Unavailable), ["Salz"])
            self.assertEqual(self.write(Todo(), ["Eier"]), ["Eier"])

    def test_a_list_that_stores_names_its_own_way(self):
        self.assertEqual(self.write(Todo("milch", own_names=str.lower), ["Milch", "Brot"]), ["milch", "brot"])
        self.assertEqual(self.write(Todo("Salz", own_names=lambda t: t.split(":")[0]), ["Milch: 1 l", "Brot"]), ["Milch", "Brot"])

    def test_an_add_that_fails_leaves_the_list_as_it_was(self):
        old = ("Milch: 1 l", "Batterien", "Kaffee")
        self.assertEqual(self.write(Todo(*old).on("add_item", 2, "refuse"), ["Milch: 2 l", "Brot", "Kaffee"], RuntimeError), list(old))
        self.assertIn("refused add_item 2", str(self.error))                                    # the reason is kept
        # one that arrived after all goes again (review: the next try added it a second time: 9 -> 18) …
        self.assertEqual(self.write(Todo(*old).on("add_item", 2, "late"), ["Milch: 2 l", "Brot"], TimeoutError), list(old))
        todo = Todo("3 Eier", "2 Milch", sums=True).on("add_item", 3, "late")
        self.assertEqual(self.write(todo, ["5 Eier", "4 Milch"], TimeoutError), ["3 Eier", "2 Milch"])
        todo = Todo(*old).on("add_item", 1, "late").on("get_items", 2, "refuse")          # only a moment later
        self.assertEqual(self.write(todo, ["Brot"], TimeoutError), list(old))
        # … a refused one of someone else's does not (Copilot)
        def partner(todo):
            todo.items.append({"summary": "Brot", "uid": "theirs"})
            return "refuse"
        self.assertEqual(self.write(Todo(*old).on("add_item", 2, partner), ["Milch: 2 l", "Brot"], RuntimeError), [*old, "Brot"])
        # the list gone by then: nothing more can be done – more on it, never less
        self.assertEqual(self.write(Todo(*old).on("add_item", 2, "refuse").on("get_items", 3, "refuse"), ["Tee", "Brot"], RuntimeError),
                         [*old, "Tee"])

    def test_an_add_answered_but_not_done(self):
        # an unavailable list answers “done”: nothing old may come off for an entry that never arrived (review)
        self.assertEqual(self.write(Todo("Milch: 1 l", "Salz").on("add_item", 1, "ignore"), ["Milch: 2 l", "Salz"], plan.Unavailable),
                         ["Milch: 1 l", "Salz"])
        # it turns up a little later: waited for
        self.assertEqual(self.write(Todo("Salz").on("get_items", 2, "empty").on("get_items", 3, "empty"), ["Milch"],
                                    seconds=60), ["Milch"])
        # not readable, or the list missing in the answer: nothing old comes off either
        for what in ("refuse", "missing"):
            self.assertEqual(self.write(Todo("Salz").on("get_items", 2, what).on("get_items", 3, what), ["Milch"],
                                        plan.Unavailable), ["Salz"])

    def test_a_removal_carried_out_late_is_done(self):
        # seen on a real Home Assistant: every entry stood there twice, the next try added the amounts up (8 -> 16)
        todo = Todo("8 Lachsfilets", "Kaffee").on("remove_item", 1, "late")
        self.assertEqual(self.write(todo, ["3 Eier", "8 Lachsfilets", "Kaffee"]), ["3 Eier", "8 Lachsfilets", "Kaffee"])
        self.assertEqual(todo.count["remove_item"], 1)

    def test_a_removal_answered_but_not_done_is_asked_again(self):
        for what in ("ignore", "refuse", "one"):
            with self.subTest(what):
                todo = Todo("Milch", "Salz").on("remove_item", 1, what)
                self.assertEqual(self.write(todo, ["Milch"], seconds=60), ["Milch"])
                self.assertEqual(todo.count["remove_item"], 2)

    def test_while_the_list_cannot_be_read_nothing_is_asked_again(self):
        # reads: 1 start, 2 after adding, 3 the new ones there, 4 both of a pair, 5 before the removal, 6 and 7 after it, 8 and 9 looking only
        todo = Todo("Salz").on("remove_item", 1, "ignore")
        todo.on("get_items", 6, "refuse").on("get_items", 7, "empty").on("get_items", 8, "missing")    # empty: not loaded yet
        self.assertEqual(self.write(todo, ["Milch"], seconds=60), ["Milch"])
        self.assertEqual((todo.count["remove_item"], todo.count["get_items"]), (2, 10))

    def test_the_last_one_is_never_taken_off(self):
        # Copilot: the old “Milch” did not go at first, someone deleted the new one of the two – the next try took the last
        def deleted(todo):
            todo.items = [e for e in todo.items if e["uid"] == "old0" or e["summary"] != "Milch"]
            return "ignore"
        self.assertEqual(self.write(Todo("Milch", "Salz").on("remove_item", 1, deleted), ["Milch", "Brot"], seconds=30), ["Milch", "Brot"])
        self.assertEqual(ha._left_over("todo.e"), {})                              # an entry like any other
        # deleted before anything was taken off: the same
        todo = Todo("Milch", "Salz").on("add_item", 2, lambda todo: deleted(todo) and None)
        self.assertEqual(sorted(self.write(todo, ["Milch", "Brot"], seconds=30)), ["Brot", "Milch"])
        # the same while undoing: our “Milch” stays when the old one is gone
        def old_deleted(todo):
            todo.items = [e for e in todo.items if e["uid"] != "old0"]
            return "ignore"
        todo = Todo("Milch", "Salz").on("add_item", 2, "refuse").on("remove_item", 1, old_deleted)
        self.assertEqual(self.write(todo, ["Milch", "Brot"], RuntimeError, seconds=30), ["Salz", "Milch"])

    def test_a_removal_that_keeps_failing_leaves_both(self):
        for what in ("refuse", "ignore", "one"):
            with self.subTest(what):
                db.reconnect(":memory:")
                todo = Todo("Brot", "Salz").always("remove_item", what)
                names = self.write(todo, ["Eier"])             # the new list is written: the app keeps its note of it
                self.assertEqual(names, ["Salz", "Eier"] if what == "one" else ["Brot", "Salz", "Eier"])
                todo.wrong.clear()
                self.assertEqual(self.write(todo, lambda pending: self.assertEqual(pending, ["Eier"]) or ["Eier"]), ["Eier"])
                self.assertEqual(ha._left_over("todo.e"), {})

    def tidy(self, todo):
        with mock.patch.object(ha, "call_service", todo):
            ha.tidy("todo.e")
        return todo.names()

    def test_what_could_not_be_taken_off_is_not_counted_again(self):
        # Copilot on #202: the old entries stayed next to the new ones, and the next try added them and the same meal up
        def left():
            db.reconnect(":memory:")
            todo = Todo("1 Milch", "3 Eier", "Salz").always("remove_item", "ignore")
            self.assertEqual(self.write(todo, ["1 Milch", "5 Eier"]), ["1 Milch", "3 Eier", "Salz", "1 Milch", "5 Eier"])
            todo.wrong.clear()
            return todo
        todo = left()
        self.assertEqual(self.write(todo, lambda pending: self.assertEqual(pending, ["1 Milch", "5 Eier"]) or pending), ["1 Milch", "5 Eier"])
        # the background job does it, too; not while the list cannot be read, and only what is still as it was left
        todo = left().on("get_items", 5, "refuse")
        todo.count["get_items"] = 4
        self.assertEqual(len(self.tidy(todo)), 5)
        self.assertEqual(self.tidy(todo), ["1 Milch", "5 Eier"])
        self.assertEqual(ha._left_over("todo.e"), {})
        calls = dict(todo.count)
        self.tidy(todo)
        self.assertEqual(todo.count, calls)                    # nothing left: Home Assistant is not asked
        # someone saw the milk twice and deleted the new one, and changed the old eggs: both are what is wanted now
        todo = left()
        todo.items = [e for e in todo.items if e["uid"] == "old0" or e["summary"] != "1 Milch"]
        todo.items[1]["summary"] = "4 Eier"
        self.assertEqual(self.tidy(todo), ["1 Milch", "4 Eier", "5 Eier"])
        # another list is filled by now, or the note is damaged: nothing is left over there
        left()
        self.assertEqual(ha._left_over("todo.other"), {})
        db.run("UPDATE remembered SET value='x' WHERE name='list_left_over:todo.e'")
        self.assertEqual(ha._left_over("todo.e"), {})

    def test_changed_while_an_amount_is_put_back(self):
        # CodeRabbit: read before the renames, taken off after them – an entry someone edited meanwhile went, too
        def edited(todo):
            todo.items[1]["summary"] = "Tee (grün)"
        for wrong, want in ((edited, ["3 Eier", "Tee (grün)"]), (None, ["3 Eier"])):
            todo = Todo("5 Eier", "Tee")
            ha._remember_left("todo.e", {"old0": ["5 Eier", "3 Eier", False], "old1": ["Tee", None, False]})
            if wrong:
                todo.on("update_item", 1, wrong)
            self.assertEqual(self.tidy(todo), want)
        # not to be read after the rename: nothing is taken off, and tried again next time
        todo = Todo("5 Eier", "Tee").on("get_items", 3, "refuse")
        ha._remember_left("todo.e", {"old0": ["5 Eier", "3 Eier", False], "old1": ["Tee", None, False]})
        self.assertEqual((self.tidy(todo), todo.count.get("remove_item")), (["3 Eier", "Tee"], None))
        self.assertEqual(self.tidy(todo), ["3 Eier"])

    def test_a_failed_write_that_could_not_be_undone(self):
        # its new entries stay: not counted by the next try, which adds the same meal again
        todo = Todo("1 Salz").on("add_item", 2, "refuse").always("remove_item", "ignore")
        self.assertEqual(self.write(todo, ["1 Salz", "2 Eier"], RuntimeError), ["1 Salz", "1 Salz"])
        todo.wrong.clear()
        self.assertEqual(self.write(todo, lambda pending: self.assertEqual(pending, ["1 Salz"]) or ["1 Salz", "2 Eier"]), ["1 Salz", "2 Eier"])
        # nor while Home Assistant does not answer at all
        todo = Todo("Salz").on("add_item", 2, "refuse")
        for n in range(3, 9):
            todo.on("get_items", n, "refuse")
        self.assertEqual(self.write(todo, ["Tee", "Brot"], RuntimeError), ["Salz", "Tee"])
        self.assertEqual(todo.count.get("remove_item"), None)
        todo.wrong.clear()
        self.assertEqual(self.tidy(todo), ["Salz"])
        # a list that adds up: the old amount counts, also when its entry could not get it back
        todo = Todo("3 Eier", sums=True).on("add_item", 3, "refuse").always("update_item", "ignore")
        self.assertEqual(self.write(todo, ["5 Eier", "1 Brot"], RuntimeError), ["13 Eier"])
        todo.wrong.clear()
        self.assertEqual(self.write(todo, lambda pending: self.assertEqual(pending, ["3 Eier"]) or ["8 Eier"]), ["8 Eier"])
        todo = Todo("3 Eier", sums=True).on("add_item", 3, "refuse").always("update_item", "ignore")
        self.write(todo, ["5 Eier", "1 Brot"], RuntimeError)
        todo.wrong.clear()
        self.assertEqual(self.tidy(todo), ["3 Eier"])
        self.tidy(todo)
        self.assertEqual(ha._left_over("todo.e"), {})

    def test_someone_elses_entry_of_the_same_text_stays(self):
        # review: seen before this write added that text, and taken off with the rest when the write failed
        def partner(todo):
            todo.items.append({"summary": "Brot", "uid": "theirs"})

        def lost(todo):
            raise TimeoutError
        for n, what, merges, error in ((2, lost, False, TimeoutError), (2, "late", True, TimeoutError), (3, "refuse", True, RuntimeError)):
            todo = Todo("Salz", merges=merges).on("add_item", 1, partner).on("add_item", n, what)
            self.assertEqual(self.write(todo, ["Tee", "Brot", "Mehl"], error), ["Salz", "Brot"], (n, what, merges))

    def test_two_failed_writes_keep_the_first_amount(self):
        def fails(todo, new):
            todo.wrong.clear()
            todo.count.clear()
            self.write(todo.on("add_item", 3, "refuse").always("update_item", "ignore"), new, RuntimeError)
        todo = Todo("3 Eier", sums=True)
        fails(todo, ["5 Eier", "1 Brot"])
        fails(todo, ["6 Eier", "1 Brot"])
        todo.wrong.clear()
        self.assertEqual(self.tidy(todo), ["3 Eier"])

    def test_who_reads_the_list_does_not_see_what_is_left_over(self):
        # review: the old entry went into the retailer's cart next to the new one
        todo = Todo("1 Milch", "Salz").always("remove_item", "ignore")
        self.write(todo, ["2 Milch"])
        with mock.patch.object(ha, "call_service", todo), mock.patch.object(api, "_items", return_value="todo.e"):
            self.assertEqual(api.open_shopping_list(), ["2 Milch"])
            self.assertEqual(api.open_shopping_entries(), [("2 milch", "2 Milch")])

    def test_a_list_emptied_meanwhile_leaves_nothing_over(self):
        todo = Todo("Salz").always("remove_item", "ignore")
        self.write(todo, ["Tee"])
        todo.items.clear()
        self.tidy(todo)                                            # empty – perhaps only loading
        self.assertTrue(ha._left_over("todo.e"))
        with mock.patch.object(ha, "state", return_value={"state": "0"}):
            self.tidy(todo)
        self.assertEqual(ha._left_over("todo.e"), {})

    def test_the_job_that_tidies_up(self):
        with mock.patch.object(ha, "tidy") as tidy, mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(shopping.runtime, "get", side_effect=lambda name, *d: "todo.e" if name == "FOOODIE_LIST" else ""):
            shopping.tidy()
            with shopping.FILL_LOCK:             # the list is being written right now
                shopping.tidy()
        tidy.assert_called_once_with("todo.e")
        with mock.patch.object(ha, "tidy") as tidy, mock.patch.object(ha, "available", return_value=False):
            shopping.tidy()
        tidy.assert_not_called()

    def test_amounts_set_by_someone_on_a_list_that_adds_up(self):
        # Copilot on #202: once a list was known to add up, any change counted as this write's – 9 Milch became 2
        def edited(amount, what="ignore"):
            def edit(todo):
                todo.items[1]["summary"] = "%d Milch" % amount
                return what
            return edit
        new = ["3 Eier", "2 Milch"]
        for amount in (9, 1):
            todo = Todo("3 Eier", "4 Milch", sums=True).on("add_item", 3, edited(amount))
            self.assertEqual(self.write(todo, new), ["3 Eier", "%d Milch" % amount])
        todo = Todo("3 Eier", "1 Milch", sums=True).on("add_item", 3, edited(9)).on("add_item", 5, "refuse")
        self.assertEqual(self.write(todo, [*new, "1 Brot"], RuntimeError), ["3 Eier", "9 Milch"])
        # not to be told (the second add is refused, too): nothing is renamed
        todo = Todo("3 Eier", "1 Milch", sums=True).on("add_item", 3, edited(9)).on("add_item", 4, "refuse")
        self.assertEqual(self.write(todo, new, plan.Unavailable), ["3 Eier", "9 Milch"])

    def test_an_amount_set_before_its_own_add_on_a_list_that_adds_up(self):
        def edited(todo):
            todo.items[1]["summary"] = "5 Brot"
        for new, there in (("1 Brot", "5 Brot"), ("3 Brot", "8 Brot")):             # (the meals add to it: more, never less)
            for fill in (True, False):
                todo = Todo("8 Eier", "1 Brot", sums=True).on("add_item", 2, edited)
                self.assertEqual(self.write(todo, ["8 Eier", new], fill=fill), ["8 Eier", there])

        def between(todo):                       # between the look at the first add and the second one
            todo.items[0]["summary"] = "20 Milch"
            return "ignore"
        todo = Todo("1 Milch", sums=True).on("add_item", 1, lambda t: t.items[0].update(summary="4 Milch")).on("add_item", 2, between)
        self.assertEqual(self.write(todo, ["1 Milch"]), ["20 Milch"])

    def test_what_an_entry_grew_by(self):
        for old, text, now, same in (("500 g Mehl", "1 kg Mehl", "1 ¹/₂ Kilogramm Mehl", True), ("½ l Milch", "1 l Milch", "1½ Liter Milch", True),
                                     ("1 Milch", "2 Milch", "9 Milch", False), ("Tee", "Tee", "2 Tee", False), ("1 l Milch", "2 Milch", "3 l Milch", False)):
            self.assertEqual(ha._grew_by(old, text, now), same, (old, text, now))
        self.assertEqual([ha._amount(t) for t in ("Tee", "7", "2 7", "3 Salz und Pfeffer", "2,5 Salz und Pfeffer")], [1, 1, 2, 3, 2.5])

    def test_what_others_do_meanwhile(self):
        def bought(todo):
            todo.items = [e for e in todo.items if e["summary"] != "Brot"]

        def added(todo):
            todo.items.append({"summary": "Tee", "uid": "theirs"})
        # ticked off meanwhile: not put back, not asked for; added meanwhile: stays – also when the write fails
        self.assertEqual(self.write(Todo("Brot", "Salz").on("add_item", 1, bought), ["Eier"]), ["Eier"])
        self.assertEqual(self.write(Todo("Brot", "Salz").on("add_item", 1, added), ["Eier"]), ["Tee", "Eier"])
        todo = Todo("Brot", "Salz").on("add_item", 1, bought).on("add_item", 2, "refuse")
        self.assertEqual(self.write(todo, ["Eier", "Mehl"], RuntimeError), ["Salz"])
        todo = Todo("Brot").on("add_item", 1, added).on("add_item", 2, "refuse")
        self.assertEqual(self.write(todo, ["Eier", "Mehl"], RuntimeError), ["Brot", "Tee"])

    def test_said_by_voice(self):
        # review: Unavailable reached the voice answer uncaught – nothing was said
        with mock.patch("assist.shopping", side_effect=plan.Unavailable("gleich noch einmal")):
            self.assertEqual(assist.answer({"intent": "shopping"}, None, speaker=("household", None)), {"answer": "gleich noch einmal"})

    def test_notes_and_reports(self):
        todo, reported = Todo("Batterien"), []
        todo.items[0]["description"] = "Rauchmelder"
        with mock.patch.object(ha, "call_service", todo), \
                mock.patch.object(ha, "state", return_value={"attributes": {"supported_features": 15 | 64}}):
            ha.shopping_list_new("todo.e", lambda p: {"items": [*p, "Milch"], "descriptions": {"Milch": "Pfannkuchen"}},
                                 written=lambda t: reported.append((t, t in todo.names())))
        self.assertEqual(todo.notes, {"Batterien": "Rauchmelder", "Milch": "Pfannkuchen"})
        self.assertEqual(reported, [("Batterien", True), ("Milch", True)])                       # once it is on the list

    def test_a_small_amount_on_a_large_one(self):
        # Copilot: measured by the total, 995 g after 1000 g passed as “2 g more” – someone's edit was overwritten
        self.assertFalse(ha._grew_by("1000 g Mehl", "2 g Mehl", "995 g Mehl"))
        self.assertFalse(ha._grew_by("1000 g Mehl", "2 g Mehl", "1009 g Mehl"))
        self.assertTrue(ha._grew_by("1000 g Mehl", "2 g Mehl", "1002 g Mehl"))
        def edited(todo):
            next(e for e in todo.items if "Mehl" in e["summary"])["summary"] = "995 Mehl"
            return "ignore"
        todo = Todo("3 Eier", "1000 Mehl", sums=True).on("add_item", 3, edited)
        self.assertEqual(self.write(todo, ["1 Eier", "2 Mehl"]), ["1 Eier", "995 Mehl"])

    def test_someone_elses_amount_is_not_ours(self):
        # Copilot: the add of “2 Eier” got lost while someone wrote “9 Eier” – taken for ours, and deleted afterwards
        def nine(todo):
            todo.items.append({"summary": "9 Eier", "uid": "theirs"})
            return "ignore"
        todo = Todo("Salz").on("add_item", 1, nine).on("add_item", 2, "refuse")
        self.assertEqual(self.write(todo, ["2 Eier", "Brot"], RuntimeError), ["Salz", "9 Eier"])

    def test_an_empty_look_while_undoing(self):
        # Copilot: the removal got lost, then the list came empty for a moment – the eggs were forgotten, and counted again
        class Empty(Todo):
            def __call__(self, domain, service, data=None, answer=False):
                if service == "get_items" and self.count.get("remove_item"):
                    return {"service_response": {"todo.e": {"items": []}}}
                return super().__call__(domain, service, data, answer)
        todo = Empty("Salz").on("add_item", 2, "refuse").always("remove_item", "ignore")
        self.assertEqual(self.write(todo, ["2 Eier", "Brot"], RuntimeError), ["Salz", "2 Eier"])
        self.assertEqual([x[0] for x in ha._left_over("todo.e").values()], ["2 Eier"])
        # already the first look of undoing: known from the look before
        db.reconnect(":memory:")
        def empty(todo):
            todo.always("get_items", "empty", todo.count["get_items"] + 1)
            return "refuse"
        todo = Todo("Salz").on("add_item", 2, empty)
        self.assertEqual(self.write(todo, ["2 Eier", "Brot"], RuntimeError), ["Salz", "2 Eier"])
        self.assertEqual([x[0] for x in ha._left_over("todo.e").values()], ["2 Eier"])

    def late(self, todo, entry, new):
        """A write whose add gets no answer and turns up only after it was undone, then the next one -> what that counted."""
        def lost(todo):
            todo.wrong[("add_item", todo.count["add_item"])] = ""
            raise TimeoutError("no answer")
        self.write(todo.on("add_item", todo.count.get("add_item", 0) + 1, lost), new, TimeoutError)
        entry(todo)
        counted = []
        self.write(todo, lambda pending: counted.extend(pending) or [*pending, *new])
        return counted

    def test_an_add_that_turns_up_after_it_was_undone(self):
        # Copilot: a call that got no answer went on in Home Assistant – the next try took its entry for one of the list
        def turns_up(todo):
            todo.items.append({"summary": "2 Eier", "uid": "late"})
        todo = Todo("Salz")
        self.assertEqual(self.late(todo, turns_up, ["2 Eier"]), ["Salz"])
        self.assertEqual(todo.names(), ["Salz", "2 Eier"])
        # the job that tidies up leaves it alone: perhaps someone wrote it by hand after the failure
        todo = Todo("Salz")
        def tidied(todo):
            turns_up(todo)
            with mock.patch.object(ha, "call_service", todo):
                ha.tidy("todo.e")
            self.assertEqual(todo.names(), ["Salz", "2 Eier"])
        self.assertEqual(self.late(todo, tidied, ["2 Eier"]), ["Salz"])
        # an entry of that text that was there before counts; so does one after an hour
        todo = Todo("2 Eier")
        self.assertEqual(self.late(todo, lambda todo: None, ["2 Eier"]), ["2 Eier"])
        def much_later(todo):
            turns_up(todo)
            db.run("UPDATE remembered SET value=replace(value, ?, ?) WHERE name='list_left_over:todo.e'",
                   str(ha._unsure("todo.e")[0][3]), "1")
        self.assertEqual(self.late(Todo("Salz"), much_later, ["2 Eier"]), ["Salz", "2 Eier"])

    def test_written_by_hand_after_a_failure(self):
        # review: “Brot” failed, so someone wrote it down – sorting the list, a fill of other meals or a second failure and
        # the job that tidies up took it for the lost one, and it was gone
        def failed():
            db.reconnect(":memory:")
            todo = Todo("Salz").on("add_item", 1, "ignore").on("add_item", 2, "refuse")
            self.write(todo, ["Brot", "Eier"], RuntimeError)
            todo.items.append({"summary": "Brot", "uid": "hand"})
            return todo
        self.assertEqual(self.write(failed(), lambda pending: pending, fill=False), ["Salz", "Brot"])
        self.assertEqual(self.write(failed(), lambda pending: [*pending, "Tee"]), ["Salz", "Tee", "Brot"])
        todo = failed()
        self.write(todo.on("add_item", 3, "refuse"), ["Brot", "Eier"], RuntimeError)
        with mock.patch.object(ha, "call_service", todo):
            ha.tidy("todo.e")
        self.assertEqual(todo.names(), ["Salz", "Brot"])

    def test_an_amount_added_after_it_was_undone(self):
        # … and on a list that adds up, into the old entry
        todo = Todo("4 Milch", "3 Eier", sums=True)
        def lost(todo):
            raise TimeoutError("no answer")
        self.write(todo.on("add_item", 3, lost), ["5 Milch", "2 Eier"], TimeoutError)
        self.assertEqual(sorted(todo.names()), ["3 Eier", "4 Milch"])
        next(e for e in todo.items if "Eier" in e["summary"])["summary"] = "5 Eier"
        counted = []
        self.write(todo, lambda pending: counted.extend(pending) or ["4 Milch", "5 Eier"])           # (the same meals)
        self.assertEqual(sorted(counted), ["3 Eier", "4 Milch"])
        self.assertEqual(sorted(todo.names()), ["4 Milch", "5 Eier"])
        # meals without eggs: the 5 stay – someone may have set them
        db.reconnect(":memory:")
        todo = Todo("4 Milch", "3 Eier", sums=True).on("add_item", 3, lost)
        self.write(todo, ["5 Milch", "2 Eier"], TimeoutError)
        next(e for e in todo.items if "Eier" in e["summary"])["summary"] = "5 Eier"
        self.write(todo, lambda pending: [*pending, "2 Brot"])
        self.assertEqual(sorted(todo.names()), ["2 Brot", "4 Milch", "5 Eier"])

    def test_a_note_or_another_unit_is_someone_elses(self):
        # Copilot: “2 Eier (Bio)” was taken for the lost “2 Eier”, “2 TL” for the lost “2 EL” – and taken off
        todo = Todo("Salz").on("add_item", 1, "ignore").on("add_item", 2, "refuse")
        self.write(todo, ["2 Eier", "Brot"], RuntimeError)
        todo.items.append({"summary": "2 Eier (Bio)", "uid": "hand"})
        counted = []
        self.write(todo, lambda pending: counted.extend(pending) or pending)
        self.assertEqual((counted, todo.names()), (["Salz"], ["2 Eier (Bio)", "Salz"]))      # (stays as it is)
        todo = Todo("Salz").on("add_item", 1, "ignore").on("add_item", 2, "refuse")
        todo.on("get_items", 2, lambda t: t.items.append({"summary": "2 TL Cranberrys", "uid": "hand"}))
        self.write(todo, ["Cranberrys: 2 EL", "Brot"], RuntimeError)
        self.assertEqual(todo.names(), ["Salz", "2 TL Cranberrys"])
        # a note of another kind than ours, too
        self.assertFalse(ha._alike("2 Dosen Tomaten (je 400 g)", "2 Dosen Tomaten (Bio)"))
        self.assertTrue(ha._alike("2 Dosen Tomaten (je 400 g)", "2 Dosen Tomaten"))
        self.assertFalse(ha._shown_late([["2 Eier (Größe M)", False, {}, 0, True]], [{"uid": "a", "summary": "2 Eier (Bio)"}], True))
        self.assertFalse(ha._same_amount("2 Dosen Tomaten", "2 Tomaten"))
        self.assertTrue(ha._same_amount("500 g flour", "500 grams flour"))              # a unit the app does not know

    def test_the_new_text_set_by_someone_before_it_is_ours_to_set(self):
        # Copilot: 3 eggs, 5 wanted, the list says 13 – someone makes it 5, then the write fails: theirs, not 3 again
        for text in ("5 Eier", "5 Eier (Bio)"):
            def someone(todo, text=text):
                todo.items[0]["summary"] = text
                return "refuse"
            self.assertEqual(self.write(Todo("3 Eier", sums=True).on("add_item", 3, someone), ["5 Eier", "1 Brot"], RuntimeError), [text])

    def test_fresh_things_that_turn_up_late(self):
        # Copilot: tried again by the job, they were added to what had turned up meanwhile: 4 eggs instead of 2
        def tried(first):
            db.reconnect(":memory:")
            todo = Todo("Salz").on("add_item", 1, "ignore").on("add_item", 2, "refuse")
            self.write(todo, ["Salz", "2 Eier"], RuntimeError, fill=first)
            unsure = ha._unsure("todo.e")
            self.assertEqual([x[4] for x in unsure], [first])
            unsure[0][0] = "2 Eier"
            ha._remember_left("todo.e", {}, unsure)
            todo.items.append({"summary": "2 Eier", "uid": "late"})
            counted = []
            self.write(todo, lambda pending: counted.extend(pending) or [*pending, "2 Eier"], fill="fresh")
            return counted
        self.assertEqual(tried("fresh"), ["Salz"])
        # what a fill of the meals left out is not brought by them: it stays
        self.assertEqual(tried(True), ["Salz", "2 Eier"])

    def test_two_that_turn_up(self):
        known, now = {"a": "Salz"}, [{"uid": u, "summary": "2 Eier"} for u in ("b", "c", "d")]
        unsure = [["2 Eier", False, known, 0, True], ["2 Eier", False, known, 0, True]]
        self.assertEqual(sorted(ha._shown_late(unsure, now, True)), ["b", "c"])
        self.assertEqual(ha._shown_late(unsure, [{"uid": "a", "summary": "Salz"}], True), {})


if __name__ == "__main__":
    unittest.main()
