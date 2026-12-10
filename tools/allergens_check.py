# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Are the official allergen lists still the ones the allergen groups (fooodie/allergens.py) are based on?

  python tools/allergens_check.py            compare the official pages with fooodie/allergens_sources.json
  python tools/allergens_check.py --update   write the snapshot from the current pages (after updating allergens.py)

Sources: EU Regulation (EU) No 1169/2011 Annex II (the newest consolidated version on EUR-Lex, in DE/EN/FR/ES/IT/NL),
the FDA list of major food allergens and Health Canada's priority food allergens.
Exit codes: 0 unchanged, 1 changed (or a page no longer has the expected layout), 2 a page could not be fetched
(also: an answer that is not the expected page at all, e.g. a robot check).
Run weekly by .github/workflows/allergens.yml – never in the normal checks, so they do not depend on outside sites.
"""
import argparse
import datetime as dt
import html
import http.client
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAPSHOT = os.path.join(ROOT, "fooodie", "allergens_sources.json")
EU_VERSIONS = "https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX:32011R1169"
EU_TEXT = "https://eur-lex.europa.eu/legal-content/%s/TXT/HTML/?uri=CELEX:%s"
EU_LANGUAGES = ("de", "en", "fr", "es", "it", "nl")
FDA = "https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies"
CANADA = "https://www.canada.ca/en/health-canada/services/food-allergies-intolerances/food-allergies.html"


class Unreachable(Exception):
    """A page could not be fetched (network, HTTP error) – nothing can be said about it."""


class Layout(Exception):
    """A page no longer looks as expected – someone has to look at it."""


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (fooodie allergen list check)",
                                               "Accept": "text/html", "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:  # nosec B310 – fixed https addresses
            return r.read().decode("utf-8", "replace")
    except (OSError, ValueError, http.client.HTTPException) as e:   # URLError/HTTPError/timeouts: OSError; cut off: IncompleteRead
        raise Unreachable("%s: %s" % (url, e)) from e


def text(page):
    """Plain text: no scripts, tags, EUR-Lex change markers (▼M2, ►C3 … ◄) or footnote numbers; single spaces."""
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", page)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = re.sub(r"[▼►]\s*[A-Z]+\d*|◄", " ", t)
    t = re.sub(r"\(\s*\d{1,3}\s*\)", " ", t)
    return " ".join(t.split())


def expect(page, marker, source):
    """A cookie/robot or error page instead of the source (HTTP 200 all the same): a retrieval problem, no list change.
    Only a page that is the source (its marker is there) can report a changed layout."""
    if marker.lower() not in page.lower() and marker.lower() not in text(page).lower():   # also “Food&nbsp;Allergies”
        raise Unreachable("%s: the answer is not the expected page (robot check or error page?)" % source)


def eu_version(page):
    """The newest consolidated version, e.g. "02011R1169-20250401"."""
    expect(page, "1169/2011", "EUR-Lex")
    found = sorted(set(re.findall(r"02011R1169-\d{8}", page)))
    if not found:      # the regulation's page, but its version links look different now
        raise Layout("EUR-Lex: no consolidated version of Regulation 1169/2011 listed")
    return found[-1]


def annex_ii(page, lang):
    """The 14 entries of Annex II, as plain text."""
    expect(page, "1169/2011", "EUR-Lex %s" % lang)
    m = re.search(r'(?s)id="anx_II".*?(?=<[^<>]*id="anx_III")', page)
    if not m:
        raise Layout("EUR-Lex %s: Annex II not found" % lang)
    t, entries, pos = " " + text(m.group(0)) + " ", [], 0
    starts = []
    for n in range(1, 15):
        i = t.find(" %d. " % n, pos)
        if i < 0:
            raise Layout("EUR-Lex %s: Annex II entry %d not found" % (lang, n))
        starts.append(i)
        pos = i + 1
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(t)
        entries.append(re.sub(r"^\d+\. ", "", t[i:end].strip()))
    if re.search(r" 15\. ", t[starts[-1]:]):
        raise Layout("EUR-Lex %s: Annex II has more than 14 entries" % lang)
    return entries


def fda(page):
    """FDA: “The major food allergens are milk, eggs, …, and sesame.” -> the list, lower case."""
    expect(page, "food allerg", "FDA")              # the page title: Food Allergies
    m = re.search(r"major food allergens are ([^.]+)\.", text(page), re.I)
    if not m:
        raise Layout("FDA: the list of major food allergens was not found")
    return [w.strip().lower() for w in re.split(r",\s*(?:and\s+)?|\s+and\s+", m.group(1)) if w.strip()]


def canada(page):
    """Health Canada: the list after “… priority allergens:” -> its items, lower case."""
    expect(page, "food allerg", "Health Canada")    # the page title: Food allergies
    m = re.search(r"(?is)priority (?:food )?allergens\s*:?\s*</[^>]+>.*?<ul[^>]*>(.*?)</ul>", page)
    if not m:
        raise Layout("Health Canada: the list of priority allergens was not found")
    return [text(li).lower() for li in re.findall(r"(?is)<li[^>]*>(.*?)</li>", m.group(1))]


def current(get=fetch):
    """-> (state, problems): what the pages say now; problems = [(kind, message)] for pages that failed."""
    state, problems = {}, []

    def part(name, work):
        try:
            state[name] = work()
        except (Unreachable, Layout) as e:
            problems.append(("unreachable" if isinstance(e, Unreachable) else "layout", str(e)))

    def eu():
        version = eu_version(get(EU_VERSIONS))
        return {"version": version, "annex_ii": {lang: annex_ii(get(EU_TEXT % (lang.upper(), version)), lang)
                                                 for lang in EU_LANGUAGES}}

    part("eu", eu)
    part("fda", lambda: fda(get(FDA)))
    part("canada", lambda: canada(get(CANADA)))
    return state, problems


def compare(old, new):
    """-> list of changes (readable) between the snapshot and what the pages say now (parts that were read)."""
    changes = []
    for name, now in new.items():
        before = old.get(name)
        if before is None:
            changes.append("%s: not in the snapshot yet – check it and run with --update" % name)
        elif name == "eu":
            if before["version"] != now["version"]:
                changes.append("EUR-Lex: new consolidated version %s (snapshot: %s)" % (now["version"], before["version"]))
            for lang, entries in now["annex_ii"].items():
                for n, (a, b) in enumerate(zip(before["annex_ii"].get(lang, []), entries, strict=False), 1):
                    if a != b:
                        changes.append("EUR-Lex %s Annex II no. %d changed:\n  was: %s\n  now: %s" % (lang, n, a, b))
                if len(before["annex_ii"].get(lang, [])) != len(entries):
                    changes.append("EUR-Lex %s: Annex II has %d entries (snapshot: %d)"
                                   % (lang, len(entries), len(before["annex_ii"].get(lang, []))))
        elif before != now:
            changes.append("%s list changed:\n  was: %s\n  now: %s" % (name, ", ".join(before), ", ".join(now)))
    return changes


def main(argv=None, get=fetch, snapshot=SNAPSHOT, out=print):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--update", action="store_true", help="write the snapshot from the current pages")
    args = ap.parse_args(argv)
    with open(snapshot, encoding="utf-8") as f:
        old = json.load(f)
    new, problems = current(get)
    if args.update:
        if problems:
            for _kind, msg in problems:
                out("Not updated – %s" % msg)
            return 2
        new["checked"] = dt.date.today().isoformat()
        with open(snapshot, "w", encoding="utf-8", newline="\n") as f:
            json.dump(new, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
        out("Snapshot written: %s" % snapshot)
        return 0
    changes = compare(old, new) + [msg for kind, msg in problems if kind == "layout"]
    for c in changes:
        out("CHANGED: " + c)
    for kind, msg in problems:
        if kind == "unreachable":
            out("NOT REACHABLE: " + msg)
    if changes:
        out("The official allergen lists changed: update fooodie/allergens.py (groups, names), then run "
            "python tools/allergens_check.py --update.")
        return 1
    if problems:
        out("Not every source could be fetched – nothing can be said about those (see above).")
        return 2
    out("Unchanged: EU Annex II %s, FDA, Health Canada." % new["eu"]["version"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
