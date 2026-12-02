"""Mittagsplan: Vorschläge, Abstimmung, Freigabe eines Hand-Plans und automatischer Plan mit Abwechslung.

Rules:
- Abstimmen dürfen nur die Personen in WAEHLER (HA-Benutzer). Der Fernseher („Kiosk“) sieht nur zu.
- Pro Tag ein Gericht (Mittag). Absolute Mehrheit (mehr als die Hälfte dafür) entscheidet.
- Ohne absolute Mehrheit wird unter den Vorschlägen mit den meisten Ja-Stimmen gelost – sobald alle
  abgestimmt haben oder der Tag spätestens morgen ist. Bis dahin steht der vorläufige Favorit da.
- Ein Gericht, gegen das die Mehrheit ist (👎), fällt raus.
- Plan von Hand: alle anderen genehmigen ihn als Ganzes oder schlagen für einzelne Tage etwas anderes vor.
- Automatischer Plan: nie zwei Tage hintereinander Fleisch, nie zweimal hintereinander dieselbe Beilage
  (Kartoffeln, Nudeln, Reis); kürzlich gegessene Gerichte kommen seltener.
"""
import datetime as dt
import os
import random
import time

import settings
import db as db
import ingredients
from i18n import _

VALUES = ("yes", "no", "must")
HOUSEHOLD = "Voice assistant"     # speaker without a known person: may suggest and swap, never votes
SIDES = {"kartoffel": 'Potatoes', "nudeln": 'Pasta', "reis": "Rice"}
_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class _DayNames:
    """TAGNAME[i] – kurzer Wochentag in der Sprache der Anfrage."""
    def __getitem__(self, i):
        return _(_SHORT[i])


DAY_NAME = _DayNames()


class Error(Exception):
    pass


def voters():
    raw = os.environ.get("FOOODIE_VOTERS", "")
    return [w.strip() for w in raw.split(",") if w.strip()]


def admins():
    """Admins (Einstellung „admins“ der App) dürfen ohne Abstimmung festlegen, Tage leeren und Pläne für alle genehmigen."""
    raw = os.environ.get("ADMINS", "")
    return [w.strip() for w in raw.split(",") if w.strip()]


def read_only():
    raw = os.environ.get("FOOODIE_READ_ONLY", "")
    return [w.strip() for w in raw.split(",") if w.strip()]


def access(who):
    """voll = planen und abstimmen (waehler), lesen = nur ansehen, kein = „Fooodie“ bleibt zu (nur wenn nur_eingetragene an ist)."""
    if who in voters():
        return "full"
    if who in read_only() or os.environ.get("FOOODIE_ONLY_LISTED_USERS", "false").lower() != "true":
        return "read"
    return "none"


_request = __import__("threading").local()
MAX_DAYS = 31          # mehr Tage auf einmal gibt es nirgends (Plan, KI-Plan, Abstimmung, Einkauf) – schützt vor Lahmlegen


def request_set(checked):
    """Für die laufende HTTP-Anfrage: geprüfte Person (Seitenleiste/API-Schlüssel) oder None (Name nur mitgeschickt)."""
    _request.active, _request.who = True, checked


def request_end():
    _request.active = False


def is_admin(who):
    """Admin – und bei einer Anfrage von außen auch wirklich diese Person (nicht nur ein mitgeschickter Name)."""
    if who not in admins():
        return False
    return not getattr(_request, "active", False) or getattr(_request, "who", None) == who


def check_admin(who):
    if who not in admins():
        raise Error(_('Only an admin may do that (app setting “admins”).'))
    if not is_admin(who):
        raise Error(_('Admin actions only work in the Fooodie sidebar (or with an API key) – there it is certain who you are.'))


def days_limit(days, default=7):
    try:
        n = int(days if days not in (None, "") else default)
    except (TypeError, ValueError):
        raise Error(_('Days must be a number.'))
    return max(1, min(MAX_DAYS, n))


def check_who(who):
    if who not in voters():
        raise Error(_('“%s” may not vote or plan (view only).') % (who or "unknown"))


def today():
    return dt.date.today()


def _iso(d):
    return d.isoformat()


def _date(s):
    return dt.date.fromisoformat(s)


def date_near(s):
    """Für neue Einträge: ein Jahr zurück bis zwei Jahre voraus (sonst wächst die Liste ohne Sinn)."""
    d = _date(str(s or ""))
    if not -366 <= (d - today()).days <= 731:
        raise Error(_('Date is too far away.'))
    return d


# ---------------------------------------------------------------- Vorschläge und Stimmen
def suggest(date, recipe_id, who, source="manual", plan_id=None, note=None, ballot=True):
    if source not in ("ai", "mealie", "language"):
        check_who(who)
    date_near(date)
    if not db.one("SELECT id FROM recipes WHERE id=? AND status<>'preview'", recipe_id):
        raise Error(_('Recipe %s does not exist.') % recipe_id)
    old = db.one("SELECT id FROM suggestions WHERE date=? AND recipe_id=?", date, recipe_id)
    vid = old["id"] if old else db.run(
        "INSERT INTO suggestions (date, recipe_id, author, ts, source, plan_id, note) VALUES (?,?,?,?,?,?,?)",
        date, recipe_id, who, time.time(), source, plan_id, note)
    if ballot and who in voters():
        vote(vid, who, "yes")
    return vid


