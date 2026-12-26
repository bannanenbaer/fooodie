# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Style gate for CI, for what a pull request adds: lines of at most 120 characters, functions of at most 80 lines, and
type annotations on Python functions (read by ruff). Code that was there before never fails it, nor does a line that was
only moved or indented anew. Translations and long links are left out; in tests only the length of the lines counts.

    python tools/style_check.py --base <commit>
"""
import argparse
import ast
import json
import re
import subprocess
import sys

from patch_coverage import changed, git

LINE_MAX, FUNCTION_MAX = 120, 80
ANNOTATIONS = "ANN001,ANN002,ANN003,ANN201,ANN202,ANN205,ANN206"   # not ANN204: __init__ and the like
LINK = re.compile(r"https?://\S+")
# card.js: entries of the German texts, “"English": "German",”, one or several on a line
TRANSLATION = re.compile(r'\s*(?:Object\.assign\(FOOODIE_DE, \{)?\s*"(?:[^"\\]|\\.)*":(?:\s*".*"[,\s]*(?:\}\);)?|\s*)')
# a method (also “Card.prototype.x = function”), a function of the file; one inside another function belongs to that one
JS_FUNCTION = re.compile(r"(  |)(?:[\w$]+\.prototype\.|static |async |function |const |[gs]et )*([\w$]+)"
                         r"(?: = (?:async )?(?:function )?)?\(.*\{(?:\s*//.*)?")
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


def functions(path: str, text: str) -> list[Function]:
    if path.endswith(".py"):
        return [(node.name, node.lineno, node.end_lineno or node.lineno) for node in ast.walk(ast.parse(text))
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    lines, out = text.split("\n"), []
    for first, line in enumerate(lines, 1):
        found = JS_FUNCTION.fullmatch(line)
        if found:                      # it ends at the first line that closes it at the same depth
            ends = (n for n, later in enumerate(lines[first:], first + 1) if later.startswith(found[1] + "}"))
            out.append((found[2], first, next(ends, len(lines))))
    return out


def not_annotated(text: str) -> list[tuple[int, str]]:
    """(line, message) for every missing annotation of a Python file."""
    run = subprocess.run([sys.executable, "-m", "ruff", "check", "--isolated", "--no-cache", "--ignore-noqa",
                          "--select", ANNOTATIONS, "--output-format", "json", "-"], input=text, capture_output=True,
                         encoding="utf-8")
    if run.returncode not in (0, 1):
        raise SystemExit("ruff failed: " + run.stderr.strip())
    return [(found["location"]["row"], found["message"]) for found in json.loads(run.stdout)]


def findings(path: str, text: str, before: str, added: set[int], removed: set[str]) -> list[tuple[int, str]]:
    """(line, what is wrong) for the added lines of a file; before: its text at the base."""
    lines = text.split("\n")
    fresh = {n for n in added if lines[n - 1].strip() not in removed}
    out = [(n, "%d characters, at most %d" % (len(lines[n - 1]), LINE_MAX)) for n in fresh
           if len(LINK.sub("", lines[n - 1])) > LINE_MAX
           and not (path.endswith(".js") and TRANSLATION.fullmatch(lines[n - 1]))]
    if "tests" in path.split("/"):
        return sorted(out)
    known = {name for name, _first, _last in functions(path, before)}
    everything = functions(path, text)
    # new: a name the file did not have, and mostly new lines (else it was only renamed)
    new = {first: (name, last - first + 1) for name, first, last in everything if first in fresh and name not in known
           and 2 * len(fresh.intersection(range(first, last + 1))) > last - first + 1}
    out += [(first, "%s has %d lines, at most %d" % (name, size, FUNCTION_MAX)) for first, (name, size) in new.items()
            if size > FUNCTION_MAX]
    if new and path.endswith(".py"):
        starts = [first for _name, first, _last in everything]
        out += [(n, message) for n, message in not_annotated(text) if max(s for s in starts if s <= n) in new]
    return sorted(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Style gate for what a pull request adds.")
    parser.add_argument("--base", required=True, help="the commit or branch the change is to be merged into")
    base = git_text("rev-parse", "--verify", "--end-of-options", parser.parse_args(argv).base + "^{commit}").strip()
    base = git_text("merge-base", base, "HEAD").strip()         # what was merged there since is not of this change
    diff = git_text("diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", base, "HEAD", "--",
                    ":/*.py", ":/*.js")
    there = set(git_text("ls-tree", "-r", "--full-tree", "--name-only", base).splitlines())
    removed, bad = removed_lines(diff), 0
    for path, added in sorted(changed(diff).items()):
        before = git_text("show", "%s:%s" % (base, path)) if path in there else ""
        for line, message in findings(path, git_text("show", "HEAD:" + path), before, added, removed):
            print("- %s:%d: %s" % (path, line, message))
            bad += 1
    print("\n%d findings." % bad if bad else "What this change adds keeps to the style.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
