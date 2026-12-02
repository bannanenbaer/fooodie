# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Test coverage gate for CI: separate minimums for lines and branches (OpenSSF Best Practices, gold level:
90 % of the statements and 80 % of the branches). Reads the JSON report of coverage.py.

    python tools/coverage_check.py fooodie/coverage.json --lines 90 --branches 80
"""
import argparse
import json
import sys


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("report")
    a.add_argument("--lines", type=float, default=90.0)
    a.add_argument("--branches", type=float, default=80.0)
    args = a.parse_args(argv)
    with open(args.report, encoding="utf-8") as f:
        t = json.load(f)["totals"]
    lines = 100.0 * t["covered_lines"] / max(1, t["num_statements"])
    branches = 100.0 * t["covered_branches"] / max(1, t["num_branches"])
    print("Line coverage:   %.2f %% (minimum %.0f %%)" % (lines, args.lines))
    print("Branch coverage: %.2f %% (minimum %.0f %%)" % (branches, args.branches))
    if lines < args.lines or branches < args.branches:
        print("Test coverage below the minimum.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