def vote(vid, who, value):
    check_who(who)
    v = db.one("SELECT * FROM suggestions WHERE id=?", vid)
    if not v:
        raise Error(_('Suggestion does not exist.'))
    if value in (None, "", "away"):
        db.run("DELETE FROM votes WHERE suggestion_id=? AND who=?", vid, who)
        return
    if value not in VALUES:
        raise Error(_('Vote must be ja, nein or unbedingt.'))
    if value in ("yes", "must"):
        # Jeder ist pro Tag nur für ein Gericht – die andere Ja-Stimme fällt weg.
        db.run("""DELETE FROM votes WHERE who=? AND value IN ('yes','must') AND suggestion_id IN
                 (SELECT id FROM suggestions WHERE date=? AND id<>?)""", who, v["date"], vid)
    db.run("INSERT OR REPLACE INTO votes (suggestion_id, who, value, ts) VALUES (?,?,?,?)", vid, who, value, time.time())
    if value == "no":
        fallback(v["date"], who)


MAX_FALLBACK = 4      # so viele KI-Vorschläge pro Tag höchstens von selbst – danach entscheidet die Familie von Hand
_fallback_lock = __import__("threading").Lock()   # zwei gleichzeitige 👎 (two people at once) -> nur ein Ersatz


def fallback(date, who):
    """Sind alle Vorschläge eines Tages abgelehnt, schlägt die KI von selbst ein anderes Gericht vor (lernt dabei aus der Ablehnung).
    -> Plan-Info oder None. Fehler hier dürfen das Abstimmen nie stören."""
    try:
        with _fallback_lock:
            if _date(date) < today() or day(date)["status"] != "rejected":
                return None
            if db.one("SELECT COUNT(*) n FROM suggestions WHERE date=? AND source='ai'", date)["n"] >= MAX_FALLBACK:
                return None
            return ai_plan(who, date, 1)
    except Error:          # z. B. kein passendes Rezept – dann bleibt der Tag „abgelehnt“
        return None
    except Exception:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        return None


def move(author, after, who):
    """Gerichte (mit allen Vorschlägen und Stimmen) von einem Tag auf einen anderen; ist der Zieltag belegt, wird getauscht."""
    check_who(who)
    _date(author), _date(after)
    if author == after:
        return
    if not is_admin(who):
        if _date(after) < today() or _date(author) < today():
            raise Error(_("Past days cannot be moved."))
        if day(author)["status"] == "fixed" or day(after)["status"] == "fixed":
            raise Error(_("A day fixed by an admin can only be moved by an admin."))
    a = [r["id"] for r in db.all("SELECT id FROM suggestions WHERE date=?", author)]
    b = [r["id"] for r in db.all("SELECT id FROM suggestions WHERE date=?", after)]
    if not a:
        raise Error(_('Nothing is planned on this day.'))
    for i in a:
        db.run("UPDATE suggestions SET date=? WHERE id=?", after, i)
    for i in b:
        db.run("UPDATE suggestions SET date=? WHERE id=?", author, i)
    # Schon auf die Einkaufsliste übernommene Tage mitziehen, damit nichts doppelt draufkommt
    ua = db.all("SELECT * FROM shopped WHERE date=?", author)
    ub = db.all("SELECT * FROM shopped WHERE date=?", after)
    db.run("DELETE FROM shopped WHERE date IN (?,?)", author, after)
    for r in ua:
        db.run("INSERT OR REPLACE INTO shopped VALUES (?,?,?)", after, r["recipe_id"], r["ts"])
    for r in ub:
        db.run("INSERT OR REPLACE INTO shopped VALUES (?,?,?)", author, r["recipe_id"], r["ts"])


def fix(vid, who, fixed=True):
    """Admin: Gericht steht für den Tag fest – egal wie abgestimmt wurde. fest=False löst das wieder."""
    check_admin(who)
    v = db.one("SELECT * FROM suggestions WHERE id=?", vid)
    if not v:
        raise Error(_('Suggestion does not exist.'))
    db.run("UPDATE suggestions SET fixed=NULL WHERE date=?", v["date"])
    if fixed:
        db.run("UPDATE suggestions SET fixed=? WHERE id=?", who, vid)
    return day(v["date"])


def day_empty(date, who):
    """Admin: alles von einem Tag aus dem Plan nehmen (Vorschläge und Stimmen)."""
    check_admin(who)
    _date(date)
    try:
        import learning
        learning.backup_before_delete(date, who)
    except Exception:  # noqa: BLE001 – Lernen darf das Löschen nicht verhindern
        import traceback
        traceback.print_exc()
    for v in db.all("SELECT id FROM suggestions WHERE date=?", date):
        db.run("DELETE FROM votes WHERE suggestion_id=?", v["id"])
    db.run("DELETE FROM suggestions WHERE date=?", date)
    db.run("DELETE FROM shopped WHERE date=?", date)
    return day(date)


def for_all_approve(pid, who):
    """Admin: Hand-Plan gilt als von allen genehmigt; seine Gerichte stehen fest (auch gegen andere Vorschläge)."""
    check_admin(who)
    p = plan_info(pid)
    if not p:
        raise Error(_('Plan does not exist.'))
    for w in voters():
        db.run("INSERT OR IGNORE INTO approvals VALUES (?,?,?)", pid, w, time.time())
    for t in p["days"]:
        db.run("UPDATE suggestions SET fixed=NULL WHERE date=?", t["date"])
        db.run("UPDATE suggestions SET fixed=? WHERE id=?", who, t["suggestion_id"])
    return plan_info(pid)


# ---------------------------------------------------------------- Abstimmung per Benachrichtigung („Wisch-Abstimmung“)
def poll_create(who, start, days, only=None):
    """Plan für einen Zeitraum zur Abstimmung schicken. -> (id, start, ende, anzahl Gerichte)."""
    check_who(who)
    s = _date(start) if start else today()
    e = s + dt.timedelta(days=days_limit(days) - 1)
    n = db.one("SELECT COUNT(*) n FROM suggestions WHERE date BETWEEN ? AND ?", _iso(s), _iso(e))["n"]
    if not n:
        raise Error(_('Nothing is planned in this period yet – add dishes first.'))
    aid = db.run("INSERT INTO polls (author, start, end_date, ts, only) VALUES (?,?,?,?,?)", who, _iso(s), _iso(e), time.time(), only)
    return {"id": aid, "start": _iso(s), "end_date": _iso(e), "dishes": n}


