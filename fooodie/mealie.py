# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Switch from Mealie: copy all recipes into Fooodie in one go.

Two ways, whichever is simpler for the user:
- The Mealie integration in Home Assistant is set up: nothing to enter (Fooodie asks HA). For pictures it needs the Mealie address.
- Otherwise: the Mealie address and an API token (Mealie → profile → API tokens). The token is used for this run only and
  never stored.
Copied: title, ingredients, steps, servings, time, source link, picture. Running it again skips recipes already copied.
Mealie itself is not changed.
"""
import json
import net
import re
import runtime
import threading
import urllib.parse
import urllib.request
from typing import TypedDict

import ha
import recipe_import
import db as db
from i18n import _


class _State(TypedDict):
    running: bool
    done: bool
    total: int
    completed: int
    new: int
    already: int
    error: list[str]
    text: str


state: _State = {"running": False, "done": False, "total": 0, "completed": 0, "new": 0, "already": 0, "error": [], "text": ""}
_lock = threading.Lock()


# ---------------------------------------------------------------- access: Mealie REST API or the HA integration
class _Rest:
    def __init__(self, url, token):
        self.url, self.token = url.rstrip("/"), token

    def _get(self, path, raw=False):
        req = urllib.request.Request(self.url + path, headers={"Authorization": "Bearer " + self.token, "Accept": "application/json"})
        with net.opener_same_host().open(req, timeout=30) as r:      # the key never goes to another server
            data = r.read(20 * 1024 * 1024)
        return data if raw else json.loads(data.decode("utf-8"))

    def items(self):
        res, page = [], 1
        while True:
            d = self._get("/api/recipes?page=%d&perPage=100&orderBy=name" % page)
            res += [x["slug"] for x in d.get("items") or []]
            if page >= min(100, int(d.get("total_pages") or d.get("totalPages") or 1)) or not d.get("items"):
                return res
            page += 1

    def recipe(self, slug):
        r = self._get("/api/recipes/" + urllib.parse.quote(slug))
        return {"name": r.get("name"), "id": r.get("id"), "source": r.get("orgURL") or r.get("org_url"),
                "ingredients": [_ingredient(z) for z in r.get("recipeIngredient") or []],
                "steps": [(s.get("text") or "").strip() for s in r.get("recipeInstructions") or []],
                "servings": r.get("recipeServings") or recipe_import.servings_of(r.get("recipeYield")),
                "minutes": _minutes(r.get("totalTime"))}

    def image(self, rid):
        return self._get("/api/media/recipes/%s/images/original.webp" % rid, raw=True)


class _HA:
    def __init__(self, entry, url):
        self.entry, self.url = entry, (url or "").rstrip("/")

    def _call_service(self, name, **data):
        r = ha.call_service("mealie", name, dict(data, config_entry_id=self.entry), answer=True)
        return (r or {}).get("service_response") or {}

    def items(self):
        return [x["slug"] for x in (self._call_service("get_recipes", result_limit=1000).get("recipes") or {}).get("items") or []]

    def recipe(self, slug):
        r = self._call_service("get_recipe", recipe_id=slug).get("recipe") or {}
        return {"name": r.get("name"), "id": r.get("recipe_id") or r.get("id"), "source": r.get("original_url"),
                "ingredients": [_ingredient(z) for z in r.get("ingredients") or []],
                "steps": [(s.get("text") or "").strip() for s in r.get("instructions") or []],
                "servings": r.get("recipe_servings") or recipe_import.servings_of(r.get("recipe_yield")),
                "minutes": round(r["total_time_seconds"] / 60) if r.get("total_time_seconds") else _minutes(r.get("total_time"))}

    def image(self, rid):
        if not self.url:
            return None
        with net.opener_same_host().open("%s/api/media/recipes/%s/images/original.webp" % (self.url, urllib.parse.quote(str(rid))),
                                               timeout=30) as r:
            return r.read(20 * 1024 * 1024)


def _ingredient(z):
    """Mealie ingredient -> one line of text ('200 g flour')."""
    t = (z.get("originalText") or z.get("original_text") or z.get("display") or "").strip()
    if not t:
        parts = [str(z.get("quantity") or "").strip(), ((z.get("unit") or {}).get("name") or "") if isinstance(z.get("unit"), dict) else "",
                 ((z.get("food") or {}).get("name") or "") if isinstance(z.get("food"), dict) else "", z.get("note") or ""]
        t = " ".join(x for x in parts if x and x != "0")
    t = t or (z.get("title") and "## " + z["title"]) or ""
    return re.sub(r"\b(\d+)\.0\b", r"\1", t)


def _minutes(x):
    """Mealie stores times as free text ('1 hour 30 minutes', '45 min', 'PT45M')."""
    if not x:
        return None
    m = recipe_import.minutes_of(x) if str(x).startswith("P") else None
    if m:
        return m
    s = str(x).lower()[:80]
    h = re.search(r"(\d+)\s*(h|hour|std|stunde)", s)
    mi = re.search(r"(\d+)\s*(m|min)", s)
    total = (int(h.group(1)) * 60 if h else 0) + (int(mi.group(1)) if mi else 0)
    return total or None


def ha_integration():
    """Config entry id of the Mealie integration in HA, or None."""
    if not ha.available():
        return None
    try:
        entries = ha.call("/config/config_entries/entry") or []
    except ha.ERRORS:          # HA not reachable; the integration does not answer this path
        return None
    for e in entries:
        if isinstance(e, dict) and e.get("domain") == "mealie" and e.get("state") == "loaded":
            return e.get("entry_id")
    return None


def access(url, token):
    url = (url or "").strip()
    if url and not re.match(r"^https?://", url):
        raise ValueError(_("Mealie address must start with http:// or https://."))
    if token:
        if not url:
            raise ValueError(_("Please enter the Mealie address."))
        return _Rest(url, token.strip())
    entry = ha_integration()
    if entry:
        return _HA(entry, url)
    raise ValueError(_("No Mealie integration found in Home Assistant – please enter the Mealie address and an API token."))


def launch(url, token, who):
    with _lock:
        if state["running"]:
            raise ValueError(_("The import from Mealie is already running."))
        z = access(url, token)
        state.update({"running": True, "done": False, "total": 0, "completed": 0, "new": 0, "already": 0, "error": [],
                      "text": _("Reading the recipe list …")})
    busy = _("Too many requests at once – please try again in a moment.")
    runtime.spawn_or(lambda: state.update({"running": False, "text": busy}), _expiry, z, who)
    return dict(state)


def _expiry(z, who):
    try:
        with runtime.keep_going() as reading:
            slugs = z.items()
            state.update({"total": len(slugs), "text": _("Copying recipes …")})
            for slug in slugs:
                try:
                    with runtime.keep_going() as copying:
                        if db.one("SELECT 1 FROM recipes WHERE mealie_slug=?", slug):
                            state["already"] += 1
                            continue
                        r = z.recipe(slug)
                        ingredients = [t for t in r["ingredients"] if t]
                        steps = [s for s in r["steps"] if s]
                        source = db.source_stored(r.get("source"))   # keep the source as given: a web address becomes a link, other text is shown as text
                        hint = None if ingredients and steps else _("From Mealie without ingredients or steps – please check.")
                        rid = db.save_recipe({"title": r.get("name") or slug, "source": source, "ingredients": ingredients, "steps": steps,
                                                   "servings": r.get("servings"), "minutes": r.get("minutes"), "origin": "mealie",
                                                   "mealie_slug": slug, "status": "ok", "hint": hint, "image": 0,
                                                   "not_read": ["length"] if db.too_long(ingredients, steps) else []})
                        if r.get("id"):
                            with runtime.keep_going():      # without a picture is fine
                                b = z.image(r["id"])
                                if b:
                                    recipe_import.image_add(rid, b)
                        state["new"] += 1
                    if copying.error is not None:
                        state["error"].append("%s: %s" % (slug, str(copying.error)[:120]))
                finally:
                    state["completed"] += 1
            state["text"] = _("Done: %d new, %d already there.") % (state["new"], state["already"])
        if reading.error is not None:
            state["text"] = _("Mealie could not be read: %s") % str(reading.error)[:200]
    finally:
        state.update({"running": False, "done": True})
        with runtime.keep_going():
            import classify
            classify.trigger()           # classify the new recipes (main dish, effort, cost)
