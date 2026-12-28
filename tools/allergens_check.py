# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Are the official allergen lists still the ones the allergen groups (fooodie/allergens.py) are based on?

  python tools/allergens_check.py            compare the official pages with fooodie/allergens_sources.json
  python tools/allergens_check.py --update   write the snapshot from the current pages (after updating allergens.py)

Sources: EU Regulation (EU) No 1169/2011 Annex II (the newest consolidated version, in DE/EN/FR/ES/IT/NL, from the open
data service of the EU Publications Office, which is made for programs: EUR-Lex answers them with a robot check), the
FDA list of major food allergens and Health Canada's priority food allergens.
Exit codes: 0 unchanged, 1 changed (or a page no longer has the expected layout), 2 a page could not be fetched
(also: an answer that is not the expected page at all, e.g. a robot check, or one older than the snapshot).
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
import urllib.parse
import urllib.request
from collections.abc import Callable
from typing import IO

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAPSHOT = os.path.join(ROOT, "fooodie", "allergens_sources.json")
EU_VERSIONS = "https://publications.europa.eu/webapi/rdf/sparql?" + urllib.parse.urlencode({
    "format": "application/sparql-results+json",
    "query": "PREFIX owl: <http://www.w3.org/2002/07/owl#> "
             "PREFIX cdm: <http://publications.europa.eu/ontology/cdm#> "
             "SELECT DISTINCT ?celex WHERE { "
             "?law owl:sameAs <http://publications.europa.eu/resource/celex/32011R1169> . "
             "?version cdm:act_consolidated_based_on_resource_legal ?law ; owl:sameAs ?celex . "
             'FILTER(CONTAINS(STR(?celex), "/celex/02011R1169-")) }'})
# asked for by name: for “anything” the EU service may send a short description instead of the law
VERSIONS_AS, PAGES_AS = "application/sparql-results+json", "application/xhtml+xml, text/html;q=0.9"
EU_ASKED = 10
EU_TEXT = "https://publications.europa.eu/resource/celex/%s.%s"
EU_LANGUAGES = {"de": "DEU", "en": "ENG", "fr": "FRA", "es": "SPA", "it": "ITA", "nl": "NLD"}
FDA = "https://www.fda.gov/food/nutrition-food-labeling-and-critical-foods/food-allergies"
CANADA = "https://www.canada.ca/en/health-canada/services/food-allergies-intolerances/food-allergies.html"


class Unreachable(Exception):
    """A page could not be fetched (network, HTTP error) – nothing can be said about it."""


class Outdated(Unreachable):
    """A service answered, but only with a state older than the snapshot – this says nothing about today's lists."""


class Layout(Exception):
    """A page no longer looks as expected – someone has to look at it."""


class OnlyHttps(urllib.request.HTTPRedirectHandler):
    """The EU service sends on to http addresses; the pages are there over https, too, where nobody can change them."""

    def redirect_request(self, req: urllib.request.Request, fp: IO[bytes], code: int, msg: str,
                         headers: http.client.HTTPMessage, newurl: str) -> urllib.request.Request | None:
        newurl = re.sub("^http:", "https:", newurl)
        if not newurl.startswith("https:"):
            return None                  # not followed: an HTTPError
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (fooodie allergen list check)",
                                               "Accept": VERSIONS_AS if url == EU_VERSIONS else PAGES_AS,
                                               "Accept-Language": "en"})
    try:
        with urllib.request.build_opener(OnlyHttps).open(req, timeout=60) as r:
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
    expect(page, '"bindings"', "EU Publications Office")
    found = sorted(set(re.findall(r"02011R1169-\d{8}", page)))
    if not found:      # an answer to the question, but without the versions
        raise Layout("EU Publications Office: no consolidated version of Regulation 1169/2011 listed")
    return found[-1]


def newest_version(get: Callable[[str], str], say: Callable[[str], object]) -> str:
    """eu_version() of several answers: some servers behind this address know only older versions (in December 2026
    about four answers of ten). An answer that cannot be read does not count, unless there is no other;
    say() tells how many there were."""
    versions: list[str] = []
    failed: list[Exception] = []
    for _ask in range(EU_ASKED):
        try:
            versions.append(eu_version(get(EU_VERSIONS)))
        except (Unreachable, Layout) as e:
            failed.append(e)
    if not versions:       # a page that looks different needs somebody to look, whatever the last answer was
        raise next((e for e in failed if isinstance(e, Layout)), failed[-1])
    if failed:
        say("Note: %d of %d answers about the newest EU version could not be read, last: %s"
            % (len(failed), EU_ASKED, failed[-1]))
    return max(versions)