def open_cards(who):
    """Alle Gerichte aus laufenden Abstimmungen (Zeitraum nicht vorbei), zu denen „wer“ noch nichts gesagt hat."""
    if who not in voters():
        return {"cards": []}
    since = db.all("SELECT * FROM polls WHERE end_date >= ? AND (only IS NULL OR only=?) ORDER BY ts DESC", _iso(today()), who)
    cards, seen, author = [], set(), None
    for a in since:
        d = max(_date(a["start"]), today())
        until = min(_date(a["end_date"]), today() + dt.timedelta(days=MAX_DAYS))      # auch alte, zu lange Einträge begrenzen
        while d <= until:
            t = day(_iso(d))
            if t["status"] != "fixed":                       # Festgelegtes braucht keine Stimme
                for v in t["suggestions"]:
                    if v["id"] in seen or any(s["who"] == who for s in v["votes"]):
                        continue
                    seen.add(v["id"])
                    author = author or a["author"]
                    cards.append({"suggestion_id": v["id"], "date": v["date"], "recipe_id": v["recipe_id"], "title": v["title"],
                                   "image": v["image"], "minutes": v["minutes"], "author": v["author"], "source": v["source"], "note": v["note"],
                                   "for_it": v["for_it"], "against": v["against"], "other": len(t["suggestions"]) - 1})
            d += dt.timedelta(days=1)
    cards.sort(key=lambda k: (k["date"], k["suggestion_id"]))
    return {"cards": cards, "author": author}


def withdraw(vid, who):
    """Eigenen Vorschlag zurückziehen (nur wenn noch niemand anderes dafür ist)."""
    check_who(who)
    v = db.one("SELECT * FROM suggestions WHERE id=?", vid)
    if not v or v["author"] != who:
        raise Error(_('Only your own suggestions can be withdrawn.'))
    if db.one("SELECT 1 FROM votes WHERE suggestion_id=? AND who<>? AND value<>'no'", vid, who):
        raise Error(_("Others are already in favour – please don't withdraw it any more."))
    db.run("DELETE FROM votes WHERE suggestion_id=?", vid)
    db.run("DELETE FROM suggestions WHERE id=?", vid)


def suggestion_delete(vid, who):
    """Einen einzelnen Vorschlag löschen (mit seinen Stimmen). Admins: jeden; alle anderen: eigene, solange niemand sonst dafür ist.
    Ein gelöschter KI-Vorschlag zählt fürs Lernen wie „aus dem Plan genommen“. -> Tag danach."""
    v = db.one("SELECT * FROM suggestions WHERE id=?", vid)
    if not v:
        raise Error(_('Suggestion does not exist.'))
    if not is_admin(who):
        withdraw(vid, who)
        return day(v["date"])
    try:
        import learning
        learning.backup_suggestion(v, who)
    except Exception:  # noqa: BLE001 – Lernen darf das Löschen nicht verhindern
        import traceback
        traceback.print_exc()
    db.run("DELETE FROM votes WHERE suggestion_id=?", vid)
    db.run("DELETE FROM suggestions WHERE id=?", vid)
    if not db.one("SELECT 1 FROM suggestions WHERE date=? AND recipe_id=?", v["date"], v["recipe_id"]):
        db.run("DELETE FROM shopped WHERE date=? AND recipe_id=?", v["date"], v["recipe_id"])   # Einkauf darf neu rechnen
    return day(v["date"])


COURSES = ("starter", "side", "dessert")     # starter, side, dessert


def courses(date):
    """Menu of a day: starter, sides, dessert (recipe or free text)."""
    rows = db.all("""SELECT g.*, r.title, r.image FROM courses g LEFT JOIN recipes r ON r.id=g.recipe_id
                      WHERE g.date=? ORDER BY g.ts, g.id""", date)
    for g in rows:
        g["title"] = g["title"] or g["text"]
    return sorted(rows, key=lambda g: COURSES.index(g["kind"]) if g["kind"] in COURSES else 9)


def course_add(date, kind, who, recipe_id=None, text=None):
    check_who(who)
    if kind not in COURSES:
        raise Error(_("Course must be starter, side or dessert."))
    date_near(date)
    text = str(text or "").strip()[:80] or None
    if recipe_id:
        if not db.one("SELECT 1 FROM recipes WHERE id=?", int(recipe_id)):
            raise Error(_("Recipe %s does not exist.") % recipe_id)
        text = None
    elif not text:
        raise Error(_("Please choose a recipe or type something."))
    if kind != "side" and db.one("SELECT 1 FROM courses WHERE date=? AND kind=?", date, kind):
        db.run("DELETE FROM courses WHERE date=? AND kind=?", date, kind)      # starter/dessert: one per day, replaced
    gid = db.run("INSERT INTO courses (date, kind, recipe_id, text, who, ts) VALUES (?,?,?,?,?,?)",
                date, kind, int(recipe_id) if recipe_id else None, text, who, time.time())
    return {"id": gid, "courses": courses(date)}


def course_remove(gid, who):
    check_who(who)
    g = db.one("SELECT * FROM courses WHERE id=?", int(gid))
    if not g:
        raise Error(_("Does not exist any more."))
    db.run("DELETE FROM courses WHERE id=?", g["id"])
    return {"courses": courses(g["date"])}


