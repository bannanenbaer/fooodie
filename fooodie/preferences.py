"""Bewertungen (⭐ nach dem Essen) und Vorlieben pro Person: Allergien/Unverträglichkeiten und „mag ich nicht“.

Gesundheitsdaten (Allergien) werden verschlüsselt gespeichert (Fernet = AES mit Prüfsumme). Der Schlüssel liegt nur auf der VM
(/data/vorlieben.key), nicht in der Datenbank – die NAS-Sicherung enthält also nur Unlesbares. Jeder sieht nur seine eigenen
Einträge; die anderen merken nur die Wirkung (KI-Plan lässt Passendes weg, Hinweis „passt nicht für alle“ ohne Namen).
Die Einträge gehen nie an eine KI.
"""
import difflib
import os
import re
import time

import db as db
import ingredients
from i18n import _

KEY = os.environ.get("FOOODIE_PREFERENCES_KEY", "/data/preferences.key")
KINDS = ("allergy", "like_not")


def _fernet():
    from cryptography.fernet import Fernet
    if not os.path.exists(KEY):
        os.makedirs(os.path.dirname(KEY) or ".", exist_ok=True)
        k = Fernet.generate_key()
        fd = os.open(KEY, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(k)
    return Fernet(open(KEY, "rb").read())


def _tables():
    """Tabellen legt speicher.SCHEMA beim Verbinden an (einmal, unter der Sperre) – hier nichts mehr zu tun."""


# ---------------------------------------------------------------- Bewertungen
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
    return {"schnitt": round(r["s"], 1) if r["s"] else None, "count": r["n"]}


def sections():
    """rezept_id -> Durchschnitt (für Rezeptliste und KI-Plan)"""
    _tables()
    return {r["recipe_id"]: round(r["s"], 1) for r in db.all("SELECT recipe_id, AVG(stars) s FROM ratings GROUP BY recipe_id")}


def my_at(who, date):
    _tables()
    return {r["recipe_id"]: r["stars"] for r in db.all("SELECT recipe_id, stars FROM ratings WHERE who=? AND date=?", who, date)}


# ---------------------------------------------------------------- Vorlieben (verschlüsselt)
def _norm(t):
    t = (t or "").lower().strip()
    for a, b in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9 ]", "", t)


def _stem(t):
    t = _norm(t)
    return t[:max(4, len(t) - 2)] if len(t) > 4 else t


def enter(who, kind, value):
    _tables()
    if kind not in KINDS:
        raise ValueError(_('Type must be allergie or mag_nicht.'))
    value = str(value or "").strip()[:60]
    if len(_norm(value)) < 3:
        raise ValueError(_('Please at least 3 letters (e.g. “nuts”, “coriander”).'))
    vid = db.run("INSERT INTO preferences (who, kind, value, ts) VALUES (?,?,?,?)", who, kind,
                _fernet().encrypt(value.encode()).decode(), time.time())
    return vid


def delete(who, vid):
    _tables()
    db.run("DELETE FROM preferences WHERE id=? AND who=?", int(vid), who)


def owned(who):
    _tables()
    f = _fernet()
    return [{"id": r["id"], "kind": r["kind"], "value": f.decrypt(r["value"].encode()).decode()}
            for r in db.all("SELECT * FROM preferences WHERE who=? ORDER BY kind, id", who)]


def _all():
    """Intern für die Planung: [(wer, art, stamm)] – verlässt den Server nie."""
    _tables()
    rows = db.all("SELECT who, kind, value FROM preferences")
    if not rows:
        return []
    f = _fernet()
    res = []
    for r in rows:
        try:
            res.append((r["who"], r["kind"], _stem(f.decrypt(r["value"].encode()).decode())))
        except Exception:  # noqa: BLE001 – Schlüssel weg/kaputt: Eintrag ignorieren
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
    """-> {"allergie": {wer…}, "mag_nicht": {wer…}} für ein Rezept"""
    res = {"allergy": set(), "like_not": set()}
    texts = _recipe_texts(recipe)
    for who, kind, stem in (entries if entries is not None else _all()):
        if any(stem in t for t in texts):
            res[kind].add(who)
    return res


# ---------------------------------------------------------------- Doppelte Rezepte
def _title_norm(t):
    t = _norm(t)
    t = re.sub(r"\b(rezept|einfach|schnell|lecker|klassisch|omas?|selbstgemacht|selbstgemachte|und|mit|der|die|das)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def duplicates():
    """Ähnliche Rezepte finden: gleiche Quelle oder sehr ähnlicher Titel (bzw. gleiche Zutaten)."""
    rz = db.all("SELECT id, title, source, image, ingredients FROM recipes WHERE status='ok' ORDER BY id")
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
    """Alles von „weg“ auf „behalten“ umhängen (Plan, Notizen, Bewertungen, Einkauf), dann „weg“ löschen. -> hatte_bild"""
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
    return {"image_uebernehmen": (not a["image"]) and bool(b["image"])}
