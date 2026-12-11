# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""db.transaction: all statements are stored or none, and the shared connection is usable again after a failure."""
import sqlite3
import unittest

import db as db


class Transaction(unittest.TestCase):
    def setUp(self):
        db.reconnect(":memory:")
        db.run("CREATE TABLE t (x INTEGER)")

    def count(self):
        return db.one("SELECT COUNT(*) n FROM t")["n"]

    def test_all_or_nothing(self):
        with db.transaction() as run:
            run("INSERT INTO t VALUES (1)")
            run("INSERT INTO t VALUES (2)")
        self.assertEqual(self.count(), 2)
        with self.assertRaises(sqlite3.OperationalError), db.transaction() as run:
            run("INSERT INTO t VALUES (3)")
            run("INSERT INTO nowhere VALUES (1)")              # the second statement fails
        self.assertEqual(self.count(), 2)                       # the first insert was rolled back too
        with db.transaction() as run:                           # the connection is free again
            run("INSERT INTO t VALUES (4)")
        self.assertEqual(self.count(), 3)

    def test_failure_after_sqlite_rolled_back_itself(self):
        """SQLite may end the transaction on its own (some I/O errors): no second ROLLBACK, the error stays."""
        with self.assertRaises(RuntimeError), db.transaction() as run:
            run("INSERT INTO t VALUES (1)")
            run("ROLLBACK")
            raise RuntimeError("disk I/O error")
        self.assertFalse(db.con().in_transaction)
        self.assertEqual(self.count(), 0)


if __name__ == "__main__":
    unittest.main()


class Changed(unittest.TestCase):
    def test_counts_changed_rows_where_run_gives_the_row_id(self):
        db.reconnect(":memory:")
        db.run("CREATE TABLE t (x INTEGER)")
        for x in (1, 2, 3):
            self.assertEqual(db.run("INSERT INTO t VALUES (?)", x), x)          # run: the new row's id
        self.assertEqual(db.changed("UPDATE t SET x=x+10 WHERE x>1"), 2)
        self.assertEqual(db.changed("DELETE FROM t WHERE x>10"), 2)
        self.assertEqual(db.changed("DELETE FROM t WHERE x>10"), 0)
