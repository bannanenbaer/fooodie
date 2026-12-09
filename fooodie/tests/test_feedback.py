# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""“Report a bug” / “Suggest an idea”: the GitHub link carries exactly four harmless values, nothing personal."""
import io
import json
import os
import pathlib
import shutil
import subprocess  # nosec B404 – runs node on our own card.js
import unittest
import urllib.parse
from unittest import mock

import ha

CARD = os.path.join(os.path.dirname(__file__), "..", "card.js")
NODE = shutil.which("node")


def card_functions():
    """The two link functions from card.js (from “const FOOODIE_ISSUES” up to the next function of the card)."""
    js = pathlib.Path(CARD).read_text(encoding="utf-8")
    a = js.index("const FOOODIE_ISSUES")
    return js[a:js.index("function fooodieLanguageName(", a)]


def run_node(code):
    out = subprocess.run([NODE, "-e", card_functions() + "\n" + code], capture_output=True, text=True, timeout=30, check=True)  # nosec B603
    return json.loads(out.stdout)


@unittest.skipUnless(NODE, "node not installed")
class IssueLink(unittest.TestCase):
    def link(self, kind, info):
        return run_node("console.log(JSON.stringify(fooodieIssueUrl(%s, %s)))" % (json.dumps(kind), json.dumps(info)))

    def test_bug_report_has_exactly_four_values(self):
        u = urllib.parse.urlsplit(self.link("bug", {"version": "0.8.2", "ha_version": "2026.12.0", "language": "de",
                                                     "browser": "Firefox on Linux"}))
        self.assertEqual((u.scheme, u.netloc, u.path), ("https", "github.com", "/bannanenbaer/fooodie/issues/new"))
        q = urllib.parse.parse_qs(u.query, keep_blank_values=True)
        self.assertEqual(q, {"template": ["bug_report.yml"], "version": ["0.8.2"], "ha_version": ["2026.12.0"],
                             "language": ["de"], "browser": ["Firefox on Linux"]})

    def test_idea_and_nothing_else_gets_through(self):
        info = {"version": "0.8.2&token=secret", "ha_version": "2026.12.0\n192.168.1.10", "language": "de#x",
                "browser": "Chrome on Windows?who=Alex", "who": "Alex", "token": "abc", "recipes": ["Lasagne"], "host": "homeassistant.local"}
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.link("idea", info)).query, keep_blank_values=True)
        self.assertEqual(set(q), {"template", "version", "ha_version", "language", "browser"})
        self.assertEqual(q["template"], ["feature_request.yml"])
        for v in q.values():
            self.assertNotRegex(v[0], r"[&=?#/:\n]")
        self.assertEqual(q["version"], ["0.8.2tokensecret"])        # characters stripped, nothing added as a parameter
        self.assertEqual(len(q["browser"][0]) <= 40, True)

    def test_empty_values_stay_empty(self):
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.link("bug", {})).query, keep_blank_values=True)
        self.assertEqual(q, {"template": ["bug_report.yml"], "version": [""], "ha_version": [""], "language": [""], "browser": [""]})

    def test_browser_in_two_words(self):
        agents = {
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36 Edg/131.0": "Edge on Windows",
            "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0": "Firefox on Linux",
            "Mozilla/5.0 (iPad; CPU OS 18_1 like Mac OS X) AppleWebKit/605.1.15 Version/18.1 Mobile/15E148 Safari/604.1": "Safari on iPadOS",
            "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Home Assistant/2024.12": "HA app on iOS",
            "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36": "Chrome on Android",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15": "Safari on macOS",
            "Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36 OPR/115.0": "Opera on ChromeOS",
            "curl/8.0": "Other browser",
        }
        got = run_node("console.log(JSON.stringify(%s.map(fooodieBrowser)))" % json.dumps(list(agents)))
        self.assertEqual(got, list(agents.values()))


class Versions(unittest.TestCase):
    def setUp(self):
        ha._versions.clear()

    def tearDown(self):
        ha._versions.clear()

    def test_without_supervisor_empty(self):
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": ""}):
            self.assertEqual(ha.versions(), {"version": "", "ha_version": ""})

    def test_from_supervisor_and_cached(self):
        answer = io.BytesIO(json.dumps({"data": {"version": "0.8.2", "options": {"secret": "x"}}}).encode())
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), \
                mock.patch("urllib.request.urlopen", return_value=answer) as get, \
                mock.patch("ha.call", return_value={"version": "2026.12.0", "location_name": "Home"}):
            self.assertEqual(ha.versions(), {"version": "0.8.2", "ha_version": "2026.12.0"})
            self.assertEqual(ha.versions(), {"version": "0.8.2", "ha_version": "2026.12.0"})
        self.assertEqual(get.call_count, 1)

    def test_ha_version_retried_on_its_own(self):
        def answer(*_a, **_k):
            return io.BytesIO(json.dumps({"data": {"version": "0.8.2"}}).encode())

        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), mock.patch("urllib.request.urlopen", side_effect=answer) as get:
            with mock.patch("ha.call", side_effect=OSError("HA starting")):
                self.assertEqual(ha.versions(), {"version": "0.8.2", "ha_version": ""})
            with mock.patch("ha.call", return_value={"version": "2026.12.0"}):
                self.assertEqual(ha.versions(), {"version": "0.8.2", "ha_version": "2026.12.0"})
        self.assertEqual(get.call_count, 1)

    def test_only_plain_version_numbers(self):
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), \
                mock.patch("urllib.request.urlopen", side_effect=OSError("down")), \
                mock.patch("ha.call", return_value={"version": "2026.12 <script>"}):
            self.assertEqual(ha.versions(), {"version": "", "ha_version": ""})
        with mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "t"}), \
                mock.patch("urllib.request.urlopen", side_effect=OSError("down")), \
                mock.patch("ha.call", side_effect=OSError("down")):
            self.assertEqual(ha.versions(), {"version": "", "ha_version": ""})


class Translated(unittest.TestCase):
    TEXTS = ["Feedback", "🐞 Report a bug", "💡 Suggest an idea", "Please add logs yourself and remove personal data first."]

    def test_all_built_in_languages(self):
        js = pathlib.Path(CARD).read_text(encoding="utf-8")
        for t in self.TEXTS:
            with self.subTest(t):
                self.assertIn(json.dumps(t, ensure_ascii=False) + ":", js)
        folder = os.path.join(os.path.dirname(__file__), "..", "languages")
        for name in os.listdir(folder):
            with self.subTest(name):
                d = json.loads(pathlib.Path(os.path.join(folder, name)).read_text(encoding="utf-8"))
                for t in self.TEXTS:
                    self.assertTrue(d.get(t), (name, t))


if __name__ == "__main__":
    unittest.main()
