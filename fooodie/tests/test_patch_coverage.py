# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""tools/patch_coverage.py: every changed line of a pull request covered – with a real git repository in a temp folder."""
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from unittest import mock

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
spec = importlib.util.spec_from_file_location("patch_coverage", os.path.join(ROOT, "tools", "patch_coverage.py"))
pc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pc)


class Diff(unittest.TestCase):
    def test_changed_lines_from_the_hunks(self):
        diff = ("diff --git a/app/x.py b/app/x.py\n--- a/app/x.py\n+++ b/app/x.py\n"
                "@@ -3 +3 @@\n-a\n+b\n@@ -10,0 +11,2 @@\n+c\n+d\n@@ -20,2 +22,0 @@\n-e\n-f\n"
                "diff --git a/app/old.py b/app/old.py\n--- a/app/old.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-gone\n")
        self.assertEqual(pc.changed(diff), {"app/x.py": {3, 11, 12}})
        self.assertEqual(pc.changed("diff --git a/x b/x\n+++ b/app/my module.py\t\n@@ -1 +1 @@\n"),
                         {"app/my module.py": {1}})
        with self.assertRaises(SystemExit):
            pc.changed('diff --git a/x b/x\n+++ "b/app/a\\"b.py"\n@@ -1 +1 @@\n')

    def test_an_added_line_that_looks_like_a_header_stays_in_its_file(self):
        # "++ value" added: git shows "+++ value" inside the hunk – later hunks still belong to the same file
        diff = ("diff --git a/app/x.py b/app/x.py\n--- a/app/x.py\n+++ b/app/x.py\n@@ -1 +1 @@\n-a\n+++ value\n"
                "@@ -9,0 +10 @@\n+--- other\n@@ -20 +21 @@\n-b\n+c\n")
        self.assertEqual(pc.changed(diff), {"app/x.py": {1, 10, 21}})
        binary = "diff --git a/app/i.png b/app/i.png\nBinary files a/app/i.png and b/app/i.png differ\n@@ -1 +1 @@\n"
        self.assertEqual(pc.changed(diff + binary), {"app/x.py": {1, 10, 21}})   # no name of its own: not x.py's


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        cwd = os.getcwd()
        os.chdir(self.tmp.name)
        self.addCleanup(os.chdir, cwd)
        self.git("init", "-q")
        os.makedirs("app")
        self.write("def f(x):\n    return 1\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "one")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.write("def f(x):\n    if x:\n        return 2\n    return 1\n")
        self.git("commit", "-q", "-am", "two")

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *args],
                              capture_output=True, text=True, check=True).stdout

    def write(self, text):
        with open(os.path.join("app", "x.py"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    def run_gate(self, *extra, missing=(), branches=(), base=None, branch=True):
        with open("coverage.json", "w", encoding="utf-8") as f:
            json.dump({"meta": {"branch_coverage": branch}, "files": {"x.py": {"executed_lines": [n for n in (1, 2, 3, 4) if n not in missing],
                                          "missing_lines": list(missing), "missing_branches": list(branches)},
                                 "other.py": {"executed_lines": [1], "missing_lines": [2]}}}, f)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = pc.main(["coverage.json", "--base=" + (self.base if base is None else base), "--prefix", "app/",
                            *extra])
        return code, out.getvalue()

    def test_covered_change_passes(self):
        code, out = self.run_gate()
        self.assertEqual(code, 0)
        self.assertIn("Changed lines measured: 2", out)        # lines 2–3 are new; the others stayed, other.py too

    def test_a_report_without_branches_is_refused(self):
        self.assertEqual(self.run_gate(branch=False)[0], 1)

    def test_a_name_with_a_space_is_checked(self):
        os.rename(os.path.join("app", "x.py"), os.path.join("app", "my x.py"))
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "renamed")
        with open("coverage.json", "w", encoding="utf-8") as f:
            json.dump({"meta": {"branch_coverage": True},
                       "files": {"my x.py": {"executed_lines": [1, 2, 4], "missing_lines": [3]}}}, f)
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(pc.main(["coverage.json", "--base=" + self.base, "--prefix", "app/"]), 1)
        self.assertIn("app/my x.py – lines not run: 3", out.getvalue())

    def test_a_changed_line_not_run_fails(self):
        code, out = self.run_gate(missing=[3])
        self.assertEqual(code, 1)
        self.assertIn("app/x.py – lines not run: 3", out)

    def test_a_branch_taken_one_way_only_fails(self):
        code, out = self.run_gate(missing=[3], branches=[[2, 3]])
        self.assertEqual(code, 1)
        self.assertIn("lines not run: 3; branches not taken both ways from line: 2", out)
        code, out = self.run_gate(branches=[[2, 4]])
        self.assertIn("app/x.py – branches not taken both ways from line: 2", out)

    def test_without_a_base_only_a_push_may_pass(self):
        self.assertEqual(self.run_gate(base="")[0], 1)                          # a pull request always has one
        self.assertEqual(self.run_gate(base="0" * 40)[0], 1)
        self.assertEqual(self.run_gate("--missing-base-ok", base="0" * 40)[0], 0)  # a push that created the branch
        self.assertEqual(self.run_gate("--missing-base-ok", base="1" * 40)[0], 0)  # its old commit is gone (rewritten)
        self.assertEqual(self.run_gate(base="--output=x")[0], 1)                # never passed to git as an option
        self.assertFalse(os.path.exists("x"))
        code, out = self.run_gate(base="1" * 40)
        self.assertEqual(code, 1)
        self.assertIn("No base commit", out)

    def test_git_missing_or_failing_stops_the_check(self):
        with mock.patch.object(pc.shutil, "which", return_value=None), self.assertRaises(SystemExit):
            pc.git("status")
        with self.assertRaises(SystemExit):
            pc.git_diff("1" * 40, "app/")                    # a commit git does not have
        self.assertEqual(pc.git_diff(self.base, ""), pc.git_diff(self.base, "."))


if __name__ == "__main__":
    unittest.main()