def day(date):
    """Alle Vorschläge eines Tages mit Stimmen und Entscheidung."""
    W = voters()
    half = len(W) / 2
    vs = db.all("""SELECT v.*, r.title, r.image, r.minutes, r.source AS recipe_source, r.status = 'activity' AS activity,
                           (SELECT a.emoji FROM activities a WHERE a.recipe_id=r.id) AS emoji
                    FROM suggestions v JOIN recipes r ON r.id=v.recipe_id WHERE v.date=? ORDER BY v.ts, v.id""", date)
    voted = set()
    for v in vs:
        st = db.all("SELECT who, value FROM votes WHERE suggestion_id=? ORDER BY ts", v["id"])
        st = [s for s in st if s["who"] in W]
        v["votes"] = st
        v["for_it"] = [s["who"] for s in st if s["value"] in ("yes", "must")]
        v["against"] = [s["who"] for s in st if s["value"] == "no"]
        v["must"] = [s["who"] for s in st if s["value"] == "must"]
        voted |= {s["who"] for s in st}
    res = {"date": date, "suggestions": vs, "winner": None, "status": "empty",
           "missing": [w for w in W if w not in voted], "courses": courses(date)}
    fixed = next((v for v in vs if v.get("fixed")), None)
    if fixed:                                                   # vom Admin festgelegt – Abstimmung zählt nicht
        res["winner"], res["status"], res["fixed_by"] = fixed["id"], "fixed", fixed["fixed"]
        return res
    cand = [v for v in vs if len(v["against"]) <= half]
    if not cand:
        if vs:
            res["status"] = "rejected"
        return res
    draw_from = today() + dt.timedelta(days=int(settings.value("draw_days_before")))
    if settings.value("decision") == "all":
        # Alle müssen dafür sein – sonst bleibt es offen, bis kurz vorher gelost wird
        agreed = [v for v in cand if len(v["for_it"]) == len(W) and not v["against"]]
        if agreed:
            res["winner"], res["status"] = agreed[0]["id"], "majority"
            return res
        if _date(date) > draw_from:
            res["winner"], res["status"] = cand[0]["id"], "pending"
            return res
    majority = [v for v in cand if len(v["for_it"]) > half]
    if majority:
        res["winner"], res["status"] = majority[0]["id"], "majority"
        return res
    if len(cand) == 1:
        res["winner"], res["status"] = cand[0]["id"], "listed"   # einziger Vorschlag (z. B. aus dem Plan)
        return res
    most = max(len(v["for_it"]) for v in cand)
    top = [v for v in cand if len(v["for_it"]) == most]
    if len(top) == 1 and not res["missing"]:
        res["winner"], res["status"] = top[0]["id"], "most"
        return res
    if not res["missing"] or _date(date) <= draw_from:
        go = random.Random("%s|%s" % (date, ",".join(str(v["id"]) for v in top)))  # bleibt beim Neuladen gleich
        res["winner"], res["status"] = go.choice(top)["id"], "drawn"
        res["draw_unter"] = [v["id"] for v in top]
        return res
    res["winner"], res["status"] = top[0]["id"], "pending"    # vorläufig, es fehlen noch Stimmen
    return res


def winner_recipe(date):
    t = day(date)
    if not t["winner"]:
        return None
    return next(v["recipe_id"] for v in t["suggestions"] if v["id"] == t["winner"])


# ---------------------------------------------------------------- Einordnung und Abwechslung
_MEAT_WORD = __import__("re").compile(
    r"\brind|\bschwein|hähnchen|hühnchen|\bhuhn|hühner|suppenhuhn|\bpute|geflügel|chicken|beef|pork|"
    r"\bspeck|bacon|pancetta|schinken|prosciutto|serrano|\bwurst|würst|wurst\b|salami|salsiccia|chorizo|cabanossi|lyoner|"
    r"\bhack|\bmett\b|mettwurst|frikadell|kass?ler|kasseler|leberkäse|fleischkäse|kalb|\blamm|\bente\b|entenbrust|\bgans|"
    r"hirsch|\breh\b|rehkeule|rehrücken|wildschwein|wildfond|ochse|gulasch|corned|fleisch(?!tomate|los)")
_FISH_WORD = __import__("re").compile(
    r"fisch|hering|matjes|makrele|zander|dorade|muschel|calamar|scampi|garnele|krabbe|sardell|sardine|anchovi|"
    r"kabeljau|seelachs|lachs|forelle|scholle|pangasius|rotbarsch|surimi|shrimp")
_NONE_MEAT = __import__("re").compile(r"vegetarisch|veggie|vegan|fleischlos|ersatz|soja|tofu|seitan|ohne fleisch|pilzgulasch|gemüsegulasch")


def _meat_after_word(lines):
    """Ersatz, wenn der Zutaten-Katalog nichts erkennt („Kassler“, „Fischstäbchen“): nach Wörtern in den Zutatenzeilen."""
    res = []
    for z in lines:
        t = str(z or "").lower()
        if t.lstrip().startswith("##") or _NONE_MEAT.search(t):
            continue
        if _FISH_WORD.search(t):
            res.append("fish")
        elif _MEAT_WORD.search(t):
            res.append("meat")
    return res


def classification(recipe):
    """{'fleisch': 'fleisch'|'fisch'|None, 'beilage': 'kartoffel'|'nudeln'|'reis'|None}"""
    kinds = []
    for z in recipe.get("ingredients") or []:
        fallback = bool(_NONE_MEAT.search(str(z or "").lower()))       # „vegetarisches Hack“, „Tofu-Würstchen“
        for t in ingredients.split(z):
            a = ingredients.kind_by(t["name"])
            if a and not (fallback and a in ("meat", "fish")):
                kinds.append(a)
    # Titel nur, wenn das Rezept keine Zutaten hat („Pfannkuchen-Spaghetti“ sind keine Nudeln)
    for word in ([] if recipe.get("ingredients") else (recipe.get("title") or "").replace("-", " ").split()):
        k = ingredients.catalog_search(word)
        a = ingredients.kind_by(k) if k else None
        if a:
            kinds.append(a)
    if "meat" not in kinds and "fish" not in kinds:
        kinds += _meat_after_word(recipe.get("ingredients") or [])
    meat = "meat" if "meat" in kinds else ("fish" if "fish" in kinds else None)
    side = next((a for a in ("kartoffel", "nudeln", "reis") if a in kinds), None)
    return {"meat": meat, "side": side}


