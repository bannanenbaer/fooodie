# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Ratings (⭐ after the meal) and preferences per person: allergies/intolerances and “I don't like”.

Health data (allergies) are stored encrypted (Fernet = AES with a checksum). The key is only on the VM
(/data/preferences.key), not in the database – so the NAS backup only contains unreadable data. Everyone sees only their own
entries; the others only notice the effect (the AI plan leaves out matching dishes, hint “does not suit everyone” without names).
The entries never go to an AI.
"""
import difflib
import os
import re
import time

import allergens
import db as db
import ingredients
import pathlib
from i18n import _
import runtime

KEY = runtime.get("FOOODIE_PREFERENCES_KEY", "/data/preferences.key")
KINDS = ("allergy", "dislike")


def _fernet():
    from cryptography.fernet import Fernet
    if not os.path.exists(KEY):
        os.makedirs(os.path.dirname(KEY) or ".", exist_ok=True)
        k = Fernet.generate_key()
        fd = os.open(KEY, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(k)
    return Fernet(pathlib.Path(KEY).read_bytes())


def _tables():
    """db.SCHEMA creates the tables when connecting (once, under the lock) – nothing left to do here."""


def rate(recipe_id, who, date, stars):
    _tables()
    stars = int(stars)
    if stars == 0:
        db.run("DELETE FROM ratings WHERE recipe_id=? AND who=? AND date=?", recipe_id, who, date)
    elif 1 <= stars <= 5:
        db.run("INSERT OR REPLACE INTO ratings VALUES (?,?,?,?,?)", recipe_id, who, date, stars, time.time())
    else:
        raise ValueError("1 bis 5 Sterne")
    return rating(recipe_id)


def rating(recipe_id):
    _tables()
    r = db.one("SELECT AVG(stars) s, COUNT(*) n FROM ratings WHERE recipe_id=?", recipe_id)
    return {"average": round(r["s"], 1) if r["s"] else None, "count": r["n"]}


def sections():
    """recipe_id -> average (for the recipe list and the AI plan)"""
    _tables()
    return {r["recipe_id"]: round(r["s"], 1) for r in db.rows("SELECT recipe_id, AVG(stars) s FROM ratings GROUP BY recipe_id")}


def my_at(who, date):
    _tables()
    return {r["recipe_id"]: r["stars"] for r in db.rows("SELECT recipe_id, stars FROM ratings WHERE who=? AND date=?", who, date)}


# ---------------------------------------------------------------- preferences (encrypted)
def _norm(t):
    t = (t or "").lower().strip()
    for a, b in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9 ]", "", t)


def _stem(t):
    t = _norm(t)
    return t[:max(4, len(t) - 2)] if len(t) > 4 else t


def _matcher(value):
    """A common allergen (any language) -> its allergens.Group with all its ingredient words; free text -> its stem."""
    return allergens.group(value) or _stem(value)


def enter(who, kind, value):
    _tables()
    if kind not in KINDS:
        raise ValueError(_('Type must be allergie or mag_nicht.'))
    value = str(value or "").strip()[:60]
    if len(_norm(value)) < 3:
        raise ValueError(_('Please at least 3 letters (e.g. “nuts”, “coriander”).'))
    mine = owned(who)
    if any(e["kind"] == kind and _norm(e["value"]) == _norm(value) for e in mine):
        return next(e["id"] for e in mine if e["kind"] == kind and _norm(e["value"]) == _norm(value))
    if sum(1 for e in mine if e["kind"] == kind) >= MAX_PER_KIND:     # every plan view decrypts all entries
        raise ValueError(_('At most %d entries per list.') % MAX_PER_KIND)
    vid = db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,?)", who, kind,
                _fernet().encrypt(value.encode()).decode(), time.time())
    return vid


def delete(who, vid):
    _tables()
    db.run("DELETE FROM preferences WHERE id=? AND who=?", int(vid), who)


MAX_PER_KIND = 100


def owned(who):
    _tables()
    f = _fernet()
    res = []
    for r in db.rows("SELECT * FROM preferences WHERE who=? ORDER BY kind, id", who):
        e = {"id": r["id"], "kind": r["kind"], "value": f.decrypt(r["value"].encode()).decode()}
        g = allergens.group(e["value"])
        if g:
            e["match"] = g.spec()        # the card highlights with the same words as the plan
        res.append(e)
    return res


def planning_entries():
    """Internal, for planning: [(who, kind, stem or allergens.Group)] – never leaves the server."""
    _tables()
    rows = db.rows("SELECT who, kind, value FROM preferences")
    if not rows:
        return []
    f = _fernet()
    from cryptography.fernet import InvalidToken
    res = []
    for r in rows:
        try:
            res.append((r["who"], r["kind"], _matcher(f.decrypt(r["value"].encode()).decode())))
        except (InvalidToken, ValueError):     # key gone/broken: ignore the entry
            continue
    return res


def _recipe_texts(recipe):
    parts = set()
    for z in recipe.get("ingredients") or []:
        parts.add(_norm(z))
        for t in ingredients.split(z):
            parts.add(_norm(t["name"]))
    return parts


def hits(recipe, entries=None):
    """-> {"allergy": {who…}, "dislike": {who…}} for a recipe

    Allergen groups look at the whole ingredient lines, like the card – the parsed names drop words that matter
    (“Buchweizenmehl” -> “weizenmehl”, “Kokosmilch” stays but “Sojamilch” -> “milch”)."""
    res: dict[str, set[str]] = {"allergy": set(), "dislike": set()}
    lines = recipe.get("ingredients") or []
    texts = _recipe_texts(recipe)
    for who, kind, m in (entries if entries is not None else planning_entries()):
        if any(m.hits(z) for z in lines) if isinstance(m, allergens.Group) else any(m in t for t in texts):
            res[kind].add(who)
    return res


# ---------------------------------------------------------------- duplicate recipes
def _title_norm(t):
    t = _norm(t)
    t = re.sub(r"\b(rezept|einfach|schnell|lecker|klassisch|omas?|selbstgemacht|selbstgemachte|und|mit|der|die|das)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def duplicates():
    """Find similar recipes: same source or a very similar title (or the same ingredients)."""
    rz = db.rows("SELECT id, title, source, image, ingredients FROM recipes WHERE status='ok' ORDER BY id")
    pairs, seen = [], set()
    for i, a in enumerate(rz):
        for b in rz[i + 1:]:
            reason = None
            if a["source"] and a["source"] == b["source"]:
                reason = _('same source')
            else:
                q = difflib.SequenceMatcher(None, _title_norm(a["title"]), _title_norm(b["title"])).ratio()
                if q >= 0.88:
                    reason = _('almost the same title')
                elif q >= 0.7 and a["ingredients"] == b["ingredients"]:
                    reason = _('same ingredients')
            if reason and (a["id"], b["id"]) not in seen:
                seen.add((a["id"], b["id"]))
                pairs.append({"a": {"id": a["id"], "title": a["title"], "source": a["source"], "image": a["image"]},
                              "b": {"id": b["id"], "title": b["title"], "source": b["source"], "image": b["image"]}, "reason": reason})
    return pairs


def merge(keep, away):
    """Move everything from “away” to “keep” (plan, notes, ratings, shopping), then delete “away”. -> had_image"""
    _tables()
    keep, away = int(keep), int(away)
    if keep == away:
        raise ValueError(_('The same recipe twice.'))
    a, b = db.one("SELECT * FROM recipes WHERE id=?", keep), db.one("SELECT * FROM recipes WHERE id=?", away)
    if not a or not b:
        raise ValueError(_('Recipe does not exist.'))
    db.run("UPDATE suggestions SET recipe_id=? WHERE recipe_id=?", keep, away)
    db.run("UPDATE OR IGNORE comments SET recipe_id=? WHERE recipe_id=?", keep, away)
    db.run("UPDATE OR IGNORE ratings SET recipe_id=? WHERE recipe_id=?", keep, away)
    db.run("UPDATE OR IGNORE shopped SET recipe_id=? WHERE recipe_id=?", keep, away)
    db.run("UPDATE imports SET recipe_id=? WHERE recipe_id=?", keep, away)
    if not a["source"] and b["source"]:
        db.run("UPDATE recipes SET source=? WHERE id=?", b["source"], keep)
    db.run("DELETE FROM ratings WHERE recipe_id=?", away)
    db.run("DELETE FROM recipes WHERE id=?", away)
    return {"image_accept": (not a["image"]) and bool(b["image"])}
