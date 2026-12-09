# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""runtime.keep_going(): work that must go on logs the error and carries on."""
import io
import unittest
from unittest import mock

import runtime


class KeepGoing(unittest.TestCase):
    def test_error_is_logged_and_the_code_after_runs(self):
        done = []
        with mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            with runtime.keep_going():
                done.append("before")
                raise RuntimeError("broken")
            done.append("after")
        self.assertEqual(done, ["before", "after"])
        self.assertIn("RuntimeError: broken", err.getvalue())
        self.assertIn("Traceback", err.getvalue())

    def test_without_error_nothing_is_logged(self):
        with mock.patch("sys.stderr", new_callable=io.StringIO) as err, runtime.keep_going():
            value = 1
        self.assertEqual(value, 1)
        self.assertEqual(err.getvalue(), "")

    def test_own_log(self):
        seen = []
        with runtime.keep_going(seen.append):
            raise ValueError("odd")
        self.assertEqual(len(seen), 1)
        self.assertIn("ValueError: odd", seen[0])

    def test_outcome_holds_the_error(self):
        with mock.patch("sys.stderr", new_callable=io.StringIO), runtime.keep_going() as outcome:
            raise OSError("401 Unauthorized")
        self.assertIsInstance(outcome.error, OSError)
        self.assertEqual(str(outcome.error), "401 Unauthorized")
        with runtime.keep_going() as outcome:
            pass
        self.assertIsNone(outcome.error)

    def test_stop_signals_pass_through(self):
        with self.assertRaises(KeyboardInterrupt), runtime.keep_going():
            raise KeyboardInterrupt
