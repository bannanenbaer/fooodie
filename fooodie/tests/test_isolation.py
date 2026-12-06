# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Every test starts without the request language of the test before it.

i18n.apply() keeps the language of a request per thread. Tests that call the handlers directly run in the main
thread, so a French or English request used to stay set for the next test – the suite only passed in its usual
order. `unittest discover` imports all test modules before the first test runs, so this module resets the language
before each test of the whole run (also in random order).
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import i18n  # noqa: E402

_run = unittest.TestCase.run


def _fresh(self, result=None):
    i18n._local.__dict__.pop("language", None)          # as in a new thread: the app option decides again
    i18n._ha_language_cache.update(ts=0, value=None)
    return _run(self, result)


if not getattr(unittest.TestCase.run, "_fooodie_fresh", False):
    _fresh._fooodie_fresh = True
    unittest.TestCase.run = _fresh


class Isolation(unittest.TestCase):
    def test_a_language_does_not_stay_for_the_next_test(self):
        i18n.apply("fr")
        self.assertEqual(i18n._local.language, "fr")
        seen = []
        result = unittest.TestResult()
        _fresh(unittest.FunctionTestCase(lambda: seen.append(getattr(i18n._local, "language", None))), result)
        self.assertTrue(result.wasSuccessful())
        self.assertEqual(seen, [None])


if __name__ == "__main__":
    unittest.main()