DISH_KINDS = [   # (Art, Wörter im Titel) – gleiche Art nicht kurz hintereinander („jeden Tag was anderes“)
    ("Burger/Sandwich", r"burger|hot.?dog|sloppy joe|sandwich|bagel|banh mi|wrap|döner|gyros(?!-auflauf)"),
    ("Paniertes", r"nugget|fried chicken|schnitzel|backfisch|paniert|cordon"),
    ("Suppe/Eintopf", r"suppe|eintopf|borschtsch|soljanka|stew|bigos|chili"),
    ("Curry", r"curry|tikka|masala|\bdal\b|korma"),
    ("Auflauf", r"auflauf|gratin|lasagne|cannelloni|moussaka"),
    ("Gulasch/Ragout", r"gulasch|ragout|geschnetzel|stroganoff|frikassee"),
    ("Pizza/Flammkuchen", r"pizza|flammkuchen"),
    ("Pfanne/Wok", r"pfanne|bratnudeln|\bwok|bratreis"),
    ("Braten", r"braten|roulade|keule|haxe"),
    ("Pfannkuchen", r"pfannkuchen|eierkuchen|crêpe|kaiserschmarrn|french.toast"),
    ("Salat", r"salat"),
    ("Hackbällchen", r"frikadell|klopse|bällchen|albondigas|köttbullar|hackbraten"),
]


def dish_kind(recipe):
    import re
    t = (recipe.get("title") or "").lower()
    return next((name for name, pattern in DISH_KINDS if re.search(pattern, t)), None)


def _conflict(a, b):
    """Gründe, warum zwei Gerichte nicht direkt hintereinander passen."""
    g = []
    if a and b:
        if a["meat"] == "meat" and b["meat"] == "meat" and settings.value("meat_not_in_a_row"):
            g.append(_("meat twice"))
        if a["side"] and a["side"] == b["side"] and settings.value("side_not_in_a_row"):
            g.append(_("%s twice") % _(SIDES[a["side"]]))
    return g


def variety(sequence):
    """folge: [(datum, rezept_dict|None)] in Tagesreihenfolge -> Hinweise."""
    hints = []
    eo = [(d, classification(r) if r else None, r) for d, r in sequence]
    for (d1, a, r1), (d2, b, r2) in zip(eo, eo[1:]):
        if (_date(d2) - _date(d1)).days != 1:
            continue
        for reason in _conflict(a, b):
            hints.append({"days": [d1, d2], "text": _('%s and %s: %s in a row') % (
                DAY_NAME[_date(d1).weekday()], DAY_NAME[_date(d2).weekday()], reason)})
    return hints


# ---------------------------------------------------------------- Pläne
def plan_info(pid):
    p = db.one("SELECT * FROM plans WHERE id=?", pid)
    if not p:
        return None
    W = voters()
    p["approvals"] = [f["who"] for f in db.all("SELECT who FROM approvals WHERE plan_id=? ORDER BY ts", pid) if f["who"] in W]
    p["approved"] = p["kind"] == "ai" or len(p["approvals"]) > len(W) / 2
    p["missing"] = [w for w in W if w not in p["approvals"]] if p["kind"] == "manual" else []
    p["days"] = [dict(date=v["date"], recipe_id=v["recipe_id"], suggestion_id=v["id"]) for v in
                 db.all("SELECT * FROM suggestions WHERE plan_id=? ORDER BY date", pid)]
    return p


def manual_plan(who, mapping):
    """zuordnung: {datum: rezept_id}. Legt einen Plan an, der von den anderen genehmigt werden muss."""
    check_who(who)
    if not mapping or not isinstance(mapping, dict):
        raise Error(_('The plan is empty.'))
    if len(mapping) > MAX_DAYS:
        raise Error(_('At most %d days at once.') % MAX_DAYS)
    for d in mapping:
        if not -1 <= (_date(d) - today()).days <= 90:
            raise Error(_('Only days from today (up to three months ahead).'))
    days = sorted(mapping)
    pid = db.run("INSERT INTO plans (kind, author, start, end_date, ts) VALUES ('manual',?,?,?,?)", who, days[0], days[-1], time.time())
    for d in days:
        suggest(d, int(mapping[d]), who, source="plan", plan_id=pid)
    db.run("INSERT OR REPLACE INTO approvals VALUES (?,?,?)", pid, who, time.time())
    info = plan_info(pid)
    info["hints"] = variety([(d, db.recipe(int(mapping[d]))) for d in days])
    return info


def approve(pid, who):
    """Plan als Ganzes gut finden: Ja-Stimme für jeden Plantag, an dem man noch für nichts anderes ist."""
    check_who(who)
    p = plan_info(pid)
    if not p:
        raise Error(_('Plan does not exist.'))
    for t in p["days"]:
        already = db.one("""SELECT 1 FROM votes s JOIN suggestions v ON v.id=s.suggestion_id
                           WHERE v.date=? AND s.who=? AND s.value IN ('yes','must')""", t["date"], who)
        owned = db.one("SELECT value FROM votes WHERE suggestion_id=? AND who=?", t["suggestion_id"], who)
        if not already and not (owned and owned["value"] == "no"):
            vote(t["suggestion_id"], who, "yes")
    db.run("INSERT OR REPLACE INTO approvals VALUES (?,?,?)", pid, who, time.time())
    return plan_info(pid)


def change(date, recipe_id, who, note=None, plan_id=None):
    """Für einen Tag etwas anderes vorschlagen (zum Hand- oder KI-Plan). Darüber wird dann abgestimmt."""
    return suggest(date, recipe_id, who, source="change", plan_id=None, note=note)


