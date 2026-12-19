# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Patch coverage gate for CI: every changed line of a pull request that coverage.py measures is run by the tests, and
every branch that starts on a changed line is taken both ways. Reads the JSON report of coverage.py and git's diff.

    python tools/patch_coverage.py fooodie/coverage.json --base <sha> --prefix fooodie/
"""
import argparse
import json
import re
import shutil
import subprocess
import sys

HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
NO_COMMIT = "0" * 40                   # GitHub's "before" of a push that created the branch
SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")   # only a commit id is passed to git, never an option


def git(*args):
    exe = shutil.which("git")
    if not exe:
        raise SystemExit("git not found")
    return subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8")


def changed(diff):
    """{path: set of line numbers in the new file} from a unified diff made with -U0."""
    out: dict[str, set[int]] = {}
    path, header = None, False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            path, header = None, True                               # a file's header lines up to its first hunk
        elif header and line.startswith("+++ "):
            name = line[4:].rstrip("\t")                            # git ends a name with a space in it with a tab
            if name.startswith('"'):                                # a quoted name (tab, quote, backslash in it)
                raise SystemExit("File name git had to quote, not checked: " + name)
            path = name[2:] if name.startswith("b/") else None      # +++ /dev/null: the file was deleted
        elif line.startswith("@@"):
            header = False                    # inside a hunk "+++ x" is an added line "++ x", never a file name
            m = HUNK.match(line)
            if path and m:
                start, count = int(m.group(1)), int(m.group(2) or 1)    # ",0": lines only removed here
                out.setdefault(path, set()).update(range(start, start + count))
    return out


def uncovered(report, lines, prefix=""):
    """(number of changed lines that are measured, [(path, missing lines, lines whose branches are not all taken)])."""
    measured, bad = 0, []
    for name, f in sorted(report["files"].items()):
        new = lines.get(prefix + name.replace("\\", "/"), set())
        measured += len(new & (set(f["executed_lines"]) | set(f["missing_lines"])))
        miss = sorted(new.intersection(f["missing_lines"]))
        arcs = sorted({a for a, _ in f.get("missing_branches", []) if a in new})
        if miss or arcs:
            bad.append((prefix + name.replace("\\", "/"), miss, arcs))
    return measured, bad


def base_known(base):
    return bool(SHA.fullmatch(base)) and base != NO_COMMIT and git("cat-file", "-e", base + "^{commit}").returncode == 0


def git_diff(base, prefix):
    r = git("-c", "core.quotePath=false", "diff", "-U0", "--no-color", "--no-ext-diff", base, "HEAD", "--", prefix or ".")
    if r.returncode:
        raise SystemExit("git diff failed: " + r.stderr.strip())
    return r.stdout


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("report")
    a.add_argument("--base", default="", help="the commit to compare with (the base of the pull request)")
    a.add_argument("--prefix", default="", help="where the report's paths are, seen from the repository (fooodie/)")
    a.add_argument("--missing-base-ok", action="store_true",
                   help="pass when there is no base to compare with (a push that created a branch or rewrote it)")
    args = a.parse_args(argv)
    if not base_known(args.base):
        print("No base commit to compare with (%s)." % (args.base or "none"))
        return 0 if args.missing_base_ok else 1
    with open(args.report, encoding="utf-8") as f:
        report = json.load(f)
    if not report.get("meta", {}).get("branch_coverage"):
        print("The report has no branch coverage (coverage run --branch).", file=sys.stderr)
        return 1
    measured, bad = uncovered(report, changed(git_diff(args.base, args.prefix)), args.prefix)
    print("Changed lines measured: %d" % measured)
    for path, miss, arcs in bad:
        parts = (["lines not run: " + ", ".join(map(str, miss))] if miss else []) + \
                (["branches not taken both ways from line: " + ", ".join(map(str, arcs))] if arcs else [])
        print("%s – %s" % (path, "; ".join(parts)))
    if bad:
        print("Changed lines without tests.", file=sys.stderr)
        return 1
    print("Every changed line and branch is covered.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
