# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""tools/style_check.py: only what a pull request adds is looked at – with a real git repository in a temp folder."""
import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

TOOLS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
spec = importlib.util.spec_from_file_location("style_check", os.path.join(TOOLS, "style_check.py"))
style = importlib.util.module_from_spec(spec)
with mock.patch.object(sys, "path", [TOOLS, *sys.path]):
    spec.loader.exec_module(style)

LONG = "x" * 121
OLD_PY = "def old(a):\n    return a\n\n\nTEXT = '%s'\n" % LONG
OLD_JS = "class Card {\n  old(a) {   // why\n%s  }\n}\n// %s\n" % ("    a();\n" * 90, LONG)
needs_ruff = unittest.skipUnless(importlib.util.find_spec("ruff"), "ruff not installed")


@unittest.skipUnless(shutil.which("git"), "git not installed")
class StyleOfNewCode(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)
        self.git("init", "-q")
        self.base = self.commit({"app.py": OLD_PY, "card.js": OLD_JS})

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args],
                              capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, files):
        for path, text in files.items():
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        self.git("add", ".")
        self.git("commit", "-q", "-m", "change")
        return self.git("rev-parse", "HEAD")

    def check(self, files):
        self.commit(files)
        with open("app.py", "a", encoding="utf-8") as f:
            f.write("def not_committed(a): pass\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = style.main(["--base", self.base])
        said = out.getvalue().splitlines()
        self.assertEqual(code, 1 if len(said) > 1 else 0, said)
        return [line.removeprefix("- ") for line in said[:-2]]

    def test_code_that_was_there_before(self):
        """Untouched, moved, indented anew, renamed, or an old function whose first line has changed."""
        self.assertEqual(self.check({"app.py": "import os\n" + OLD_PY.replace("old(a)", "old(a, b=1)"),
                                     "card.js": "\n" + OLD_JS.replace("old(a)", "old(a, b)")}), [])
        self.assertEqual(self.check({"app.py": "", "moved.py": OLD_PY,
                                     "card.js": OLD_JS.replace("old(a)", "other(a)")}), [])
        indented = "if True:\n    " + OLD_PY.replace("\n", "\n    ").rstrip(" ")
        method = "Card.prototype.old = async function (a) {\n%s};\n" % ("  a();\n" * 90)
        self.assertEqual(self.check({"app.py": indented, "card.js": method}), [])

    def test_the_base_has_moved_on(self):
        self.git("checkout", "-q", "-b", "change")
        self.commit({"new.js": "// fine\n"})
        self.git("checkout", "-q", "-")
        self.base = self.commit({"app.py": "", "main.py": "# %s\n" % LONG})
        self.git("checkout", "-q", "change")
        self.assertEqual(self.check({"new.js": "// fine, too\n"}), [])

    def test_lines(self):
        translations = '"%s": "x",\nObject.assign(FOOODIE_DE, {"a": "%s"});\n' % (LONG, LONG)
        self.assertEqual(self.check({
            "app.py": OLD_PY + "# %s\n# %s\n# https://a.example/%s\n" % ("y" * 118, "y" * 119, LONG),
            "card.js": OLD_JS + translations +
            '"a": "b", c: %s\n' % ("y" * 108), "tests/test_a.py": "# %s\n" % ("y" * 119),
            "text.md": LONG}),
            ["app.py:7: 121 characters, at most 120", "card.js:98: 121 characters, at most 120",
             "tests/test_a.py:1: 121 characters, at most 120"])

    def test_functions(self):
        body = "    pass\n"
        python = "def fits() -> None:\n" + body * 79 + "def long() -> None:\n" + body * 80
        script = "function fits() {\n%s}\nconst long = async (a) => {\n%s};\n" % ("  a();\n" * 78, "  a();\n" * 79)
        method = "class Other {\n  async long(a) {\n    if (a) {\n    }\n%s  }\n}\n" % ("    a();\n" * 77)
        later = "Card.prototype.long = async function (a) {   // why\n%s};\n" % ("  a();\n" * 79)
        # “old” of another file excuses nothing here
        same_name = "def old() -> None:\n" + body * 80
        self.assertEqual(
            self.check({"new.py": python, "new.js": script, "other.js": method, "later.js": later, "same.py": same_name,
                        "app.py": OLD_PY.replace("old(a)", "old(a, b)"), "tests/test_b.py": python}),
            ["later.js:1: long has 81 lines, at most 80", "new.js:81: long has 81 lines, at most 80",
             "new.py:81: long has 81 lines, at most 80", "other.js:2: long has 81 lines, at most 80",
             "same.py:1: old has 81 lines, at most 80"])

    @needs_ruff
    def test_annotations(self):
        added = ("\n\nclass A:\n    async def _new(self, a, *b, **c):  # noqa\n        return a\n\n"
                 "    @classmethod\n    def of(cls):\n        return cls()\n")
        found = self.check({"app.py": OLD_PY + added, "tests/test_c.py": "def helper(a):\n    return a\n"})
        self.assertEqual([line.split(": ")[0] for line in found], ["app.py:9"] * 4 + ["app.py:13"])

    @needs_ruff
    def test_an_old_function_inside_a_new_one(self):
        wrapped = "def wrap() -> None:\n    x = 1\n    y = 2\n    print(x, y)\n    def old(a):\n        return a\n"
        self.assertEqual(self.check({"app.py": wrapped}), [])

    def test_without_a_base(self):
        for base in ("0" * 40, "--all"):
            with self.assertRaises(SystemExit):
                style.main(["--base=" + base])

    def test_a_linter_that_fails_is_no_pass(self):
        with mock.patch.object(style.subprocess, "run", return_value=mock.Mock(returncode=2, stderr="broken")), \
                self.assertRaises(SystemExit):
            style.not_annotated("")


if __name__ == "__main__":
    unittest.main()
