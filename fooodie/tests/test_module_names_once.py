# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""A module-wide name is given once: a second value further down would silently replace the first for everything that
reads it later, as happened to a pattern for colours."""
import ast
import collections
import glob
import os
import unittest

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # fooodie/


def names_given_twice(source: str) -> list[str]:
    given: collections.Counter[str] = collections.Counter()
    for node in ast.parse(source).body:
        targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None)]
        given.update(target.id for target in targets if isinstance(target, ast.Name))
    return [name for name, times in given.items() if times > 1]


class ModuleNamesOnce(unittest.TestCase):
    def test_no_module_gives_a_name_twice(self):
        for path in sorted(glob.glob(os.path.join(APP, "*.py"))):
            with self.subTest(os.path.basename(path)), open(path, encoding="utf-8") as file:
                self.assertEqual(names_given_twice(file.read()), [])

    def test_a_second_value_is_found(self):
        self.assertEqual(names_given_twice("A = 1\nB: int = 2\nA = 3\n"), ["A"])


if __name__ == "__main__":
    unittest.main()
