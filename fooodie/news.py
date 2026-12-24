# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""What's new: the changelog entry of the newest version in the person's language.

Admins see it once after an update. The English changelog is CHANGELOG.md (Home Assistant shows that one on the app's
page); the translations live in changelog/<code>.md. A language without its own file gets the English text.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
_VERSION = re.compile(r"^## (\d+(?:\.\d+){2,3})(?:\s+[–—-]\s+(.*))?$")


def _file(language):
    """-> (path, language actually used). The path is picked from the files that exist, never built from the request."""
    folder = os.path.join(HERE, "changelog")
    try:
        present = {f[:-3]: os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".md")}
    except OSError:
        present = {}
    if language != "en" and language in present:
        return present[language], language
    return os.path.join(HERE, "CHANGELOG.md"), "en"


def latest(language=None):
    """The first numbered version in the changelog -> {version, title, items, groups, language}; items are short Markdown
    (only **bold** and `code`), groups the same ones under their headings (“### …”; before the
    first one: ""). "## Unreleased" and other headings without a version number are skipped."""
    path, used = _file(language)
    out = {"version": None, "title": "", "items": [], "groups": [], "language": used}
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        return out
    inside = False
    for line in lines:
        m = _VERSION.match(line)
        if line.startswith("## "):
            if inside:
                break
            if m:
                inside = True
                out["version"], out["title"] = m.group(1), (m.group(2) or "").strip()
            continue
        if not inside or not line.strip():
            continue
        if line.startswith("### "):
            out["groups"].append({"title": line[4:].strip(), "items": []})
        elif line.startswith("- "):
            if not out["groups"]:
                out["groups"].append({"title": "", "items": []})
            out["items"].append(line[2:].strip())
            out["groups"][-1]["items"].append(out["items"][-1])
        elif line.startswith(" ") and out["groups"] and out["groups"][-1]["items"]:
            out["items"][-1] += " " + line.strip()          # continuation line of the same item (none right below a heading)
            out["groups"][-1]["items"][-1] = out["items"][-1]
    out["groups"] = [g for g in out["groups"] if g["items"]]
    return out
