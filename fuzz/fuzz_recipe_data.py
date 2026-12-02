# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fuzz test: recipe data from web pages (schema.org JSON-LD) must never crash the import.

Run locally:  pip install atheris  &&  python fuzz/fuzz_recipe_data.py -max_total_time=60
"""
import os
import sys

import atheris

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fooodie"))
os.environ.setdefault("FOOODIE_LANGUAGE", "de")

with atheris.instrument_imports():
    import recipe_import as ri


def test_one_input(data):
    text = data.decode("utf-8", errors="replace")
    r = ri.off_jsonld([text])
    if r is not None:
        assert isinstance(r, dict)
        ri.complete(r)
    ri.steps_clean(text.splitlines())


if __name__ == "__main__":
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()