def cooked():
    """rezept_id -> {zuletzt: Datum, mal: Anzahl} aus den entschiedenen vergangenen Tagen (inkl. heute)."""
    res = {}
    for r in db.all("SELECT DISTINCT date FROM suggestions WHERE date<=? ORDER BY date", _iso(today())):
        rid = winner_recipe(r["date"])
        if rid:
            e = res.setdefault(rid, {"last_used": None, "times": 0})
            e["last_used"], e["times"] = r["date"], e["times"] + 1
    return res


def _last_eaten(days=28):
    res = {}
    for i in range(1, days + 1):
        d = _iso(today() - dt.timedelta(days=i))
        r = winner_recipe(d)
        if r and r not in res:
            res[r] = i
    return res


def _popular():
    p = {}
    for s in db.all("""SELECT v.recipe_id, s.value FROM votes s JOIN suggestions v ON v.id=s.suggestion_id"""):
        p[s["recipe_id"]] = p.get(s["recipe_id"], 0) + {"yes": 1, "must": 2, "no": -1}[s["value"]]
    return p


SEARCH = None    # setzt essen.py: rezeptsuche.starten(wer, start, tage, bedarf) – fehlende Rezepte im Netz suchen


def _wish_text(d):
    """Gründe („Warum?“) der Änderungen an einem Tag. Bei KI-Vorschlägen nur der übernommene Wunsch, nicht der Titel-Hinweis."""
    parts = []
    for v in db.all("SELECT source, note FROM suggestions WHERE date=? AND note IS NOT NULL", d):
        if v["source"] == "ai":
            parts += [m.group(1) for m in __import__("re").finditer(r"Wunsch: ([^·]+)", v["note"])]
        elif v["source"] in ("change", "manual", "plan"):
            parts.append(v["note"])
    return " ".join(parts)


def ai_day(who, date, reason=None, fixed=False, do_search=None):
    """„🤖 KI: etwas anderes“: für einen Tag ein anderes Gericht von der KI – auch wenn dort schon etwas steht.
    grund („Kein Fleisch“, „zu aufwendig“) gilt als Wunsch für diesen Tag und die KI lernt daraus.
    wer = HAUSHALT: Sprachassistent ohne bekannte Person – darf tauschen, stimmt aber nicht mit ab."""
    if who != HOUSEHOLD:
        check_who(who)
    if fixed:
        check_admin(who)
    if _date(date) < today():
        raise Error(_('The AI no longer suggests anything for past days.'))
    if day(date)["status"] == "fixed" and not is_admin(who):
        raise Error(_('The day was fixed by the admin – please ask an admin.'))
    with _fallback_lock:
        info = ai_plan(who, date, 1, do_search=do_search, replace={date}, reason=reason)
    if info.get("days") and not fixed:
        db.run("UPDATE suggestions SET fixed=NULL WHERE date=?", date)     # Admin ohne „Gleich festlegen“: jetzt wird abgestimmt
    t = info["days"][0] if info.get("days") else None
    if t:
        if fixed:
            fix(t["suggestion_id"], who)
        elif who in voters():
            vote(t["suggestion_id"], who, "yes")     # wie ein eigener Änderungsvorschlag: man ist selbst dafür
    info["day"] = day(date)
    return info