def annex_ii(page, lang):
    """The 14 entries of Annex II, as plain text."""
    expect(page, "1169/2011", "EU %s" % lang)
    m = re.search(r'(?s)id="anx_II".*?(?=<[^<>]*id="anx_III")', page)
    if not m:
        raise Layout("EU %s: Annex II not found" % lang)
    t, entries, pos = " " + text(m.group(0)) + " ", [], 0
    starts = []
    for n in range(1, 15):
        i = t.find(" %d. " % n, pos)
        if i < 0:
            raise Layout("EU %s: Annex II entry %d not found" % (lang, n))
        starts.append(i)
        pos = i + 1
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(t)
        entries.append(re.sub(r"^\d+\. ", "", t[i:end].strip()))
    if re.search(r" 15\. ", t[starts[-1]:]):
        raise Layout("EU %s: Annex II has more than 14 entries" % lang)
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
    # the lists right behind the sentence, up to “Learn more:” (about something else); anything new between: look
    m = re.search(r"(?is)priority\s+(?:food\s+)?allergens\s*:?\s*</[^>]+>\s*"
                  r"((?:<([uo]l)\b[^>]*>(?:(?!</?[uo]l\b).)*</\2>\s*)+)<p[^>]*>\s*Learn\s+more\s*:?\s*</p>",
                  re.sub(r"(?s)<!--.*?-->", " ", page))
    # each word between the lists' tags counts, also one outside an item or in an item nobody closed
    items = [text(li).lower() for li in re.split(r"(?i)</?(?:li|[uo]l)\b[^>]*>", m.group(1)) if text(li)] if m else []
    if not items:
        raise Layout("Health Canada: the list of priority allergens was not found")
    return [re.sub(r"\s*\(\s*list\s*\)$", "", item) for item in items]         # “Tree nuts (list)”


def current(get=fetch, known="", say=print):
    """-> (state, problems): what the pages say now; problems = [(class of the error, message)] for pages that failed.
    known: the version of the EU regulation in the snapshot. say: prints a note that is no problem."""
    state, problems = {}, []

    def part(name, work):
        try:
            state[name] = work()
        except (Unreachable, Layout) as e:
            problems.append((type(e), str(e)))

    def eu():
        version = newest_version(get, say)
        if version < known:
            raise Outdated("EU Publications Office: up to %s, the snapshot has %s" % (version, known))
        return {"version": version, "annex_ii": {lang: annex_ii(get(EU_TEXT % (version, code)), lang)
                                                 for lang, code in EU_LANGUAGES.items()}}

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
                changes.append("EU: new consolidated version %s (snapshot: %s)" % (now["version"], before["version"]))
            for lang, entries in now["annex_ii"].items():
                for n, (a, b) in enumerate(zip(before["annex_ii"].get(lang, []), entries, strict=False), 1):
                    if a != b:
                        changes.append("EU %s Annex II no. %d changed:\n  was: %s\n  now: %s" % (lang, n, a, b))
                if len(before["annex_ii"].get(lang, [])) != len(entries):
                    changes.append("EU %s: Annex II has %d entries (snapshot: %d)"
                                   % (lang, len(entries), len(before["annex_ii"].get(lang, []))))
        elif sorted(before) != sorted(now):       # only in another order: the same list
            changes.append("%s list changed:\n  was: %s\n  now: %s" % (name, ", ".join(before), ", ".join(now)))
    return changes


def main(argv=None, get=fetch, snapshot=SNAPSHOT, out=print):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--update", action="store_true", help="write the snapshot from the current pages")
    args = ap.parse_args(argv)
    with open(snapshot, encoding="utf-8") as f:
        old = json.load(f)
    new, problems = current(get, old.get("eu", {}).get("version", ""), out)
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
    changes = compare(old, new)
    for c in changes:
        out("CHANGED: " + c)
    for kind, msg in problems:
        out({Unreachable: "NOT REACHABLE: ", Outdated: "SERVICE GIVES AN OUTDATED STATE: ",
             Layout: "PAGE LOOKS DIFFERENT: "}[kind] + msg)
    if any(kind is Layout for kind, _msg in problems):
        out("Compare the list on the page itself with fooodie/allergens_sources.json, then make this script read "
            "the page again.")
    if changes:
        out("The official allergen lists changed: update fooodie/allergens.py (groups, names), then run "
            "python tools/allergens_check.py --update.")
    if changes or any(kind is Layout for kind, _msg in problems):
        return 1
    if problems:
        out("Not every source could be fetched as it is today – nothing can be said about those (see above).")
        return 2
    out("Unchanged: EU Annex II %s, FDA, Health Canada." % new["eu"]["version"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
