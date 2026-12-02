"""Erinnerungen aufs Handy: offene Abstimmung, Auftauen am Vorabend, für den nächsten Tag noch nicht Eingekauftes.

Läuft als eigener Faden, schaut jede Minute auf die Uhr. Was an einem Tag schon verschickt wurde, steht in der Tabelle
„erinnert“ – so kommt nach einem Neustart nichts doppelt.
"""
import datetime as dt
import time
import traceback

import settings
import plan
import db as db
import ingredients
from i18n import _

_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _already(kind, date):
    return db.one("SELECT 1 FROM reminded WHERE kind=? AND date=?", kind, date)


def _made(kind, date):
    db.run("INSERT OR IGNORE INTO reminded VALUES (?,?)", kind, date)


def _due(kind, now):
    """True genau einmal am Tag, sobald die eingestellte Uhrzeit erreicht ist (und die Erinnerung an ist)."""
    if not settings.value(kind + ("_remind" if kind != "shopping" else "_check")):
        return False
    h, m = (int(x) for x in settings.value(kind + "_time").split(":"))
    today = now.date().isoformat()
    if (now.hour, now.minute) < (h, m) or _already(kind, today):
        return False
    return True


# ---------------------------------------------------------------- die drei Prüfungen (ohne Versand – gut zu testen)
def open_poll():
    """{Name: Anzahl offener Karten}"""
    res = {}
    for w in plan.voters():
        n = len(plan.open_cards(w)["cards"])
        if n:
            res[w] = n
    return res


def thaw(tomorrow):
    """Steht morgen Fleisch oder Fisch an? -> {titel, zutaten:[…]} oder None"""
    rid = plan.winner_recipe(tomorrow.isoformat())
    if not rid:
        return None
    r = db.recipe(rid)
    parts = []
    for z in r["ingredients"]:
        for t in ingredients.split(z):
            if ingredients.kind_by(t["name"]) in ("meat", "fish") and t["display"] not in parts:
                parts.append(t["display"])
    return {"title": r["title"], "ingredients": parts} if parts else None


def to_to_check_days(today):
    """Morgen – und solange morgen ein Tag ohne Einkauf ist, auch der Tag danach (Sa: So und Mo)."""
    none = settings.value("none_shopping_days") or []
    days, d = [], today + dt.timedelta(days=1)
    while True:
        days.append(d)
        if settings.DAYS[d.weekday()] not in none or len(days) >= 7:
            break
        d += dt.timedelta(days=1)
    # Ist morgen selbst kein Einkaufstag, muss das, was danach kommt, auch heute besorgt sein (siehe Schleife)
    return days


def missing_shopping(today, open_entries):
    """-> Liste {datum, titel, art: 'nicht_auf_liste'|'offen', zutaten:[…]} für die zu prüfenden Tage."""
    pantry = {r["name"]: r["staple"] for r in db.all("SELECT name, staple FROM pantry")}
    open_names = {}
    for e in open_entries:
        for t in ingredients.split(e):
            open_names[t["name"]] = e
    res = []
    for d in to_to_check_days(today):
        rid = plan.winner_recipe(d.isoformat())
        if not rid:
            continue
        r = db.recipe(rid)
        needed = []
        for z in r["ingredients"]:
            for t in ingredients.split(z):
                if not ingredients.staple(t["name"], pantry):
                    needed.append(t)
        if not db.one("SELECT 1 FROM shopped WHERE date=? AND recipe_id=?", d.isoformat(), rid):
            if needed:
                res.append({"date": d.isoformat(), "title": r["title"], "kind": "not_on_list",
                            "ingredients": sorted({t["display"] for t in needed})})
            continue
        missing = sorted({open_names[t["name"]] for t in needed if t["name"] in open_names})
        if missing:
            res.append({"date": d.isoformat(), "title": r["title"], "kind": "pending", "ingredients": missing})
    return res


# ---------------------------------------------------------------- Versand
def check(now, send, open_list):
    """Eine Runde: alles Fällige verschicken. senden(namen, titel, text, ziel) ; offene_liste() -> offene Texte der Einkaufsliste."""
    today = now.date()
    if _due("vote", now):
        for w, n in open_poll().items():
            send([w], _('🍽 Still to vote'), (_('Your vote is still missing for 1 dish – tap and swipe.') if n == 1 else
                                                 _('Your vote is still missing for %d dishes – tap and swipe.') % n), "vote")
        _made("vote", today.isoformat())
    if _due("thaw", now):
        a = thaw(today + dt.timedelta(days=1))
        if a:
            send(plan.voters(), "🧊 Ans Auftauen denken", _("Tomorrow it's %s – take %s out of the freezer if frozen.")
                   % (a["title"], ", ".join(a["ingredients"])), "plan")
        _made("thaw", today.isoformat())
    if _due("shopping", now):
        missing = missing_shopping(today, open_list())
        if missing:
            none = settings.value("none_shopping_days") or []
            tomorrow_to = settings.DAYS[(today + dt.timedelta(days=1)).weekday()] in none
            lines = []
            for f in missing:
                day = _(_DAYS[dt.date.fromisoformat(f["date"]).weekday()])
                if f["kind"] == "not_on_list":
                    lines.append(_('%s (%s): not on the shopping list yet') % (f["title"], day))
                else:
                    lines.append(_('%s (%s): still open – %s') % (f["title"], day, ", ".join(f["ingredients"][:8])))
            send(plan.voters(), "🛒 Noch einkaufen" + (_(' – no shopping possible tomorrow!') if tomorrow_to else ""), "\n".join(lines), "shopping")
        _made("shopping", today.isoformat())


def run(send, open_list):
    while True:
        try:
            check(dt.datetime.now(), send, open_list)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        time.sleep(60)