def ai_plan(who, start=None, days=7, rnd=None, do_search=None, replace=None, reason=None):
    """Füllt alle Tage ohne Vorschlag mit abwechslungsreichen Gerichten.

    Nur Mittagsgerichte (Einstellung), Mo–Fr höchstens so aufwendig/teuer wie eingestellt. Passt für einen Tag nichts,
    bleibt er frei und es wird im Netz nach einem gut bewerteten Rezept gesucht (danach füllt sich der Tag von selbst).
    """
    days = days_limit(days)
    import classify
    if who != HOUSEHOLD:
        check_who(who)
    do_search = (settings.value("search_recipes") if do_search is None else do_search) and SEARCH
    rnd = rnd or random.Random()
    start = _date(start) if start else today()
    data = [_iso(start + dt.timedelta(days=i)) for i in range(days)]
    recipes = [db.recipe(r["id"]) for r in db.all("SELECT id FROM recipes WHERE status IN ('ok','takeover','import_error')")]
    if not recipes:
        raise Error(_('No recipes yet.'))
    import preferences
    try:
        entries = preferences._all()
    except Exception:  # noqa: BLE001 – ohne Schlüssel/Bibliothek: ohne Vorlieben planen
        entries = []
    W = voters()
    hits = {r["id"]: preferences.hits(r, entries) for r in recipes} if entries else {}
    recipes = [r for r in recipes if not (hits.get(r["id"]) or {}).get("allergy")]     # Allergie: nie in den Plan
    egg = {r["id"]: classify.author(r) for r in recipes}
    if settings.value("only_main_dishes"):
        recipes = [r for r in recipes if egg[r["id"]]["kind"] == "main"]
    if not recipes and not do_search:
        raise Error(_('No matching recipe (allergies, main dishes only).'))
    max_effort = classify.LEVEL[settings.value("weekday_effort")]
    max_cost = classify.LEVEL[settings.value("weekday_cost")]
    stars = preferences.sections()
    eo = {r["id"]: classification(r) for r in recipes}
    repeat = int(settings.value("repeat_after_days"))
    last_used, popular = _last_eaten(max(28, repeat)), _popular()
    try:
        import pantry
        soon = {}
        for b in pantry.soon_expiring(5):
            soon.setdefault(b["ingredient"], b)
    except Exception:  # noqa: BLE001
        soon = {}
    uses = {r["id"]: [z for z in soon if any(t["name"] == z for x in r["ingredients"] for t in ingredients.split(x))] for r in recipes}
    gap = int(settings.value("same_kind_gap"))
    fixed = {}
    edge = max(1, gap - 1)
    for d in [_iso(start + dt.timedelta(days=i)) for i in range(-edge, days + edge)]:
        r = winner_recipe(d)
        if r:
            fixed[d] = r
    # frei: ohne Vorschlag – oder alle Vorschläge wurden abgelehnt (dann kommt ein Ersatz)
    replace = set(replace or ())
    empty = [d for d in data if d in replace or not db.one("SELECT 1 FROM suggestions WHERE date=?", d) or day(d)["status"] == "rejected"]
    if not empty:
        raise Error(_('All days already have suggestions.'))
    for d in empty:
        fixed.pop(d, None)          # wird neu gewählt – das bisherige Gericht zählt nicht als Nachbar/Fleischtag
    already_there = {d: {v["recipe_id"]: v["title"] for v in db.all(
        "SELECT v.recipe_id, r.title FROM suggestions v JOIN recipes r ON r.id=v.recipe_id WHERE v.date=?", d)} for d in empty}
    import learning
    # „Warum?“ bei Änderungen an diesem Tag („Kein Fleisch“, „zu aufwendig“) gilt für den Ersatz am selben Tag
    wish = {d: learning.wish(_wish_text(d) + " " + (reason or "")) for d in empty}
    # Aktivitäten (Reste, Essen gehen …) zuerst verteilen – nicht, wenn für einen Tag „etwas anderes“ gewünscht ist
    act_choice = {}
    if not replace:
        try:
            import activities
            act_choice = activities.distribute([d for d in empty if not already_there[d]], winner_recipe, rnd)
        except Exception:  # noqa: BLE001 – ohne Aktivitäten weiterplanen
            import traceback
            traceback.print_exc()
        fixed.update(act_choice)
        empty = [d for d in empty if d not in act_choice]
    try:
        g = learning.learned({r["id"]: r for r in recipes})
        learned = {r["id"]: learning.points(r, g) for r in recipes}
    except Exception:  # noqa: BLE001 – ohne Gelerntes planen
        import traceback
        traceback.print_exc()
        learned = {}
    used = set(fixed.values())
    # Schon geplante Tage (Vergangenheit und Zukunft) im Wiederhol-Abstand: dasselbe Rezept nicht kurz davor/danach
    # (vorher zählte nur schon Gegessenes – so kam z. B. ein Gericht vom Samstag am Samstag darauf noch einmal)
    far = max(repeat, 7)
    planned = {}
    for i in range(-far, days + far):
        x = _iso(start + dt.timedelta(days=i))
        if x in empty or x in act_choice:
            continue
        rid = winner_recipe(x)
        if rid:
            planned.setdefault(rid, []).append(_date(x))

    def gap_planned(d, rid):
        return min((abs((_date(d) - x).days) for x in planned.get(rid, ())), default=9999)
    choice, hints = {}, []

    def neighbour(d, delta):
        n = _iso(_date(d) + dt.timedelta(days=delta))
        rid = choice.get(n) or fixed.get(n)
        if not rid:
            return None
        return eo.get(rid) or classification(db.recipe(rid))

    def points(r):
        p = rnd.random() * 2 + min(popular.get(r["id"], 0), 6) * 0.5 + 4 * len(uses.get(r["id"], []))
        if r["id"] in stars:
            p += (stars[r["id"]] - 3) * 1.2                       # gut bewertet: öfter, schlecht: seltener
        p -= 2.5 * len([w for w in (hits.get(r["id"]) or {}).get("like_not", ()) if w in W])
        if r["id"] in last_used:
            p -= max(0, 6 - last_used[r["id"]] / 4)
        return p + learned.get(r["id"], 0)          # aus Ablehnungen und Änderungen gelernt

    row = {d: sorted(recipes, key=points, reverse=True) for d in empty}
    steps = [0]

    _kinds = {}

    def kind_by(rid):
        if rid not in _kinds:
            _kinds[rid] = dish_kind(db.recipe(rid, full=False) or {})
        return _kinds[rid]

    max_meat = int(settings.value("max_meat_days"))
    fish_fr = settings.value("fish_friday") and any(e["meat"] == "fish" for e in eo.values())
    veggie = settings.value("veggie_day")

    def meat_days(d):
        """Fleischtage in der Woche (Mo–So) von d, mit dem, was schon feststeht oder gewählt ist."""
        mo = _date(d) - dt.timedelta(days=_date(d).weekday())
        n = 0
        for i in range(7):
            x = _iso(mo + dt.timedelta(days=i))
            rid = choice.get(x) or fixed.get(x)
            if rid and (eo.get(rid) or classification(db.recipe(rid)))["meat"] == "meat":
                n += 1
        return n

    def fits(d, r, strict):
        if r["id"] in already_there[d]:
            return False                     # an diesem Tag schon vorgeschlagen (und abgelehnt)
        w = wish[d]
        if (w["without_meat"] and eo[r["id"]]["meat"] == "meat") or (w["without_fish"] and eo[r["id"]]["meat"] == "fish") \
                or eo[r["id"]]["side"] in w["without_side"] or (w["simple"] and egg[r["id"]]["effort"] != "simple") \
                or (w["cheap"] and egg[r["id"]]["cost"] != "cheap"):
            return False                     # Wunsch für genau diesen Tag
        if r["id"] in used and len(recipes) > len(empty):
            return False
        if gap_planned(d, r["id"]) < 14:
            return False                     # innerhalb von zwei Wochen nie doppelt – gilt immer (auch Samstag → Samstag)
        e, wt = eo[r["id"]], _date(d).weekday()
        if wt < 5 and (classify.LEVEL[egg[r["id"]]["effort"]] > max_effort or classify.LEVEL[egg[r["id"]]["cost"]] > max_cost):
            return False                     # werktags nichts Aufwendiges/Teures – gilt immer
        if not strict:
            return True
        if last_used.get(r["id"], 9999) + (_date(d) - today()).days < repeat:
            return False                     # vor Kurzem gegessen
        if gap_planned(d, r["id"]) < repeat:
            return False                     # steht schon kurz davor oder danach im Plan
        if veggie != "none" and settings.DAYS[wt] == veggie and e["meat"]:
            return False
        if fish_fr and wt == 4 and e["meat"] != "fish":
            return False
        if e["meat"] == "meat" and meat_days(d) >= max_meat:
            return False
        ga = kind_by(r["id"])
        if ga and gap > 1:
            for k in range(1, gap):
                for x in (_iso(_date(d) - dt.timedelta(days=k)), _iso(_date(d) + dt.timedelta(days=k))):
                    rid = choice.get(x) or fixed.get(x)
                    if rid and kind_by(rid) == ga:
                        return False
        return not _conflict(neighbour(d, -1), e) and not _conflict(e, neighbour(d, 1))

    def search(i, strict, skip=False):
        """Tag für Tag wählen, bei Sackgasse einen Schritt zurück (begrenzt, damit es schnell bleibt).
        auslassen: passt an einem Tag nichts, bleibt er frei (wahl[d] = None)."""
        if i == len(empty):
            return True
        d = empty[i]
        for r in row[d]:
            steps[0] += 1
            if steps[0] > 20000:
                return False
            if fits(d, r, strict):
                choice[d] = r["id"]
                used.add(r["id"])
                if search(i + 1, strict, skip):
                    return True
                del choice[d]
                used.discard(r["id"])
        if skip:
            choice[d] = None
            return search(i + 1, strict, skip)
        return False

    def new_begin():
        choice.clear()
        used.clear()
        used.update(fixed.values())
        steps[0] = 0

    searched = []
    if not search(0, True):
        new_begin()
        if do_search:       # lieber neue Rezepte holen als schlecht passende nehmen
            search(0, True, skip=True)
            free = [d for d in empty if not choice.get(d)]
            before = {d: meat_days(d) for d in free}
            needed = [{"date": d, "weekday": _date(d).weekday() < 5,
                       "vegetarian": (veggie != "none" and settings.DAYS[_date(d).weekday()] == veggie) or before[d] >= max_meat
                       or wish[d]["without_meat"], "replace": d in replace, "reason": reason,
                       "fish": bool(fish_fr and _date(d).weekday() == 4)} for d in free]
            searched = SEARCH(who, _iso(start), days, needed) if needed else []
            if free:
                hints = [{"days": free, "text": _("Nothing suitable for %s – I'm searching the web for well-rated recipes and will add them in a few minutes") % ", ".join(DAY_NAME[_date(d).weekday()] for d in free)}]
        else:
            search(0, False, skip=True)
            hints = variety([(d, db.recipe(choice[d])) for d in empty if choice.get(d)])
            free = [d for d in empty if not choice.get(d)]
            if free:
                hints.append({"days": free, "text": _('No matching recipe for %s') % ", ".join(DAY_NAME[_date(d).weekday()] for d in free)})
            elif not hints:
                hints = [{"days": empty, "text": _('Not enough different recipes for full variety')}]
    empty = [d for d in empty if choice.get(d)]
    choice.update(act_choice)
    empty = sorted(set(empty) | set(act_choice))
    if not empty:
        return {"id": None, "days": [], "hints": hints, "searched": searched}
    pid = db.run("INSERT INTO plans (kind, author, start, end_date, ts) VALUES ('ai',?,?,?,?)", who, empty[0], empty[-1], time.time())
    for d in empty:
        parts = []
        if already_there[d]:
            parts.append(_('Instead of “%s”') % "“, „".join(list(already_there[d].values())[-2:]))
        if reason and reason.strip():
            parts.append("Wunsch: " + reason.strip()[:80].replace("·", ","))
        if uses.get(choice[d]):
            parts.append(_('uses ') + ", ".join(_('%s (expires %s)') % (ingredients._display(z if ingredients.entry(z) else None, z),
                                                                  _date(soon[z]["expiry"]).strftime("%d.%m.")) for z in uses[choice[d]]))
        suggest(d, choice[d], "KI", source="ai", plan_id=pid, ballot=False, note=" · ".join(parts) or None)
    info = plan_info(pid)
    info["hints"] = hints
    info["searched"] = searched
    return info


