# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""What's new (news.py) and the translated changelogs: every language has the same versions as CHANGELOG.md."""
import os
import re
import tempfile
import unittest
from unittest import mock

import news

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGUAGES = sorted(f[:-5] for f in os.listdir(os.path.join(APP, "languages")) if f.endswith(".json")) + ["de"]


def versions(path):
    with open(path, encoding="utf-8") as f:
        return re.findall(r"^## (\d+\.\d+\.\d+)", f.read(), re.M)


class Changelogs(unittest.TestCase):
    def test_every_language_has_every_version(self):
        english = versions(os.path.join(APP, "CHANGELOG.md"))
        self.assertTrue(english)
        for code in LANGUAGES:
            with self.subTest(code=code):
                self.assertEqual(versions(os.path.join(APP, "changelog", code + ".md")), english)

    def test_newest_entry_in_each_language(self):
        english = news.latest("en")
        for code in LANGUAGES:
            with self.subTest(code):
                n = news.latest(code)
                self.assertEqual((n["language"], n["version"], len(n["items"])), (code, english["version"], len(english["items"])))
                self.assertTrue(n["title"])


    def test_four_part_versions_and_long_dash(self):
        self.assertEqual(news._VERSION.match("## 0.9.0.2 – voice").group(1), "0.9.0.2")
        self.assertEqual(news._VERSION.match("## 0.9.0.1 — build").groups(), ("0.9.0.1", "build"))
        self.assertIsNone(news._VERSION.match("## Unreleased"))


class Latest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.d, "changelog"))
        with open(os.path.join(self.d, "CHANGELOG.md"), "w", encoding="utf-8") as f:
            f.write("# Changelog\n\nlinks\n\n## Unreleased\n- not yet\n\n## 1.2.0 – big one\n- **New:** first\n  continued\n"
                    "- second `code`\n\n  \n## 1.1.0\n- old\n")
        with open(os.path.join(self.d, "changelog", "de.md"), "w", encoding="utf-8") as f:
            f.write("## 1.2.0\n- erstes\n")

    def latest(self, language):
        with mock.patch.object(news, "HERE", self.d):
            return news.latest(language)

    def test_skips_unreleased_and_joins_continuation_lines(self):
        self.assertEqual(self.latest("en"), {"version": "1.2.0", "title": "big one", "language": "en",
                                             "items": ["**New:** first continued", "second `code`"],
                                             "groups": [{"title": "", "items": ["**New:** first continued", "second `code`"]}]})

    def test_language_file_without_title(self):
        self.assertEqual(self.latest("de"), {"version": "1.2.0", "title": "", "language": "de", "items": ["erstes"],
                                             "groups": [{"title": "", "items": ["erstes"]}]})

    def test_headings_become_groups(self):
        with open(os.path.join(self.d, "changelog", "fr.md"), "w", encoding="utf-8") as f:
            f.write("## 1.2.0\n### Vide\n### Liste\n  perdu\n- un\n  suite\n- deux\n### Plan\n  seul\n- trois\n")
        n = self.latest("fr")
        self.assertEqual(n["groups"], [{"title": "Liste", "items": ["un suite", "deux"]}, {"title": "Plan", "items": ["trois"]}])

    def test_unknown_or_odd_language_falls_back_to_english(self):
        for language in ("pt", None, "", "../x", "DE"):
            with self.subTest(language=language):
                self.assertEqual(self.latest(language)["language"], "en")

    def test_missing_file(self):
        with mock.patch.object(news, "HERE", os.path.join(self.d, "nothing")):
            self.assertEqual(news.latest("en"), {"version": None, "title": "", "items": [], "groups": [], "language": "en"})


if __name__ == "__main__":
    unittest.main()
