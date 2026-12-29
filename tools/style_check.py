# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Style gate for CI, for what a pull request adds: lines of at most 120 characters, functions of at most 80 lines, and
type annotations on Python functions. ruff finds the missing annotations, ESLint the functions of JavaScript. Code that
was there before does not fail it, nor does a line that was only moved or indented anew; an old line that is edited
counts as new. Translations and long links are left out; in tests only the length of the lines counts.

ESLint is installed once with: npm ci --ignore-scripts --prefix tools/eslint

    python tools/style_check.py --base <commit>
"""
import argparse
import ast
import functools
import json
import pathlib
import re
import shutil
import subprocess
import sys
from collections import Counter

from patch_coverage import changed, git

LINE_MAX, FUNCTION_MAX = 120, 80
ANNOTATIONS = "ANN001,ANN002,ANN003,ANN201,ANN202,ANN205,ANN206"   # not ANN204: __init__ and the like
LINK = re.compile(r"https?://\S+")
# card.js: entries of the German texts, “"English": "German",”, one or several on a line
TRANSLATION = re.compile(r'\s*(?:Object\.assign\(FOOODIE_DE, \{)?\s*"(?:[^"\\]|\\.)*":(?:\s*".*"[,\s]*(?:\}\);)?|\s*)')
ESLINT = pathlib.Path(__file__).with_name("eslint")
Function = tuple[str, int, int]        # name, first and last line


def git_text(*args: str) -> str:
    run = git("-c", "core.quotePath=false", "-c", "diff.noprefix=false", *args)
    if run.returncode:
        raise SystemExit("git %s failed: %s" % (args[0], run.stderr.strip()))
    return run.stdout


def removed_lines(diff: str) -> set[str]:
    """The text of the lines a unified diff takes away, without their indentation."""
    out, in_hunk = set(), False
    for line in diff.split("\n"):
        if line.startswith(("diff --git ", "@@")):
            in_hunk = line.startswith("@@")
        elif in_hunk and line.startswith("-"):
            out.add(line[1:].strip())
    return out


@functools.cache
def js_functions(text: str) -> list[Function]:
    """Read by ESLint; one that is neither a method nor assigned to a name has an empty name."""
    node, program = shutil.which("node"), ESLINT / "node_modules" / "eslint" / "bin" / "eslint.js"
    if not node or not program.exists():
        raise SystemExit("ESLint needs Node.js and once: npm ci --ignore-scripts --prefix tools/eslint")
    wrong = []
    for name in ("code.mjs", "code.cjs"):          # a module; a script, which may hold what a module must not
        run = subprocess.run([node, str(program), "--stdin", "--stdin-filename", name, "--format", "json"],
                             input=text, capture_output=True, encoding="utf-8", cwd=ESLINT)
        if run.returncode not in (0, 1):
            raise SystemExit("ESLint failed: " + run.stderr.strip())
        found = json.loads(run.stdout)[0]["messages"]
        fatal = [message for message in found if message.get("fatal")]
        wrong += fatal
        if not fatal:
            return [(message["message"], message["line"], message["endLine"]) for message in found]
    raise SystemExit("ESLint cannot read line %s: %s" % (wrong[0].get("line"), wrong[0]["message"]))


def functions(path: str, text: str) -> list[Function]:
    if path.endswith(".py"):
        nodes = list(ast.walk(ast.parse(text)))
        owner = {part: node.name + "." for node in nodes if isinstance(node, ast.ClassDef) for part in node.body}
        return [(owner.get(node, "") + node.name, node.lineno, node.end_lineno or node.lineno) for node in nodes
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return js_functions(text)


def in_tests(path: str) -> bool:
    return "tests" in path.split("/")


def bodies(path: str, text: str) -> list[Counter[str]]:
    """The lines of every function of a file, without their indentation. Those of tests do not count."""
    if in_tests(path):
        return []
    lines = [line.strip() for line in text.split("\n")]
    return [Counter(lines[first - 1:last]) for _name, first, last in functions(path, text)]


def renamed(body: Counter[str], old: list[Counter[str]]) -> bool:
    """Whether a function is one from before under another name: most of the old one is in it, and most of it is old.
    A piece cut out of a longer function is a new function."""
    pairs = (((body & before).total(), before.total()) for before in old)
    return any(3 * same > 2 * size and 2 * same > body.total() for same, size in pairs)


def not_annotated(text: str) -> list[tuple[int, str]]:
    """(line, message) for every missing annotation of a Python file."""
    run = subprocess.run([sys.executable, "-m", "ruff", "check", "--isolated", "--no-cache", "--ignore-noqa",
                          "--select", ANNOTATIONS, "--output-format", "json", "-"], input=text, capture_output=True,
                         encoding="utf-8")
    if run.returncode not in (0, 1):
        raise SystemExit("ruff failed: " + run.stderr.strip())
    return [(found["location"]["row"], found["message"]) for found in json.loads(run.stdout)]


def findings(path: str, text: str, added: set[int], removed: set[str], known: set[str],
             old: list[Counter[str]]) -> list[tuple[int, str]]:
    """(line, what is wrong) for the added lines of a file. known: the names of its functions at the base;
    old: the functions of all changed files there."""
    lines = text.split("\n")
    fresh = {n for n in added if lines[n - 1].strip() not in removed}
    out = [(n, "%d characters, at most %d" % (len(lines[n - 1]), LINE_MAX)) for n in fresh
           if len(LINK.sub("", lines[n - 1])) > LINE_MAX
           and not (path.endswith(".js") and TRANSLATION.fullmatch(lines[n - 1]))]
    if in_tests(path):
        return sorted(out)
    everything = functions(path, text)
    new = [(name, first, last - first + 1)
           for (name, first, last), body in zip(everything, bodies(path, text), strict=True)
           if first in fresh and (not name or name not in known) and not renamed(body, old)]
    out += [(first, "%s has %d lines, at most %d" % (name or "a function", size, FUNCTION_MAX))
            for name, first, size in new if size > FUNCTION_MAX]
    if new and path.endswith(".py"):
        starts, own = [first for _name, first, _last in everything], {first for _name, first, _size in new}
        out += [(n, message) for n, message in not_annotated(text) if max(s for s in starts if s <= n) in own]
    return sorted(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Style gate for what a pull request adds.")
    parser.add_argument("--base", required=True, help="the commit or branch the change is to be merged into")
    base = git_text("rev-parse", "--verify", "--end-of-options", parser.parse_args(argv).base + "^{commit}").strip()
    base = git_text("merge-base", base, "HEAD").strip()         # what was merged there since is not of this change
    diff = git_text("diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", base, "HEAD", "--",
                    ":/*.py", ":/*.js")
    there = set(git_text("ls-tree", "-r", "--full-tree", "--name-only", base).splitlines())
    touched = set(re.findall(r"^--- a/(.+?)\t?$", diff, re.M))
    before = {path: git_text("show", "%s:%s" % (base, path)) for path in sorted(touched & there)}
    old = [body for path, text in before.items() for body in bodies(path, text)]
    now = [body for path in changed(diff) for body in bodies(path, git_text("show", "HEAD:" + path))]
    old = [body for body in old if body not in now]             # still there: what looks like it is a copy
    removed, bad = removed_lines(diff), 0
    for path, added in sorted(changed(diff).items()):
        known = set() if in_tests(path) else {found[0] for found in functions(path, before.get(path, ""))}
        for line, message in findings(path, git_text("show", "HEAD:" + path), added, removed, known, old):
            print("- %s:%d: %s" % (path, line, message))
            bad += 1
    print("\n%d findings." % bad if bad else "What this change adds keeps to the style.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
