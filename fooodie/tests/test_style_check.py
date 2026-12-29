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
needs_eslint = unittest.skipUnless(shutil.which("node") and (style.ESLINT / "node_modules").is_dir(),
                                   "ESLint not installed")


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
        self.git("commit", "-q", "--allow-empty", "-m", "change")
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

    @needs_eslint
    def test_code_that_was_there_before(self):
        """Untouched, moved, indented anew, renamed, or an old function whose first line has changed."""
        self.assertEqual(self.check({"app.py": "import os\n" + OLD_PY.replace("old(a)", "old(a, b=1)"),
                                     "card.js": "\n" + OLD_JS.replace("old(a)", "old(a, b)")}), [])
        self.assertEqual(self.check({"app.py": "", "moved.py": OLD_PY,
                                     "card.js": OLD_JS.replace("old(a)", "other(a)")}), [])
        indented = "if True:\n    " + OLD_PY.replace("\n", "\n    ").rstrip(" ")
        method = "Card.prototype.old = async function (a) {\n%s};\n" % ("  a();\n" * 90)
        self.assertEqual(self.check({"app.py": indented, "card.js": method}), [])

    @needs_eslint
    def test_the_base_has_moved_on(self):
        self.git("checkout", "-q", "-b", "change")
        self.commit({"new.js": "// fine\n"})
        self.git("checkout", "-q", "-")
        self.base = self.commit({"app.py": "", "main.py": "# %s\n" % LONG})
        self.git("checkout", "-q", "change")
        self.assertEqual(self.check({"new.js": "// fine, too\n"}), [])

    @needs_eslint
    def test_lines(self):
        translations = 'x = {\n"%s": "x",\n};\nObject.assign(FOOODIE_DE, {"a": "%s"});\n' % (LONG, LONG)
        self.assertEqual(self.check({
            "app.py": OLD_PY + "# %s\n# %s\n# https://a.example/%s\n" % ("y" * 118, "y" * 119, LONG),
            "card.js": OLD_JS + translations +
            'x = {\n"a": "b", c: %s\n};\n' % ("y" * 108), "tests/test_a.py": "# %s\n" % ("y" * 119),
            "text.md": LONG}),
            ["app.py:7: 121 characters, at most 120", "card.js:101: 121 characters, at most 120",
             "tests/test_a.py:1: 121 characters, at most 120"])

    @needs_eslint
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
            ["later.js:1: Card.prototype.long has 81 lines, at most 80", "new.js:81: long has 81 lines, at most 80",
             "new.py:81: long has 81 lines, at most 80", "other.js:2: Other.long has 81 lines, at most 80",
             "same.py:1: old has 81 lines, at most 80"])

    @needs_eslint
    def test_every_way_to_write_a_function(self):
        body, found = "      a();\n" * 80, "wrapped.js:%d: %s has 82 lines, at most 80"
        ways = {"if(a) {": None, "for(;;) {": None, "while(a) {": None, "register({ a: [\n0]}); {": None,
                "function ifNew(a) {": "ifNew", "function  spaced (a)  {": "spaced",
                "async function* many(a) {": "many",
                "root.api.fetch = async function (a) {": "root.api.fetch", "let late = (a) => {": "late",
                "let bare = a => {": "bare", "root[0] = function () {": "root[0]", "x = { key: function () {": "key",
                "x = { catch(error) {": "catch", "x = class { #secret(a) {": "x.#secret",
                "x = class { static async *all(a) {": "x.all", "x = class { get size() {": "x.size",
                "x = class { field = () => {": "x.field", "function short(a = () => 1) {": "short",
                "each(a, () => {": "a function", "(function () {": "a function",
                "x = (() => {": "a function"}
        ends = {"x = {": "    } };\n", "each(": "    });\n", "(func": "    })();\n", "x = (": "    })();\n",
                "x = c": "    } };\n"}
        text, expected = "(function () {\n", []
        for start, name in ways.items():
            if name:
                expected.append(found % (text.count("\n") + 1, name))
            text += "    %s\n%s%s" % (start, body, ends.get(start[:5], "    }\n"))
        self.assertEqual(self.check({"wrapped.js": text + "})();\n"}), expected)

    @needs_eslint
    def test_a_head_over_several_lines(self):
        text = "function long(\n  a,\n) {\n%s}\nconst fits = (\n  a,\n) => {\n%s};\n"
        self.assertEqual(self.check({"new.js": text % ("  a();\n" * 77, "  a();\n" * 76)}),
                         ["new.js:1: long has 81 lines, at most 80"])

    @needs_eslint
    def test_a_long_callback_in_an_old_function(self):
        callback = "    each(a, () => {   // eslint-disable-line\n%s    });\n" % ("      b();\n" * 80)
        self.assertEqual(self.check({"card.js": OLD_JS.replace("    a();\n", callback, 1)}),
                         ["card.js:3: a function has 82 lines, at most 80"])

    @needs_eslint
    def test_a_short_function_excuses_no_long_one_of_its_name(self):
        lines = "    b();\n" * 80
        small = "  show() {\n    const send = () => 1;\n    const close = () => 1;\n    x.onerror = () => 1;\n  }\n"
        self.base = self.commit({"card.js": "class Card {\n%s}\n" % small})
        added = ("class New {\n  close() {\n%s  }\n}\nfunction show() {\n%s}\nfunction open() {\n"
                 "  const send = () => {\n%s  };\n  x.onerror = () => {\n%s  };\n}\n") % ((lines,) * 4)
        found = self.check({"card.js": "class Card {\n%s}\n%s" % (small, added)})
        self.assertEqual([line.split(" ")[1] for line in found],
                         ["New.close", "show", "open", "open.send", "open.x.onerror"])

    @needs_eslint
    def test_one_called_at_once_after_the_code_of_a_file(self):
        late = "(function late() {\n%s})();\n" % ("  a();\n" * 80)
        self.assertEqual(self.check({"card.js": OLD_JS + late, "whole.js": late}),
                         ["card.js:96: late has 82 lines, at most 80"])

    @needs_eslint
    def test_a_script_that_no_module_may_be(self):
        self.assertEqual(self.check({"old.js": "a = 010;\nfunction long() {\n%s}\n" % ("  a();\n" * 79)}),
                         ["old.js:2: long has 81 lines, at most 80"])
        self.base = self.commit({})
        self.assertEqual(self.check({"tests/broken.js": "if (\n"}), [])

    @needs_eslint
    def test_a_script_that_cannot_be_read_is_no_pass(self):
        with self.assertRaises(SystemExit) as failed:
            self.check({"new.js": "import a from 'a';\na();\nif (\n"})
        self.assertIn("ESLint cannot read line 4", str(failed.exception))

    @needs_eslint
    def test_a_method_inside_a_wrapped_file(self):
        inner = "      const inner = (b) => {\n%s      };\n" % ("        b();\n" * 79)
        script = "(function () {\n  class Deep {\n    long(a) {\n%s    }\n    fits() {\n    }\n  }\n})();\n" % inner
        self.assertEqual(self.check({"deep.js": script}), ["deep.js:3: Deep.long has 83 lines, at most 80",
                                                          "deep.js:4: Deep.long.inner has 81 lines, at most 80"])

    def test_a_piece_of_a_long_function_is_new(self):
        steps = ["    step(%d)\n" % n for n in range(200)]
        self.base = self.commit({"long.py": "def long() -> None:\n" + "".join(steps)})
        pieces = "def piece() -> None:\n%s\n\ndef long() -> None:\n    piece()\n%s"
        self.assertEqual(self.check({"long.py": pieces % ("".join(steps[:100]), "".join(steps[100:]))}),
                         ["long.py:1: piece has 101 lines, at most 80"])
        around = "def around() -> None:\n    x = 1\n    def old(a):\n        return a\n" + "".join(steps[:100])
        self.assertEqual(self.check({"long.py": "", "app.py": around}), ["app.py:1: around has 104 lines, at most 80"])

    def test_an_old_function_that_grows_and_a_method_of_another_class(self):
        method = "class %s:\n    def run(self) -> None:\n%s"
        lines = ["        step(%d)\n" % n for n in range(300)]
        self.base = self.commit({"grows.py": method % ("A", "".join(lines[:90]))})
        grown = method % ("A", "".join(lines[:250]))
        self.assertEqual(self.check({"grows.py": grown.replace("(self)", "(self, a: int)")}), [])
        both = method % ("A", "".join(lines[:90])) + "\n\n" + method % ("B", "".join(lines[200:290]))
        self.assertEqual(self.check({"grows.py": both, "app.py": OLD_PY}),
                         ["grows.py:96: B.run has 91 lines, at most 80"])

    @needs_eslint
    def test_a_copy_of_an_old_function_is_new(self):
        self.assertEqual(self.check({"card.js": OLD_JS.replace("}\n//", OLD_JS[13:OLD_JS.index("}\n//")].replace(
            "old(", "again(") + "}\n//")}), ["card.js:94: Card.again has 92 lines, at most 80"])

    def test_the_settings_of_git_and_the_folder_do_not_matter(self):
        self.git("config", "diff.noprefix", "true")
        found = ["app.py:6: 121 characters, at most 120"]
        self.assertEqual(self.check({"app.py": OLD_PY + "#%s\n" % ("x" * 120), "sub/a.txt": ""}), found)
        with contextlib.chdir("sub"), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(style.main(["--base", self.base]), 1)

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
        with mock.patch.object(style.subprocess, "run", return_value=mock.Mock(returncode=2, stderr="broken")), \
                mock.patch.object(style.pathlib.Path, "exists", return_value=True), self.assertRaises(SystemExit):
            style.js_functions("// fails")
        with mock.patch.object(style, "ESLINT", style.ESLINT / "missing"), self.assertRaises(SystemExit) as failed:
            style.js_functions("// missing")
        self.assertIn("npm ci", str(failed.exception))


if __name__ == "__main__":
    unittest.main()
