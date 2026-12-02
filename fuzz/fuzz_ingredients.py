# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fuzz test: ingredient lines from any recipe must never crash the shopping list.

Run locally:  pip install atheris  &&  python fuzz/fuzz_ingredients.py -max_total_time=60
"""
import os
import sys

import atheris

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fooodie"))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")

with atheris.instrument_imports():
    import ingredients


def test_one_input(data):
    lines = data.decode("utf-8", errors="replace").splitlines()[:30]
    entries = []
    for line in lines:
        for entry in ingredients.split(line):
            assert isinstance(entry, dict)
            entries.append(entry)
    ingredients.summarize(entries)


if __name__ == "__main__":
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()
