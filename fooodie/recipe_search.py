# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""When the AI plan lacks matching recipes: search the web and import the best-rated one.

Flow (own thread, takes a few minutes):
1. Dish ideas from the AI (matching the day: simple/cheap on weekdays, vegetarian, fish …), otherwise from a list.
2. Search: Google via Gemini (if a Gemini key is set), otherwise DuckDuckGo.
3. Read every result page: only real recipes (schema.org/Recipe) with a rating; not Chefkoch, REWE, EDEKA.
4. Import the best-rated one (stars, weighted by the number of ratings), then fill the empty days.
"""
import html
import http.client
import json
import random
import re
import unicodedata
import runtime
import threading
import time
import urllib.parse
import urllib.request
from collections.abc import Callable

import classify
import ai
import net
import plan
import recipe_import
import db as db
from i18n import _

SKIP = ("chefkoch.", "rewe.de", "edeka.de", "youtube.", "pinterest.", "instagram.", "facebook.", "tiktok.",
             "amazon.", "ebay.")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
IDEAS = {
    "weekday": ['Vegetable stir-fry with rice', "Nudelauflauf", 'Lentil dal', 'Chicken and rice pan', "Kartoffelsuppe",
                "Gnocchi-Pfanne", "Shakshuka", 'Chili sin carne', 'Fried potatoes with fried egg', 'Tortellini in cream sauce',
                'Minced meat and leek soup', 'Vegetable curry', 'Savoury pancakes', 'Potato and vegetable traybake',
                "Spinat-Lasagne", 'Rice pan with vegetables', 'Pasta with broccoli', 'Chicken wraps'],
    "vegetarian": ['Vegetable curry', 'Lentil dal', 'Cheese spaetzle', 'Vegetable lasagne', 'Potato and spinach bake',
                    'Pasta with tomato cream sauce', 'Vegetable soup', "Shakshuka", 'Chickpea curry', 'Roast vegetables with feta'],
    "fish": ['Homemade fish fingers', 'Salmon with roast vegetables', 'Pollock with potatoes', 'Fish pan with rice',
              'Pasta with tuna', 'Fried fish with potato salad'],
    "weekend": ["Schweinebraten", "Rinderrouladen", "Lasagne", 'Oven-baked chicken legs', 'Goulash',
                   'Schnitzel with potato salad', "Hackbraten", 'Baked potatoes with quark'],
}


def _not_set(url, who):
    raise RuntimeError("recipe_search.import_recipe is not set")


import_recipe: Callable[[str, str], int] = _not_set       # set by server.py: (url, who) -> import job
report: Callable[[str, str], None] | None = None           # set by server.py: (title, text) -> message to HA
running: dict[str, float] = {}            # date -> start time (for the display “searching …”)
_lock = threading.Lock()


def _kind(b):
    return "fish" if b.get("fish") else ("vegetarian" if b.get("vegetarian") else ("weekday" if b.get("weekday") else "weekend"))


def _plain(t):
    """A dish name as it is compared: one Unicode form, case folded, “Lentil-Dal  ” the same as “lentil dal”."""
    return re.sub(r"[\W_]+", " ", unicodedata.normalize("NFKC", t).casefold()).strip()


def ideas(b, n=4):
    """Dish ideas for a day. The AI first, otherwise the list. Known titles are left out (titles from web pages only through
    ai.page_text, so one page cannot steer the next search, scan 2026-12-19 F22)."""
    title = [r["title"] for r in db.rows("SELECT title FROM recipes WHERE status='ok'")]
    wish = [_('main dish for a family of 3')]
    if b.get("weekday"):
        wish.append(_('everyday: at most 40 minutes, easy, inexpensive ingredients'))
    if b.get("vegetarian"):
        wish.append("vegetarian")
    if b.get("fish"):
        wish.append(_('with fish'))
    if b.get("without"):
        wish.append(_('not with %s as the main ingredient') % _(' or ').join(b["without"]))
    shown = [ai.page_text(t, 120) for t in title]
    # not a title that exists; the prompt leaves out web titles that read like instructions, so the AI may suggest
    # one of them in other words: nothing that is part of such a title either – whole words only ("Dal" is part of
    # "Dal: quick", not of "Dalmatian stew: quick"). The same rules for the AI's ideas and the list's
    plain = [_plain(t) for t in title]
    known = set(plain)
    hidden = [t for t, x in zip(plain, shown, strict=True) if not x]

    def fresh(g):
        p = _plain(g)
        return bool(p) and p not in known and not any(re.search(r"(?<!\w)%s(?!\w)" % re.escape(p), t) for t in hidden)

    def once(dishes):
        """Each dish once, however it is written ("Lentil dal", "lentil-dal")."""
        out, seen = [], set()
        for g in dishes:
            p = _plain(g)
            if p not in seen:
                seen.add(p)
                out.append(g)
        return out

    try:
        a, _x = ai.question_json(
            _('Suggest %d different dish names (just the name, e.g. "Lentil dal"): %s. Not these (already exist): %s. Answer only as JSON: '
              '{"dishes": ["..."]}') % (
                n, "; ".join(wish), "; ".join([x for x in shown if x][:150])), check=ai.has("dishes"))
        new = [str(g).strip() for g in (a or {}).get("dishes") or [] if 3 <= len(str(g).strip()) <= 60]
        new = once([g for g in new[:3 * n] if fresh(g)])
    except (RuntimeError, AttributeError, TypeError):      # AI not reachable, or an answer of another shape
        new = []
    if len(new) < 2:
        # the list is stricter: no dish that is part of any title (a similar recipe exists already) – which covers
        # what fresh() checks as well
        items = [g for g in IDEAS[_kind(b)] if _plain(g) and not any(_plain(g) in t for t in plain)]
        random.shuffle(items)
        new = once(new + items)
    return new[:n]


def _fetch(url, timeout=20):
    """Fetch a page – through the network guard: nothing in the local network, not even via a redirect."""
    import net
    content, _field_type, end_date = net.fetch(url, {"User-Agent": UA, "Accept-Language": "de-DE,de;q=0.9"}, timeout=timeout, max_bytes=3_000_000)
    return end_date, content.decode("utf-8", "replace")


def ddg_left(question):
    _, page = _fetch("https://html.duckduckgo.com/html/?q=" + urllib.parse.quote_plus(question))
    left = []
    for h in re.findall(r'class="result__a" href="([^"]+)"', page):
        h = html.unescape(h)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(h).query)
        u = (q.get("uddg") or [h])[0]
        if u.startswith("http") and u not in left:
            left.append(u)
    return left


def do_search(dish):
    """-> links to recipe pages (Google via Gemini, otherwise DuckDuckGo)."""
    left = []
    if ai.gemini_key():
        with runtime.keep_going():
            left = ai.google_left(_('Find well-rated recipes for “%s” (recipe pages with star ratings).') % dish)
    if not left:
        left = ddg_left(_('%s recipe') % dish)
    return left


def rating(url):
    """Read a recipe page -> {url, title, stars, votes, minutes, ingredients} or None (no recipe / blocked)."""
    if any(a in url for a in SKIP) and "vertexaisearch" not in url:
        return None
    try:
        target, page = _fetch(url)
    except (OSError, ValueError, http.client.HTTPException):
        return None
    if any(a in target for a in SKIP):
        return None
    for block in recipe_import.ld_json_blocks(page):
        try:
            r = recipe_import.search_recipe(json.loads(block, strict=False))
        except ValueError:
            continue
        if not r:
            continue
        ag = r.get("aggregateRating") or {}
        if isinstance(ag, list):
            ag = ag[0] if ag else {}
        try:
            value = float(str(ag.get("ratingValue") or 0).replace(",", "."))
            best = float(str(ag.get("bestRating") or 5).replace(",", ".")) or 5
            votes = int(float(str(ag.get("ratingCount") or ag.get("reviewCount") or 0)))
        except (TypeError, ValueError):
            value, best, votes = 0, 5, 0
        ingr = r.get("recipeIngredient") or []
        return {"url": target.split("#")[0], "title": recipe_import.plain_text(r.get("name")), "stars": round(value * 5 / best, 2),
                "votes": votes, "minutes": recipe_import.minutes_of(r.get("totalTime")) or recipe_import.minutes_of(r.get("cookTime")),
                "ingredients": [recipe_import.plain_text(z) for z in (ingr if isinstance(ingr, list) else [ingr])]}
    return None


def points(k):
    """Stars, weighted by the number of ratings (few votes count less)."""
    return (k["votes"] * k["stars"] + 10 * 3.5) / (k["votes"] + 10)


def fits(k, b):
    if not k or not k["title"] or len(k["ingredients"]) < 3 or k["stars"] <= 0:
        return False
    if db.one("SELECT 1 FROM recipes WHERE source=? OR lower(title)=lower(?)", k["url"], k["title"]):
        return False
    e = classify.estimate({"title": k["title"], "ingredients": k["ingredients"], "minutes": k["minutes"]})
    if e["kind"] != "main":
        return False
    if b.get("weekday"):
        if k["minutes"] and k["minutes"] > 50:
            return False
        if e["cost"] == "expensive":
            return False
    if b.get("vegetarian") and classify.MEAT.search(" ".join(k["ingredients"])):
        return False
    return True


def best_for(b, tries=3):
    """Find a recipe for the need b -> best hit or None."""
    seen = set()
    for dish in ideas(b, tries):
        hits = []
        for u in do_search(dish)[:8]:
            if u in seen:
                continue
            seen.add(u)
            k = rating(u)
            if fits(k, b):
                hits.append(k)
        if hits:
            return max(hits, key=points)
    return None


MAX_RUNNING = 8
MAX_PER_DAY = 30          # searched days per 24 hours – repeated clicks must not burn the search/AI quota without end
_started: list[float] = []             # start times of searched days (last 24 hours)
_jobs = [0]               # running search jobs


def launch(who, start, days, needed):
    """needed: [{date, weekday, vegetarian, fish}] for the days on which nothing suitable was there."""
    with _lock:
        now = time.time()
        _started[:] = [t for t in _started if now - t < 86400]
        free = max(0, min(MAX_RUNNING - len(running), MAX_PER_DAY - len(_started)))   # searches cost money: few at a time
        if runtime.integration() and _jobs[0]:
            free = 0        # integration: a job waits up to 30 minutes in the small worker pool – one at a time
        needed = [b for b in needed if b["date"] not in running][:free]
        for b in needed:
            running[b["date"]] = now
            _started.append(now)
        if needed:
            _jobs[0] += 1
    if needed and not runtime.spawn_or(lambda: _never_ran(needed, now), _expiry, who, start, days, needed):
        return []
    return [b["date"] for b in needed]


def _finished(needed):
    with _lock:
        for b in needed:
            running.pop(b["date"], None)
        _jobs[0] = max(0, _jobs[0] - 1)


def _never_ran(needed, started):
    """No worker took the job: nothing was searched, so its days do not count for MAX_PER_DAY either."""
    _finished(needed)
    with _lock:
        for _b in needed:
            if started in _started:
                _started.remove(started)


def _wait(jobs, until):
    while time.time() < until:
        st = [(db.one("SELECT status, recipe_id FROM imports WHERE id=?", j) or {}) for j in jobs]
        if all(s.get("status") in ("done", "error") for s in st):
            return [s["recipe_id"] for s in st if s.get("status") == "done" and s.get("recipe_id")]
        time.sleep(10)
    return []


def _expiry(who, start, days, needed):
    new, jobs = [], []
    try:
        with runtime.keep_going():
            for b in needed:
                with runtime.keep_going():
                    k = best_for(b)
                    if k:                    # an address the import refuses ends this day only, not the whole search
                        jobs.append(import_recipe(k["url"], who))
                        new.append(k)
            rids = _wait(jobs, time.time() + 30 * 60) if jobs else []
            for rid in rids:          # searched specifically as a main dish – estimate effort/cost, the AI refines it later
                e = classify.estimate(db.recipe(rid))
                e["kind"] = "main"
                classify.save(rid, e, "rule")
            classify.trigger()
            with runtime.keep_going():
                import filters
                filters.trigger()
            info = None
            for b in needed:              # “🤖 AI: something else” for a day that is already taken
                if b.get("replace"):
                    try:
                        plan.ai_day(who, b["date"], b.get("reason"), do_search=False)
                    except plan.Error:
                        pass
            try:
                info = plan.ai_plan(who, start, days, do_search=False)
            except plan.Error:
                pass
            if report:
                text = (_('Newly imported (best rated):\n') + "\n".join(
                    _('- %s (%.1f★, %d ratings)') % (net.md_text(k["title"]), k["stars"], k["votes"]) for k in new)) if rids else \
                    _('Unfortunately no matching, well-rated recipe found.')
                if info and info.get("days"):
                    text += _('\n\nThe free days in the plan are now filled.')
                report(_('Fooodie: searched recipes for the plan'), text)
    finally:
        _finished(needed)
