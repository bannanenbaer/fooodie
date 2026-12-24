# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The timer of a cooking step (card.js fooodieStepMinutes): minutes or hours in six languages, run in node."""
import json
import os
import re
import shutil
import subprocess  # nosec B404 – runs node on our own card.js
import unittest

CARD = os.path.join(os.path.dirname(__file__), "..", "card.js")
NODE = shutil.which("node")

CASES = {
    "10–15 Minuten köcheln": 10,                       # a range: the lower value
    "Bake for 20 minutes.": 20,
    "cuire 1 heure": 60,
    "2 uur laten rusten": 120,
    "Dejar reposar 2 horas": 120,
    "Bake for 1 hour and 30 minutes.": 90,
    "1 Stunde 30 Minuten garen": 90,
    "Bake for 1 h 30 min": 90,
    "Bake for 1 hr. 30 min.": 90,
    "Bake for 1 hour and 20–30 minutes.": 80,
    "Bake for 1 hour. 10 minutes before the end, add cheese.": 60,   # a new sentence
    "Add 2 oranges.": 0,                               # no unit as part of a word
    "Dejar reposar 1/2 hora.": 0,                      # a fraction: no timer rather than a wrong one
    "Simmer for 1 / 2 hour.": 0,
    "Simmer for 1⁄2 hour.": 0,
    "Simmer for 1∕2 hour.": 0,
    "Simmer for 1 ⁄ 2 hour.": 0,                       # each slash with spaces, too
    "Simmer for 1 ∕ 2 hour.": 0,
    "Bake for 1.5–2 hours.": 0,                        # a range with a fraction
    "Leave for 1½–2 hours.": 0,
    "Rest 1–2 hours.": 60,
    "Let rise for 1.5 hours.": 0,
    "Salt and pepper.": 0,
}


@unittest.skipUnless(NODE, "node not installed")
class StepMinutes(unittest.TestCase):
    def test_cases(self):
        with open(CARD, encoding="utf-8") as f:
            source = re.search(r"^function fooodieStepMinutes\(text\) \{.*?^\}$", f.read(), re.M | re.S).group(0)
        script = source + "\nconsole.log(JSON.stringify(%s.map(fooodieStepMinutes)));" % json.dumps(list(CASES))
        out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, encoding="utf-8", check=True)  # nosec B603
        self.assertEqual(dict(zip(CASES, json.loads(out.stdout), strict=True)), CASES)


if __name__ == "__main__":
    unittest.main()
