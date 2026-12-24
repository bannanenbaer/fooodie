# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""External review (Codex, 21.12.2026, finding 3): making the list remembers the dishes as taken over and the run-out
things as bought only once Home Assistant has the whole list. A write failing on the way leaves all of it undone, so the
next try puts the same things on the list – nothing is lost, nothing comes twice (the list is put back as it was)."""
import datetime as dt
import os
from unittest import mock

import api
import bought
import db
import ha
import plan
import shopping
from tests.test_bought import B, Base, recipe

TODAY = dt.date(2026, 12, 21)


def notes_left():
    return bool(shopping._unstored) or os.path.exists(shopping._notes_file())


class TakenOverOnlyOnceWritten(Base):
    def setUp(self):
        super().setUp()
        today = mock.patch.object(plan, "today", return_value=TODAY)
        today.start()
        self.addCleanup(today.stop)
        self.curry = recipe("Curry", ["1 Zucchini", "200 g Reis"])
        plan.suggest((TODAY + dt.timedelta(days=1)).isoformat(), self.curry, B)
        db.run("INSERT INTO pantry (name, staple, used_up) VALUES ('milch', NULL, 1)")    # marked “run out”
        self.addCleanup(shopping._unstored.clear)

    def fill(self, write, new=False):
        with mock.patch.object(ha, "available", return_value=True), \
                mock.patch.object(api, "_items", return_value="todo.list"), \
                mock.patch.object(ha, "shopping_list_new", side_effect=write):
            return api.shopping_fill(days=3, start=TODAY.isoformat(), new=new)

    def test_a_failed_write_remembers_nothing(self):
        def first_add_fails(entity, items, written, **_fill):
            items([])
            raise RuntimeError("down")
        for new in (False, True):          # the rebuild does not forget what was taken over before either
            with self.subTest(new=new), self.assertRaises(RuntimeError):
                self.fill(first_add_fails, new=new)
            self.assertIsNone(db.one("SELECT 1 FROM shopped"))
            self.assertEqual(db.one("SELECT used_up FROM pantry WHERE name='milch'")["used_up"], 1)
        got = []
        self.fill(lambda entity, items, written, **_fill: got.append(items([])) or got[0])
        self.assertTrue(any("Zucchini" in t for t in got[0]["items"]))
        self.assertTrue(any("Milch" in t for t in got[0]["items"]))
        self.assertTrue(db.one("SELECT 1 FROM shopped WHERE recipe_id=?", self.curry))       # stored now
        self.assertEqual(db.one("SELECT used_up FROM pantry WHERE name='milch'")["used_up"], 0)
        before = db.rows("SELECT * FROM shopped ORDER BY date, recipe_id")
        with self.assertRaises(RuntimeError):            # a rebuild that fails later on keeps what was taken over
            self.fill(first_add_fails, new=True)
        self.assertEqual(db.rows("SELECT * FROM shopped ORDER BY date, recipe_id"), before)

    def test_marked_again_while_the_list_is_written(self):
        # Copilot: the mark set during the write was cleared with the one just put on the list
        def write(entity, items, written, **_fill):
            new = items([])
            shopping.is_all("Milch")
            return new
        self.fill(write)
        self.assertTrue(db.one("SELECT used_up FROM pantry WHERE name='milch'")["used_up"])
        got = []
        self.fill(lambda entity, items, written, **_fill: got.append(items([])) or got[0])
        self.assertEqual(got[0]["items"], ["Milch"])                          # once more, and then done
        self.assertFalse(db.one("SELECT used_up FROM pantry WHERE name='milch'")["used_up"])

    def test_marked_after_the_preview(self):
        # the mark was cleared although the thing was not on the list: only what is ticked clears it
        def names():
            return shopping.compute([], start=TODAY.isoformat(), days=0, classify=chosen)["items"]
        def mark():
            return db.one("SELECT used_up FROM pantry WHERE name='milch'")["used_up"]
        chosen = ["reis"]
        self.assertEqual((names(), mark()), ([], 1))                 # offered again next time
        chosen = ["reis", "milch", "shown:"]                         # tapped below the preview, or ticked in it
        self.assertEqual((names(), mark()), (["Milch"], 0))
        db.run("INSERT INTO pantry (name, staple, used_up) VALUES ('frische milch', NULL, 1)")      # a name of one's own
        chosen = ["frische milch"]
        self.assertEqual(names(), ["Milch"])
        self.assertEqual(db.one("SELECT used_up FROM pantry WHERE name='frische milch'")["used_up"], 0)

    def test_a_rebuild_takes_the_days_again(self):
        self.fill(lambda entity, items, written, **_fill: items([]))
        got = []
        self.fill(lambda entity, items, written, **_fill: got.append(items(["1 Zucchini", "Kaffee"])) or got[0], new=True)
        self.assertEqual(sum("Zucchini" in t for t in got[0]["items"]), 1)    # computed again, not twice
        self.assertTrue(any("Kaffee" in t for t in got[0]["items"]))         # added by hand: stays
        self.assertTrue(db.one("SELECT 1 FROM shopped WHERE recipe_id=?", self.curry))

    def test_a_rebuild_keeps_what_is_at_home_noted(self):
        # independent review: the rebuild's forgetting is stored first, the new notes after it – not the other way round
        bought.note("200 g Reis", TODAY, kept=True)          # “I still have it”: left out, the reminder asks again later
        self.fill(lambda entity, items, written, **_fill: items([]))
        self.fill(lambda entity, items, written, **_fill: items([]), new=True)
        self.assertEqual([(r["date"], r["name"]) for r in db.rows("SELECT * FROM left_out")],
                         [((TODAY + dt.timedelta(days=1)).isoformat(), "reis")])

    def not_stored(self):
        """A fill whose list is written, but the app's notes of it cannot be stored."""
        import sqlite3
        with mock.patch.object(db, "transaction", side_effect=sqlite3.OperationalError("disk I/O error")), \
                mock.patch("builtins.print") as said:
            res = self.fill(lambda entity, items, written, **_fill: items([]))
        self.assertTrue(res["ok"])               # an error would invite to try again: chosen days are added once more then
        self.assertTrue(shopping._unstored)
        return said

    def test_stored_before_a_day_moves_or_is_offered(self):
        # independent review: computed or moved without the notes, the same meal went onto the list twice
        day, other = ((TODAY + dt.timedelta(days=n)).isoformat() for n in (1, 2))
        keep = recipe("Curry mit Reis", ["1 Zucchini", "200 g Reis"])
        calls = {"/shopping/preview": {"days": 3}, "/shopping": {"days": 3, "only_days": True}, "/plan/move": {"author": day, "after": other},
                 "/duplicates/together": {"keep": keep, "away": self.curry}}
        for path, body in calls.items():
            with self.subTest(path):
                db.run("DELETE FROM shopped")
                self.not_stored()
                with mock.patch.object(api, "preview_start", return_value="x"), mock.patch.object(plan, "check_who"), \
                        mock.patch.object(plan, "check_admin"):
                    api.route(api.Caller(None, None, B), "POST", path, {}, dict(body))
                self.assertFalse(shopping._unstored)
                self.assertEqual([(r["date"], r["recipe_id"]) for r in db.rows("SELECT date, recipe_id FROM shopped")],
                                 [(other if path in ("/plan/move", "/duplicates/together") else day,
                                   keep if path == "/duplicates/together" else self.curry)])

    def test_no_days_offered_while_a_list_is_written(self):
        # independent review: a second person was offered the day being written just then – its ingredients came twice
        for path, body in (("/shopping", {"only_days": True}), ("/shopping", {}), ("/shopping/preview", {})):
            with self.subTest(path, **body), mock.patch.object(api, "FILL_WAIT", 0.01), shopping.FILL_LOCK, \
                    self.assertRaises(plan.Unavailable):
                api.route(api.Caller(None, None, B), "POST", path, {}, dict(body))

    def test_a_restart_does_not_forget_what_could_not_be_stored(self):
        # CodeRabbit: held in memory only, the notes were gone after a restart, and the next fill added the meal once more
        import shutil
        import tempfile
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        self.addCleanup(db.reconnect, ":memory:")
        path = os.path.join(tmp, "f.db")

        def restart():
            shopping._unstored.clear()
            db.reconnect(path)
        restart()
        self.curry = recipe("Curry", ["1 Zucchini", "200 g Reis"])
        plan.suggest((TODAY + dt.timedelta(days=1)).isoformat(), self.curry, B)
        self.not_stored()
        restart()
        self.assertTrue(notes_left())
        with open(path + ".notes", "rb") as f:
            kept = f.read()
        got = []
        self.fill(lambda entity, items, written, **_fill: got.append(items(["1 Zucchini", "200 g Reis"])) or got[0])
        self.assertEqual(sorted(got[0]["items"]), ["1 Zucchini", "Reis: 200 g"])                   # not twice
        self.assertFalse(notes_left())
        # a file that could not be removed is not taken in again: the day may have been taken back meanwhile
        for left in (kept, b"[]", b"{", b"[1]"):
            with self.subTest(left):
                db.run("DELETE FROM shopped")
                with open(path + ".notes", "wb") as f:
                    f.write(left)
                restart()
                shopping.catch_up()
                self.assertIsNone(db.one("SELECT 1 FROM shopped"))
                self.assertFalse(notes_left())

    def test_storing_what_was_written_fails_loudly(self):
        import sqlite3
        said = self.not_stored()
        self.assertIn("disk I/O error", said.call_args[0][0])                 # said, in whatever language
        # CodeRabbit: the next fill found the entries on the list, but the meal not taken over – and added it once more
        written = []
        with mock.patch.object(db, "transaction", side_effect=sqlite3.OperationalError("disk full")), \
                self.assertRaises(sqlite3.OperationalError):
            self.fill(lambda entity, items, written_, **_fill: written.append(1))
        self.assertEqual(written, [])                                          # still not to be stored: the list is left alone
        got = []
        self.fill(lambda entity, items, written, **_fill: got.append(items(["1 Zucchini", "200 g Reis", "Milch"])) or got[0])
        self.assertEqual(sorted(got[0]["items"]), ["1 Zucchini", "Milch", "Reis: 200 g"])
        self.assertTrue(db.one("SELECT 1 FROM shopped WHERE recipe_id=?", self.curry))
        self.assertEqual(shopping._unstored, [])

    def test_a_failed_rebuild_keeps_what_was_taken_over(self):
        self.fill(lambda entity, items, written, **_fill: items([]))
        before = db.rows("SELECT * FROM shopped")

        def down(entity, items, written, **_fill):
            items([])
            raise RuntimeError("down")
        with self.assertRaises(RuntimeError):
            self.fill(down, new=True)
        self.assertEqual((len(before), db.rows("SELECT * FROM shopped")), (1, before))

    def test_moving_or_emptying_waits_while_the_list_is_written(self):
        # independent review: a day moved while the list is written would get its notes under the old day
        day = (TODAY + dt.timedelta(days=1)).isoformat()
        vid = db.one("SELECT id FROM suggestions")["id"]
        for path, body in (("/plan/move", {"author": day, "after": (TODAY + dt.timedelta(days=2)).isoformat()}),
                           ("/day/empty", {"date": day}), ("/suggestion/delete", {"id": vid}),
                           ("/course", {"date": day, "kind": "dessert", "text": "Eis"}), ("/course/away", {"id": 1})):
            with self.subTest(path), mock.patch.object(api, "FILL_WAIT", 0.01):
                with shopping.FILL_LOCK, self.assertRaises(plan.Unavailable) as said:
                    api.route(api.Caller(None, None, B), "POST", path, {}, dict(body))
                self.assertEqual(str(said.exception),       # its own message, in whatever language is on
                                 api._("The shopping list is being written right now – please try again in a moment."))