def overview(start=None, days=7, who=None):
    days = days_limit(days)
    import recipe_search
    import preferences
    start = _date(start) if start else today()
    try:
        entries = preferences._all()
    except Exception:  # noqa: BLE001
        entries = []
    stars = preferences.sections()
    res = []
    for i in range(days):
        d = _iso(start + dt.timedelta(days=i))
        t = day(d)
        if t["winner"]:
            v = next(v for v in t["suggestions"] if v["id"] == t["winner"])
            t["recipe_id"] = v["recipe_id"]
        for v in t["suggestions"]:
            v["stars"] = stars.get(v["recipe_id"])
            if entries:      # nur ja/nein – wer betroffen ist, verrät der Plan nicht
                v["fits_not"] = bool(preferences.hits(db.recipe(v["recipe_id"]), entries)["allergy"])
        if who and _date(d) <= today():
            t["my_stars"] = preferences.my_at(who, d)
        if (not t["suggestions"] or t["status"] == "rejected") and d in recipe_search.running:
            t["searches"] = True          # KI sucht gerade im Netz ein Rezept für diesen Tag
        res.append(t)
    plan_ids = {v["plan_id"] for t in res for v in t["suggestions"] if v["plan_id"]}
    plans = [plan_info(p) for p in sorted(plan_ids)]
    sequence = [(t["date"], db.recipe(t["recipe_id"]) if t.get("recipe_id") else None) for t in res]
    return {"days": res, "plans": plans, "hints": variety(sequence), "voters": voters(), "admins": admins()}
