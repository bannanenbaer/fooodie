# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Every server text wrapped in _("…") must be registered in de.json. The built-in languages (languages/<code>.json) are
checked against de.json's keys, so a _() string that is missing there would ship untranslated and slip past the language
check. This test scans the app's own modules and fails if a literal _() text is not a key in de.json."""
import ast
import glob
import json
import os
import unittest

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # fooodie/


def registered():
    with open(os.path.join(APP, "de.json"), encoding="utf-8") as f:
        return set(json.load(f))


def literal_texts():
    """{english text: [file:line, …]} for every call _("…") with a plain string literal in the app's modules."""
    found: dict[str, list[str]] = {}
    for path in sorted(glob.glob(os.path.join(APP, "*.py"))):
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "_" and node.args:
                first = node.args[0]
                if isinstance(first, ast.Constant) and isinstance(first.value, str) and first.value.strip():
                    found.setdefault(first.value, []).append("%s:%d" % (os.path.basename(path), node.lineno))
    return found


class ServerStringsRegistered(unittest.TestCase):
    def test_every_underscore_text_is_in_de_json(self):
        de = registered()
        missing = {text: where for text, where in literal_texts().items() if text not in de}
        self.assertEqual(missing, {}, "server _() texts are missing from de.json (add the key there with its German "
                                      "translation, and translate it in languages/<code>.json): %s" % missing)


if __name__ == "__main__":
    unittest.main()
