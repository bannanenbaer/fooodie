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

import einstellungen
import speicher as db
import zutaten
from i18n import _

WERTE = ("ja", "nein", "unbedingt")
HAUSHALT = "Voice assistant"     # speaker without a known person: may suggest and swap, never votes
BEILAGEN = {"kartoffel": 'Potatoes', "nudeln": 'Pasta', "reis": "Rice"}
_KURZ = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class _Tagnamen:
    """TAGNAME[i] – kurzer Wochentag in der Sprache der Anfrage."""
    def __getitem__(self, i):
        return _(_KURZ[i])


TAGNAME = _Tagnamen()


class Fehler(Exception):
    pass


def waehler():
    roh = os.environ.get("WAEHLER", "")
    return [w.strip() for w in roh.split(",") if w.strip()]


def admins():
    """Admins (Einstellung „admins“ der App) dürfen ohne Abstimmung festlegen, Tage leeren und Pläne für alle genehmigen."""
    roh = os.environ.get("ADMINS", "")
    return [w.strip() for w in roh.split(",") if w.strip()]


def nur_lesen():
    roh = os.environ.get("NUR_LESEN", "")
    return [w.strip() for w in roh.split(",") if w.strip()]


def zugriff(wer):
    """voll = planen und abstimmen (waehler), lesen = nur ansehen, kein = „Fooodie“ bleibt zu (nur wenn nur_eingetragene an ist)."""
    if wer in waehler():
        return "voll"
    if wer in nur_lesen() or os.environ.get("NUR_EINGETRAGENE", "false").lower() != "true":
        return "lesen"
    return "kein"


_anfrage = __import__("threading").local()
MAX_TAGE = 31          # mehr Tage auf einmal gibt es nirgends (Plan, KI-Plan, Abstimmung, Einkauf) – schützt vor Lahmlegen


def anfrage_setzen(geprueft):
    """Für die laufende HTTP-Anfrage: geprüfte Person (Seitenleiste/API-Schlüssel) oder None (Name nur mitgeschickt)."""
    _anfrage.aktiv, _anfrage.wer = True, geprueft


def anfrage_ende():
    _anfrage.aktiv = False


def ist_admin(wer):
    """Admin – und bei einer Anfrage von außen auch wirklich diese Person (nicht nur ein mitgeschickter Name)."""
    if wer not in admins():
        return False
    return not getattr(_anfrage, "aktiv", False) or getattr(_anfrage, "wer", None) == wer


def pruefe_admin(wer):
    if wer not in admins():
        raise Fehler(_('Only an admin may do that (app setting “admins”).'))
    if not ist_admin(wer):
        raise Fehler(_('Admin actions only work in the Fooodie sidebar (or with an API key) – there it is certain who you are.'))


def tage_begrenzen(tage, standard=7):
    try:
        n = int(tage if tage not in (None, "") else standard)
    except (TypeError, ValueError):
        raise Fehler(_('Days must be a number.'))
    return max(1, min(MAX_TAGE, n))


def pruefe_wer(wer):
    if wer not in waehler():
        raise Fehler(_('“%s” may not vote or plan (view only).') % (wer or "unbekannt"))


def heute():
    return dt.date.today()


def _iso(d):
    return d.isoformat()


def _datum(s):
    return dt.date.fromisoformat(s)


def datum_nah(s):
    """Für neue Einträge: ein Jahr zurück bis zwei Jahre voraus (sonst wächst die Liste ohne Sinn)."""
    d = _datum(str(s or ""))
    if not -366 <= (d - heute()).days <= 731:
        raise Fehler(_('Date is too far away.'))
    return d


# ---------------------------------------------------------------- Vorschläge und Stimmen
def vorschlagen(datum, rezept_id, wer, quelle="hand", plan_id=None, notiz=None, stimme=True):
    if quelle not in ("ki", "mealie", "sprache"):
        pruefe_wer(wer)
    datum_nah(datum)
    if not db.eins("SELECT id FROM rezepte WHERE id=? AND status<>'vorschau'", rezept_id):
        raise Fehler(_('Recipe %s does not exist.') % rezept_id)
    alt = db.eins("SELECT id FROM vorschlaege WHERE datum=? AND rezept_id=?", datum, rezept_id)
    vid = alt["id"] if alt else db.tu(
        "INSERT INTO vorschlaege (datum, rezept_id, von, zeit, quelle, plan_id, notiz) VALUES (?,?,?,?,?,?,?)",
        datum, rezept_id, wer, time.time(), quelle, plan_id, notiz)
    if stimme and wer in waehler():
        abstimmen(vid, wer, "ja")
    return vid


def abstimmen(vid, wer, wert):
    pruefe_wer(wer)
    v = db.eins("SELECT * FROM vorschlaege WHERE id=?", vid)
    if not v:
        raise Fehler(_('Suggestion does not exist.'))
    if wert in (None, "", "weg"):
        db.tu("DELETE FROM stimmen WHERE vorschlag_id=? AND wer=?", vid, wer)
        return
    if wert not in WERTE:
        raise Fehler(_('Vote must be ja, nein or unbedingt.'))
    if wert in ("ja", "unbedingt"):
        # Jeder ist pro Tag nur für ein Gericht – die andere Ja-Stimme fällt weg.
        db.tu("""DELETE FROM stimmen WHERE wer=? AND wert IN ('ja','unbedingt') AND vorschlag_id IN
                 (SELECT id FROM vorschlaege WHERE datum=? AND id<>?)""", wer, v["datum"], vid)
    db.tu("INSERT OR REPLACE INTO stimmen (vorschlag_id, wer, wert, zeit) VALUES (?,?,?,?)", vid, wer, wert, time.time())
    if wert == "nein":
        ersatz(v["datum"], wer)


MAX_ERSATZ = 4      # so viele KI-Vorschläge pro Tag höchstens von selbst – danach entscheidet die Familie von Hand
_ersatz_lock = __import__("threading").Lock()   # zwei gleichzeitige 👎 (two people at once) -> nur ein Ersatz


def ersatz(datum, wer):
    """Sind alle Vorschläge eines Tages abgelehnt, schlägt die KI von selbst ein anderes Gericht vor (lernt dabei aus der Ablehnung).
    -> Plan-Info oder None. Fehler hier dürfen das Abstimmen nie stören."""
    try:
        with _ersatz_lock:
            if _datum(datum) < heute() or tag(datum)["status"] != "abgelehnt":
                return None
            if db.eins("SELECT COUNT(*) n FROM vorschlaege WHERE datum=? AND quelle='ki'", datum)["n"] >= MAX_ERSATZ:
                return None
            return ki_plan(wer, datum, 1)
    except Fehler:          # z. B. kein passendes Rezept – dann bleibt der Tag „abgelehnt“
        return None
    except Exception:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        return None


def verschieben(von, nach, wer):
    """Gerichte (mit allen Vorschlägen und Stimmen) von einem Tag auf einen anderen; ist der Zieltag belegt, wird getauscht."""
    pruefe_wer(wer)
    _datum(von), _datum(nach)
    if von == nach:
        return
    if not ist_admin(wer):
        if _datum(nach) < heute() or _datum(von) < heute():
            raise Fehler(_("Past days cannot be moved."))
        if tag(von)["status"] == "fest" or tag(nach)["status"] == "fest":
            raise Fehler(_("A day fixed by an admin can only be moved by an admin."))
    a = [r["id"] for r in db.alle("SELECT id FROM vorschlaege WHERE datum=?", von)]
    b = [r["id"] for r in db.alle("SELECT id FROM vorschlaege WHERE datum=?", nach)]
    if not a:
        raise Fehler(_('Nothing is planned on this day.'))
    for i in a:
        db.tu("UPDATE vorschlaege SET datum=? WHERE id=?", nach, i)
    for i in b:
        db.tu("UPDATE vorschlaege SET datum=? WHERE id=?", von, i)
    # Schon auf die Einkaufsliste übernommene Tage mitziehen, damit nichts doppelt draufkommt
    ua = db.alle("SELECT * FROM uebernommen WHERE datum=?", von)
    ub = db.alle("SELECT * FROM uebernommen WHERE datum=?", nach)
    db.tu("DELETE FROM uebernommen WHERE datum IN (?,?)", von, nach)
    for r in ua:
        db.tu("INSERT OR REPLACE INTO uebernommen VALUES (?,?,?)", nach, r["rezept_id"], r["zeit"])
    for r in ub:
        db.tu("INSERT OR REPLACE INTO uebernommen VALUES (?,?,?)", von, r["rezept_id"], r["zeit"])


def festlegen(vid, wer, fest=True):
    """Admin: Gericht steht für den Tag fest – egal wie abgestimmt wurde. fest=False löst das wieder."""
    pruefe_admin(wer)
    v = db.eins("SELECT * FROM vorschlaege WHERE id=?", vid)
    if not v:
        raise Fehler(_('Suggestion does not exist.'))
    db.tu("UPDATE vorschlaege SET fest=NULL WHERE datum=?", v["datum"])
    if fest:
        db.tu("UPDATE vorschlaege SET fest=? WHERE id=?", wer, vid)
    return tag(v["datum"])


def tag_leeren(datum, wer):
    """Admin: alles von einem Tag aus dem Plan nehmen (Vorschläge und Stimmen)."""
    pruefe_admin(wer)
    _datum(datum)
    try:
        import lernen
        lernen.sichern_vor_loeschen(datum, wer)
    except Exception:  # noqa: BLE001 – Lernen darf das Löschen nicht verhindern
        import traceback
        traceback.print_exc()
    for v in db.alle("SELECT id FROM vorschlaege WHERE datum=?", datum):
        db.tu("DELETE FROM stimmen WHERE vorschlag_id=?", v["id"])
    db.tu("DELETE FROM vorschlaege WHERE datum=?", datum)
    db.tu("DELETE FROM uebernommen WHERE datum=?", datum)
    return tag(datum)


def fuer_alle_genehmigen(pid, wer):
    """Admin: Hand-Plan gilt als von allen genehmigt; seine Gerichte stehen fest (auch gegen andere Vorschläge)."""
    pruefe_admin(wer)
    p = plan_info(pid)
    if not p:
        raise Fehler(_('Plan does not exist.'))
    for w in waehler():
        db.tu("INSERT OR IGNORE INTO freigaben VALUES (?,?,?)", pid, w, time.time())
    for t in p["tage"]:
        db.tu("UPDATE vorschlaege SET fest=NULL WHERE datum=?", t["datum"])
        db.tu("UPDATE vorschlaege SET fest=? WHERE id=?", wer, t["vorschlag_id"])
    return plan_info(pid)


# ---------------------------------------------------------------- Abstimmung per Benachrichtigung („Wisch-Abstimmung“)
def abstimmung_anlegen(wer, start, tage, nur=None):
    """Plan für einen Zeitraum zur Abstimmung schicken. -> (id, start, ende, anzahl Gerichte)."""
    pruefe_wer(wer)
    s = _datum(start) if start else heute()
    e = s + dt.timedelta(days=tage_begrenzen(tage) - 1)
    n = db.eins("SELECT COUNT(*) n FROM vorschlaege WHERE datum BETWEEN ? AND ?", _iso(s), _iso(e))["n"]
    if not n:
        raise Fehler(_('Nothing is planned in this period yet – add dishes first.'))
    aid = db.tu("INSERT INTO abstimmungen (von, start, ende, zeit, nur) VALUES (?,?,?,?,?)", wer, _iso(s), _iso(e), time.time(), nur)
    return {"id": aid, "start": _iso(s), "ende": _iso(e), "gerichte": n}


def offene_karten(wer):
    """Alle Gerichte aus laufenden Abstimmungen (Zeitraum nicht vorbei), zu denen „wer“ noch nichts gesagt hat."""
    if wer not in waehler():
        return {"karten": []}
    ab = db.alle("SELECT * FROM abstimmungen WHERE ende >= ? AND (nur IS NULL OR nur=?) ORDER BY zeit DESC", _iso(heute()), wer)
    karten, gesehen, von = [], set(), None
    for a in ab:
        d = max(_datum(a["start"]), heute())
        bis = min(_datum(a["ende"]), heute() + dt.timedelta(days=MAX_TAGE))      # auch alte, zu lange Einträge begrenzen
        while d <= bis:
            t = tag(_iso(d))
            if t["status"] != "fest":                       # Festgelegtes braucht keine Stimme
                for v in t["vorschlaege"]:
                    if v["id"] in gesehen or any(s["wer"] == wer for s in v["stimmen"]):
                        continue
                    gesehen.add(v["id"])
                    von = von or a["von"]
                    karten.append({"vorschlag_id": v["id"], "datum": v["datum"], "rezept_id": v["rezept_id"], "titel": v["titel"],
                                   "bild": v["bild"], "minuten": v["minuten"], "von": v["von"], "quelle": v["quelle"], "notiz": v["notiz"],
                                   "dafuer": v["dafuer"], "dagegen": v["dagegen"], "andere": len(t["vorschlaege"]) - 1})
            d += dt.timedelta(days=1)
    karten.sort(key=lambda k: (k["datum"], k["vorschlag_id"]))
    return {"karten": karten, "von": von}


def zuruecknehmen(vid, wer):
    """Eigenen Vorschlag zurückziehen (nur wenn noch niemand anderes dafür ist)."""
    pruefe_wer(wer)
    v = db.eins("SELECT * FROM vorschlaege WHERE id=?", vid)
    if not v or v["von"] != wer:
        raise Fehler(_('Only your own suggestions can be withdrawn.'))
    if db.eins("SELECT 1 FROM stimmen WHERE vorschlag_id=? AND wer<>? AND wert<>'nein'", vid, wer):
        raise Fehler(_("Others are already in favour – please don't withdraw it any more."))
    db.tu("DELETE FROM stimmen WHERE vorschlag_id=?", vid)
    db.tu("DELETE FROM vorschlaege WHERE id=?", vid)


def vorschlag_loeschen(vid, wer):
    """Einen einzelnen Vorschlag löschen (mit seinen Stimmen). Admins: jeden; alle anderen: eigene, solange niemand sonst dafür ist.
    Ein gelöschter KI-Vorschlag zählt fürs Lernen wie „aus dem Plan genommen“. -> Tag danach."""
    v = db.eins("SELECT * FROM vorschlaege WHERE id=?", vid)
    if not v:
        raise Fehler(_('Suggestion does not exist.'))
    if not ist_admin(wer):
        zuruecknehmen(vid, wer)
        return tag(v["datum"])
    try:
        import lernen
        lernen.sichern_vorschlag(v, wer)
    except Exception:  # noqa: BLE001 – Lernen darf das Löschen nicht verhindern
        import traceback
        traceback.print_exc()
    db.tu("DELETE FROM stimmen WHERE vorschlag_id=?", vid)
    db.tu("DELETE FROM vorschlaege WHERE id=?", vid)
    if not db.eins("SELECT 1 FROM vorschlaege WHERE datum=? AND rezept_id=?", v["datum"], v["rezept_id"]):
        db.tu("DELETE FROM uebernommen WHERE datum=? AND rezept_id=?", v["datum"], v["rezept_id"])   # Einkauf darf neu rechnen
    return tag(v["datum"])


GAENGE = ("vorspeise", "beilage", "nachtisch")     # starter, side, dessert


def gaenge(datum):
    """Menu of a day: starter, sides, dessert (recipe or free text)."""
    rows = db.alle("""SELECT g.*, r.titel, r.bild FROM gaenge g LEFT JOIN rezepte r ON r.id=g.rezept_id
                      WHERE g.datum=? ORDER BY g.zeit, g.id""", datum)
    for g in rows:
        g["titel"] = g["titel"] or g["text"]
    return sorted(rows, key=lambda g: GAENGE.index(g["art"]) if g["art"] in GAENGE else 9)


def gang_hinzufuegen(datum, art, wer, rezept_id=None, text=None):
    pruefe_wer(wer)
    if art not in GAENGE:
        raise Fehler(_("Course must be starter, side or dessert."))
    datum_nah(datum)
    text = str(text or "").strip()[:80] or None
    if rezept_id:
        if not db.eins("SELECT 1 FROM rezepte WHERE id=?", int(rezept_id)):
            raise Fehler(_("Recipe %s does not exist.") % rezept_id)
        text = None
    elif not text:
        raise Fehler(_("Please choose a recipe or type something."))
    if art != "beilage" and db.eins("SELECT 1 FROM gaenge WHERE datum=? AND art=?", datum, art):
        db.tu("DELETE FROM gaenge WHERE datum=? AND art=?", datum, art)      # starter/dessert: one per day, replaced
    gid = db.tu("INSERT INTO gaenge (datum, art, rezept_id, text, wer, zeit) VALUES (?,?,?,?,?,?)",
                datum, art, int(rezept_id) if rezept_id else None, text, wer, time.time())
    return {"id": gid, "gaenge": gaenge(datum)}


def gang_entfernen(gid, wer):
    pruefe_wer(wer)
    g = db.eins("SELECT * FROM gaenge WHERE id=?", int(gid))
    if not g:
        raise Fehler(_("Does not exist any more."))
    db.tu("DELETE FROM gaenge WHERE id=?", g["id"])
    return {"gaenge": gaenge(g["datum"])}


def tag(datum):
    """Alle Vorschläge eines Tages mit Stimmen und Entscheidung."""
    W = waehler()
    haelfte = len(W) / 2
    vs = db.alle("""SELECT v.*, r.titel, r.bild, r.minuten, r.quelle AS rezept_quelle, r.status = 'aktivitaet' AS aktivitaet,
                           (SELECT a.emoji FROM aktivitaeten a WHERE a.rezept_id=r.id) AS emoji
                    FROM vorschlaege v JOIN rezepte r ON r.id=v.rezept_id WHERE v.datum=? ORDER BY v.zeit, v.id""", datum)
    abgestimmt = set()
    for v in vs:
        st = db.alle("SELECT wer, wert FROM stimmen WHERE vorschlag_id=? ORDER BY zeit", v["id"])
        st = [s for s in st if s["wer"] in W]
        v["stimmen"] = st
        v["dafuer"] = [s["wer"] for s in st if s["wert"] in ("ja", "unbedingt")]
        v["dagegen"] = [s["wer"] for s in st if s["wert"] == "nein"]
        v["unbedingt"] = [s["wer"] for s in st if s["wert"] == "unbedingt"]
        abgestimmt |= {s["wer"] for s in st}
    erg = {"datum": datum, "vorschlaege": vs, "gewinner": None, "status": "leer",
           "fehlen": [w for w in W if w not in abgestimmt], "gaenge": gaenge(datum)}
    fest = next((v for v in vs if v.get("fest")), None)
    if fest:                                                   # vom Admin festgelegt – Abstimmung zählt nicht
        erg["gewinner"], erg["status"], erg["fest_von"] = fest["id"], "fest", fest["fest"]
        return erg
    kand = [v for v in vs if len(v["dagegen"]) <= haelfte]
    if not kand:
        if vs:
            erg["status"] = "abgelehnt"
        return erg
    los_ab = heute() + dt.timedelta(days=int(einstellungen.wert("los_tage_vorher")))
    if einstellungen.wert("entscheidung") == "alle":
        # Alle müssen dafür sein – sonst bleibt es offen, bis kurz vorher gelost wird
        einig = [v for v in kand if len(v["dafuer"]) == len(W) and not v["dagegen"]]
        if einig:
            erg["gewinner"], erg["status"] = einig[0]["id"], "mehrheit"
            return erg
        if _datum(datum) > los_ab:
            erg["gewinner"], erg["status"] = kand[0]["id"], "offen"
            return erg
    mehrheit = [v for v in kand if len(v["dafuer"]) > haelfte]
    if mehrheit:
        erg["gewinner"], erg["status"] = mehrheit[0]["id"], "mehrheit"
        return erg
    if len(kand) == 1:
        erg["gewinner"], erg["status"] = kand[0]["id"], "steht"   # einziger Vorschlag (z. B. aus dem Plan)
        return erg
    meiste = max(len(v["dafuer"]) for v in kand)
    oben = [v for v in kand if len(v["dafuer"]) == meiste]
    if len(oben) == 1 and not erg["fehlen"]:
        erg["gewinner"], erg["status"] = oben[0]["id"], "meiste"
        return erg
    if not erg["fehlen"] or _datum(datum) <= los_ab:
        los = random.Random("%s|%s" % (datum, ",".join(str(v["id"]) for v in oben)))  # bleibt beim Neuladen gleich
        erg["gewinner"], erg["status"] = los.choice(oben)["id"], "ausgelost"
        erg["los_unter"] = [v["id"] for v in oben]
        return erg
    erg["gewinner"], erg["status"] = oben[0]["id"], "offen"    # vorläufig, es fehlen noch Stimmen
    return erg


def gewinner_rezept(datum):
    t = tag(datum)
    if not t["gewinner"]:
        return None
    return next(v["rezept_id"] for v in t["vorschlaege"] if v["id"] == t["gewinner"])


# ---------------------------------------------------------------- Einordnung und Abwechslung
_FLEISCH_WORT = __import__("re").compile(
    r"\brind|\bschwein|hähnchen|hühnchen|\bhuhn|hühner|suppenhuhn|\bpute|geflügel|chicken|beef|pork|"
    r"\bspeck|bacon|pancetta|schinken|prosciutto|serrano|\bwurst|würst|wurst\b|salami|salsiccia|chorizo|cabanossi|lyoner|"
    r"\bhack|\bmett\b|mettwurst|frikadell|kass?ler|kasseler|leberkäse|fleischkäse|kalb|\blamm|\bente\b|entenbrust|\bgans|"
    r"hirsch|\breh\b|rehkeule|rehrücken|wildschwein|wildfond|ochse|gulasch|corned|fleisch(?!tomate|los)")
_FISCH_WORT = __import__("re").compile(
    r"fisch|hering|matjes|makrele|zander|dorade|muschel|calamar|scampi|garnele|krabbe|sardell|sardine|anchovi|"
    r"kabeljau|seelachs|lachs|forelle|scholle|pangasius|rotbarsch|surimi|shrimp")
_KEIN_FLEISCH = __import__("re").compile(r"vegetarisch|veggie|vegan|fleischlos|ersatz|soja|tofu|seitan|ohne fleisch|pilzgulasch|gemüsegulasch")


def _fleisch_nach_wort(zeilen):
    """Ersatz, wenn der Zutaten-Katalog nichts erkennt („Kassler“, „Fischstäbchen“): nach Wörtern in den Zutatenzeilen."""
    erg = []
    for z in zeilen:
        t = str(z or "").lower()
        if t.lstrip().startswith("##") or _KEIN_FLEISCH.search(t):
            continue
        if _FISCH_WORT.search(t):
            erg.append("fisch")
        elif _FLEISCH_WORT.search(t):
            erg.append("fleisch")
    return erg


def einordnung(rezept):
    """{'fleisch': 'fleisch'|'fisch'|None, 'beilage': 'kartoffel'|'nudeln'|'reis'|None}"""
    arten = []
    for z in rezept.get("zutaten") or []:
        ersatz = bool(_KEIN_FLEISCH.search(str(z or "").lower()))       # „vegetarisches Hack“, „Tofu-Würstchen“
        for t in zutaten.zerlege(z):
            a = zutaten.art_von(t["name"])
            if a and not (ersatz and a in ("fleisch", "fisch")):
                arten.append(a)
    # Titel nur, wenn das Rezept keine Zutaten hat („Pfannkuchen-Spaghetti“ sind keine Nudeln)
    for wort in ([] if rezept.get("zutaten") else (rezept.get("titel") or "").replace("-", " ").split()):
        k = zutaten.katalog_suche(wort)
        a = zutaten.art_von(k) if k else None
        if a:
            arten.append(a)
    if "fleisch" not in arten and "fisch" not in arten:
        arten += _fleisch_nach_wort(rezept.get("zutaten") or [])
    fleisch = "fleisch" if "fleisch" in arten else ("fisch" if "fisch" in arten else None)
    beilage = next((a for a in ("kartoffel", "nudeln", "reis") if a in arten), None)
    return {"fleisch": fleisch, "beilage": beilage}


GERICHTSARTEN = [   # (Art, Wörter im Titel) – gleiche Art nicht kurz hintereinander („jeden Tag was anderes“)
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


def gerichtsart(rezept):
    import re
    t = (rezept.get("titel") or "").lower()
    return next((name for name, muster in GERICHTSARTEN if re.search(muster, t)), None)


def _konflikt(a, b):
    """Gründe, warum zwei Gerichte nicht direkt hintereinander passen."""
    g = []
    if a and b:
        if a["fleisch"] == "fleisch" and b["fleisch"] == "fleisch" and einstellungen.wert("fleisch_nicht_hintereinander"):
            g.append(_("meat twice"))
        if a["beilage"] and a["beilage"] == b["beilage"] and einstellungen.wert("beilage_nicht_hintereinander"):
            g.append(_("%s twice") % _(BEILAGEN[a["beilage"]]))
    return g


def abwechslung(folge):
    """folge: [(datum, rezept_dict|None)] in Tagesreihenfolge -> Hinweise."""
    hinweise = []
    eo = [(d, einordnung(r) if r else None, r) for d, r in folge]
    for (d1, a, r1), (d2, b, r2) in zip(eo, eo[1:]):
        if (_datum(d2) - _datum(d1)).days != 1:
            continue
        for grund in _konflikt(a, b):
            hinweise.append({"tage": [d1, d2], "text": _('%s and %s: %s in a row') % (
                TAGNAME[_datum(d1).weekday()], TAGNAME[_datum(d2).weekday()], grund)})
    return hinweise


# ---------------------------------------------------------------- Pläne
def plan_info(pid):
    p = db.eins("SELECT * FROM plaene WHERE id=?", pid)
    if not p:
        return None
    W = waehler()
    p["freigaben"] = [f["wer"] for f in db.alle("SELECT wer FROM freigaben WHERE plan_id=? ORDER BY zeit", pid) if f["wer"] in W]
    p["genehmigt"] = p["art"] == "ki" or len(p["freigaben"]) > len(W) / 2
    p["fehlen"] = [w for w in W if w not in p["freigaben"]] if p["art"] == "hand" else []
    p["tage"] = [dict(datum=v["datum"], rezept_id=v["rezept_id"], vorschlag_id=v["id"]) for v in
                 db.alle("SELECT * FROM vorschlaege WHERE plan_id=? ORDER BY datum", pid)]
    return p


def hand_plan(wer, zuordnung):
    """zuordnung: {datum: rezept_id}. Legt einen Plan an, der von den anderen genehmigt werden muss."""
    pruefe_wer(wer)
    if not zuordnung or not isinstance(zuordnung, dict):
        raise Fehler(_('The plan is empty.'))
    if len(zuordnung) > MAX_TAGE:
        raise Fehler(_('At most %d days at once.') % MAX_TAGE)
    for d in zuordnung:
        if not -1 <= (_datum(d) - heute()).days <= 90:
            raise Fehler(_('Only days from today (up to three months ahead).'))
    tage = sorted(zuordnung)
    pid = db.tu("INSERT INTO plaene (art, von, start, ende, zeit) VALUES ('hand',?,?,?,?)", wer, tage[0], tage[-1], time.time())
    for d in tage:
        vorschlagen(d, int(zuordnung[d]), wer, quelle="plan", plan_id=pid)
    db.tu("INSERT OR REPLACE INTO freigaben VALUES (?,?,?)", pid, wer, time.time())
    info = plan_info(pid)
    info["hinweise"] = abwechslung([(d, db.rezept(int(zuordnung[d]))) for d in tage])
    return info


def genehmigen(pid, wer):
    """Plan als Ganzes gut finden: Ja-Stimme für jeden Plantag, an dem man noch für nichts anderes ist."""
    pruefe_wer(wer)
    p = plan_info(pid)
    if not p:
        raise Fehler(_('Plan does not exist.'))
    for t in p["tage"]:
        schon = db.eins("""SELECT 1 FROM stimmen s JOIN vorschlaege v ON v.id=s.vorschlag_id
                           WHERE v.datum=? AND s.wer=? AND s.wert IN ('ja','unbedingt')""", t["datum"], wer)
        eigene = db.eins("SELECT wert FROM stimmen WHERE vorschlag_id=? AND wer=?", t["vorschlag_id"], wer)
        if not schon and not (eigene and eigene["wert"] == "nein"):
            abstimmen(t["vorschlag_id"], wer, "ja")
    db.tu("INSERT OR REPLACE INTO freigaben VALUES (?,?,?)", pid, wer, time.time())
    return plan_info(pid)


def aenderung(datum, rezept_id, wer, notiz=None, plan_id=None):
    """Für einen Tag etwas anderes vorschlagen (zum Hand- oder KI-Plan). Darüber wird dann abgestimmt."""
    return vorschlagen(datum, rezept_id, wer, quelle="aenderung", plan_id=None, notiz=notiz)


def gekocht():
    """rezept_id -> {zuletzt: Datum, mal: Anzahl} aus den entschiedenen vergangenen Tagen (inkl. heute)."""
    erg = {}
    for r in db.alle("SELECT DISTINCT datum FROM vorschlaege WHERE datum<=? ORDER BY datum", _iso(heute())):
        rid = gewinner_rezept(r["datum"])
        if rid:
            e = erg.setdefault(rid, {"zuletzt": None, "mal": 0})
            e["zuletzt"], e["mal"] = r["datum"], e["mal"] + 1
    return erg


def _zuletzt_gegessen(tage=28):
    erg = {}
    for i in range(1, tage + 1):
        d = _iso(heute() - dt.timedelta(days=i))
        r = gewinner_rezept(d)
        if r and r not in erg:
            erg[r] = i
    return erg


def _beliebt():
    p = {}
    for s in db.alle("""SELECT v.rezept_id, s.wert FROM stimmen s JOIN vorschlaege v ON v.id=s.vorschlag_id"""):
        p[s["rezept_id"]] = p.get(s["rezept_id"], 0) + {"ja": 1, "unbedingt": 2, "nein": -1}[s["wert"]]
    return p


SUCHE = None    # setzt essen.py: rezeptsuche.starten(wer, start, tage, bedarf) – fehlende Rezepte im Netz suchen


def _wunsch_text(d):
    """Gründe („Warum?“) der Änderungen an einem Tag. Bei KI-Vorschlägen nur der übernommene Wunsch, nicht der Titel-Hinweis."""
    teile = []
    for v in db.alle("SELECT quelle, notiz FROM vorschlaege WHERE datum=? AND notiz IS NOT NULL", d):
        if v["quelle"] == "ki":
            teile += [m.group(1) for m in __import__("re").finditer(r"Wunsch: ([^·]+)", v["notiz"])]
        elif v["quelle"] in ("aenderung", "hand", "plan"):
            teile.append(v["notiz"])
    return " ".join(teile)


def ki_tag(wer, datum, grund=None, fest=False, suchen=None):
    """„🤖 KI: etwas anderes“: für einen Tag ein anderes Gericht von der KI – auch wenn dort schon etwas steht.
    grund („Kein Fleisch“, „zu aufwendig“) gilt als Wunsch für diesen Tag und die KI lernt daraus.
    wer = HAUSHALT: Sprachassistent ohne bekannte Person – darf tauschen, stimmt aber nicht mit ab."""
    if wer != HAUSHALT:
        pruefe_wer(wer)
    if fest:
        pruefe_admin(wer)
    if _datum(datum) < heute():
        raise Fehler(_('The AI no longer suggests anything for past days.'))
    if tag(datum)["status"] == "fest" and not ist_admin(wer):
        raise Fehler(_('The day was fixed by the admin – please ask an admin.'))
    with _ersatz_lock:
        info = ki_plan(wer, datum, 1, suchen=suchen, ersetzen={datum}, grund=grund)
    if info.get("tage") and not fest:
        db.tu("UPDATE vorschlaege SET fest=NULL WHERE datum=?", datum)     # Admin ohne „Gleich festlegen“: jetzt wird abgestimmt
    t = info["tage"][0] if info.get("tage") else None
    if t:
        if fest:
            festlegen(t["vorschlag_id"], wer)
        elif wer in waehler():
            abstimmen(t["vorschlag_id"], wer, "ja")     # wie ein eigener Änderungsvorschlag: man ist selbst dafür
    info["tag"] = tag(datum)
    return info


def ki_plan(wer, start=None, tage=7, zufall=None, suchen=None, ersetzen=None, grund=None):
    """Füllt alle Tage ohne Vorschlag mit abwechslungsreichen Gerichten.

    Nur Mittagsgerichte (Einstellung), Mo–Fr höchstens so aufwendig/teuer wie eingestellt. Passt für einen Tag nichts,
    bleibt er frei und es wird im Netz nach einem gut bewerteten Rezept gesucht (danach füllt sich der Tag von selbst).
    """
    tage = tage_begrenzen(tage)
    import auswahl
    if wer != HAUSHALT:
        pruefe_wer(wer)
    suchen = (einstellungen.wert("rezepte_suchen") if suchen is None else suchen) and SUCHE
    zufall = zufall or random.Random()
    start = _datum(start) if start else heute()
    daten = [_iso(start + dt.timedelta(days=i)) for i in range(tage)]
    rezepte = [db.rezept(r["id"]) for r in db.alle("SELECT id FROM rezepte WHERE status IN ('ok','uebernahme','import_fehler')")]
    if not rezepte:
        raise Fehler(_('No recipes yet.'))
    import vorlieben
    try:
        eintraege = vorlieben._alle()
    except Exception:  # noqa: BLE001 – ohne Schlüssel/Bibliothek: ohne Vorlieben planen
        eintraege = []
    W = waehler()
    treffer = {r["id"]: vorlieben.trifft(r, eintraege) for r in rezepte} if eintraege else {}
    rezepte = [r for r in rezepte if not (treffer.get(r["id"]) or {}).get("allergie")]     # Allergie: nie in den Plan
    ei = {r["id"]: auswahl.von(r) for r in rezepte}
    if einstellungen.wert("nur_hauptgerichte"):
        rezepte = [r for r in rezepte if ei[r["id"]]["art"] == "haupt"]
    if not rezepte and not suchen:
        raise Fehler(_('No matching recipe (allergies, main dishes only).'))
    max_aufwand = auswahl.STUFE[einstellungen.wert("werktags_aufwand")]
    max_kosten = auswahl.STUFE[einstellungen.wert("werktags_kosten")]
    sterne = vorlieben.schnitte()
    eo = {r["id"]: einordnung(r) for r in rezepte}
    wiederholen = int(einstellungen.wert("wiederholen_nach_tagen"))
    zuletzt, beliebt = _zuletzt_gegessen(max(28, wiederholen)), _beliebt()
    try:
        import vorrat
        bald = {}
        for b in vorrat.bald_ablaufend(5):
            bald.setdefault(b["zutat"], b)
    except Exception:  # noqa: BLE001
        bald = {}
    nutzt = {r["id"]: [z for z in bald if any(t["name"] == z for x in r["zutaten"] for t in zutaten.zerlege(x))] for r in rezepte}
    abstand = int(einstellungen.wert("gleiche_art_abstand"))
    fest = {}
    rand = max(1, abstand - 1)
    for d in [_iso(start + dt.timedelta(days=i)) for i in range(-rand, tage + rand)]:
        r = gewinner_rezept(d)
        if r:
            fest[d] = r
    # frei: ohne Vorschlag – oder alle Vorschläge wurden abgelehnt (dann kommt ein Ersatz)
    ersetzen = set(ersetzen or ())
    leer = [d for d in daten if d in ersetzen or not db.eins("SELECT 1 FROM vorschlaege WHERE datum=?", d) or tag(d)["status"] == "abgelehnt"]
    if not leer:
        raise Fehler(_('All days already have suggestions.'))
    for d in leer:
        fest.pop(d, None)          # wird neu gewählt – das bisherige Gericht zählt nicht als Nachbar/Fleischtag
    schon_da = {d: {v["rezept_id"]: v["titel"] for v in db.alle(
        "SELECT v.rezept_id, r.titel FROM vorschlaege v JOIN rezepte r ON r.id=v.rezept_id WHERE v.datum=?", d)} for d in leer}
    import lernen
    # „Warum?“ bei Änderungen an diesem Tag („Kein Fleisch“, „zu aufwendig“) gilt für den Ersatz am selben Tag
    wunsch = {d: lernen.wunsch(_wunsch_text(d) + " " + (grund or "")) for d in leer}
    # Aktivitäten (Reste, Essen gehen …) zuerst verteilen – nicht, wenn für einen Tag „etwas anderes“ gewünscht ist
    akt_wahl = {}
    if not ersetzen:
        try:
            import aktivitaeten
            akt_wahl = aktivitaeten.verteilen([d for d in leer if not schon_da[d]], gewinner_rezept, zufall)
        except Exception:  # noqa: BLE001 – ohne Aktivitäten weiterplanen
            import traceback
            traceback.print_exc()
        fest.update(akt_wahl)
        leer = [d for d in leer if d not in akt_wahl]
    try:
        g = lernen.gelernt({r["id"]: r for r in rezepte})
        gelernt = {r["id"]: lernen.punkte(r, g) for r in rezepte}
    except Exception:  # noqa: BLE001 – ohne Gelerntes planen
        import traceback
        traceback.print_exc()
        gelernt = {}
    benutzt = set(fest.values())
    # Schon geplante Tage (Vergangenheit und Zukunft) im Wiederhol-Abstand: dasselbe Rezept nicht kurz davor/danach
    # (vorher zählte nur schon Gegessenes – so kam z. B. ein Gericht vom Samstag am Samstag darauf noch einmal)
    weite = max(wiederholen, 7)
    geplant = {}
    for i in range(-weite, tage + weite):
        x = _iso(start + dt.timedelta(days=i))
        if x in leer or x in akt_wahl:
            continue
        rid = gewinner_rezept(x)
        if rid:
            geplant.setdefault(rid, []).append(_datum(x))

    def abstand_geplant(d, rid):
        return min((abs((_datum(d) - x).days) for x in geplant.get(rid, ())), default=9999)
    wahl, hinweise = {}, []

    def nachbar(d, delta):
        n = _iso(_datum(d) + dt.timedelta(days=delta))
        rid = wahl.get(n) or fest.get(n)
        if not rid:
            return None
        return eo.get(rid) or einordnung(db.rezept(rid))

    def punkte(r):
        p = zufall.random() * 2 + min(beliebt.get(r["id"], 0), 6) * 0.5 + 4 * len(nutzt.get(r["id"], []))
        if r["id"] in sterne:
            p += (sterne[r["id"]] - 3) * 1.2                       # gut bewertet: öfter, schlecht: seltener
        p -= 2.5 * len([w for w in (treffer.get(r["id"]) or {}).get("mag_nicht", ()) if w in W])
        if r["id"] in zuletzt:
            p -= max(0, 6 - zuletzt[r["id"]] / 4)
        return p + gelernt.get(r["id"], 0)          # aus Ablehnungen und Änderungen gelernt

    reihe = {d: sorted(rezepte, key=punkte, reverse=True) for d in leer}
    schritte = [0]

    _arten = {}

    def art_von(rid):
        if rid not in _arten:
            _arten[rid] = gerichtsart(db.rezept(rid, voll=False) or {})
        return _arten[rid]

    max_fleisch = int(einstellungen.wert("max_fleisch_tage"))
    fisch_fr = einstellungen.wert("fisch_freitag") and any(e["fleisch"] == "fisch" for e in eo.values())
    veggie = einstellungen.wert("veggie_tag")

    def fleischtage(d):
        """Fleischtage in der Woche (Mo–So) von d, mit dem, was schon feststeht oder gewählt ist."""
        mo = _datum(d) - dt.timedelta(days=_datum(d).weekday())
        n = 0
        for i in range(7):
            x = _iso(mo + dt.timedelta(days=i))
            rid = wahl.get(x) or fest.get(x)
            if rid and (eo.get(rid) or einordnung(db.rezept(rid)))["fleisch"] == "fleisch":
                n += 1
        return n

    def passt(d, r, streng):
        if r["id"] in schon_da[d]:
            return False                     # an diesem Tag schon vorgeschlagen (und abgelehnt)
        w = wunsch[d]
        if (w["ohne_fleisch"] and eo[r["id"]]["fleisch"] == "fleisch") or (w["ohne_fisch"] and eo[r["id"]]["fleisch"] == "fisch") \
                or eo[r["id"]]["beilage"] in w["ohne_beilage"] or (w["einfach"] and ei[r["id"]]["aufwand"] != "einfach") \
                or (w["guenstig"] and ei[r["id"]]["kosten"] != "guenstig"):
            return False                     # Wunsch für genau diesen Tag
        if r["id"] in benutzt and len(rezepte) > len(leer):
            return False
        if abstand_geplant(d, r["id"]) < 14:
            return False                     # innerhalb von zwei Wochen nie doppelt – gilt immer (auch Samstag → Samstag)
        e, wt = eo[r["id"]], _datum(d).weekday()
        if wt < 5 and (auswahl.STUFE[ei[r["id"]]["aufwand"]] > max_aufwand or auswahl.STUFE[ei[r["id"]]["kosten"]] > max_kosten):
            return False                     # werktags nichts Aufwendiges/Teures – gilt immer
        if not streng:
            return True
        if zuletzt.get(r["id"], 9999) + (_datum(d) - heute()).days < wiederholen:
            return False                     # vor Kurzem gegessen
        if abstand_geplant(d, r["id"]) < wiederholen:
            return False                     # steht schon kurz davor oder danach im Plan
        if veggie != "kein" and einstellungen.TAGE[wt] == veggie and e["fleisch"]:
            return False
        if fisch_fr and wt == 4 and e["fleisch"] != "fisch":
            return False
        if e["fleisch"] == "fleisch" and fleischtage(d) >= max_fleisch:
            return False
        ga = art_von(r["id"])
        if ga and abstand > 1:
            for k in range(1, abstand):
                for x in (_iso(_datum(d) - dt.timedelta(days=k)), _iso(_datum(d) + dt.timedelta(days=k))):
                    rid = wahl.get(x) or fest.get(x)
                    if rid and art_von(rid) == ga:
                        return False
        return not _konflikt(nachbar(d, -1), e) and not _konflikt(e, nachbar(d, 1))

    def suche(i, streng, auslassen=False):
        """Tag für Tag wählen, bei Sackgasse einen Schritt zurück (begrenzt, damit es schnell bleibt).
        auslassen: passt an einem Tag nichts, bleibt er frei (wahl[d] = None)."""
        if i == len(leer):
            return True
        d = leer[i]
        for r in reihe[d]:
            schritte[0] += 1
            if schritte[0] > 20000:
                return False
            if passt(d, r, streng):
                wahl[d] = r["id"]
                benutzt.add(r["id"])
                if suche(i + 1, streng, auslassen):
                    return True
                del wahl[d]
                benutzt.discard(r["id"])
        if auslassen:
            wahl[d] = None
            return suche(i + 1, streng, auslassen)
        return False

    def neu_anfangen():
        wahl.clear()
        benutzt.clear()
        benutzt.update(fest.values())
        schritte[0] = 0

    gesucht = []
    if not suche(0, True):
        neu_anfangen()
        if suchen:       # lieber neue Rezepte holen als schlecht passende nehmen
            suche(0, True, auslassen=True)
            frei = [d for d in leer if not wahl.get(d)]
            vor = {d: fleischtage(d) for d in frei}
            bedarf = [{"datum": d, "werktag": _datum(d).weekday() < 5,
                       "vegetarisch": (veggie != "kein" and einstellungen.TAGE[_datum(d).weekday()] == veggie) or vor[d] >= max_fleisch
                       or wunsch[d]["ohne_fleisch"], "ersetzen": d in ersetzen, "grund": grund,
                       "fisch": bool(fisch_fr and _datum(d).weekday() == 4)} for d in frei]
            gesucht = SUCHE(wer, _iso(start), tage, bedarf) if bedarf else []
            if frei:
                hinweise = [{"tage": frei, "text": _("Nothing suitable for %s – I'm searching the web for well-rated recipes and will add them in a few minutes") % ", ".join(TAGNAME[_datum(d).weekday()] for d in frei)}]
        else:
            suche(0, False, auslassen=True)
            hinweise = abwechslung([(d, db.rezept(wahl[d])) for d in leer if wahl.get(d)])
            frei = [d for d in leer if not wahl.get(d)]
            if frei:
                hinweise.append({"tage": frei, "text": _('No matching recipe for %s') % ", ".join(TAGNAME[_datum(d).weekday()] for d in frei)})
            elif not hinweise:
                hinweise = [{"tage": leer, "text": _('Not enough different recipes for full variety')}]
    leer = [d for d in leer if wahl.get(d)]
    wahl.update(akt_wahl)
    leer = sorted(set(leer) | set(akt_wahl))
    if not leer:
        return {"id": None, "tage": [], "hinweise": hinweise, "gesucht": gesucht}
    pid = db.tu("INSERT INTO plaene (art, von, start, ende, zeit) VALUES ('ki',?,?,?,?)", wer, leer[0], leer[-1], time.time())
    for d in leer:
        teile = []
        if schon_da[d]:
            teile.append(_('Instead of “%s”') % "“, „".join(list(schon_da[d].values())[-2:]))
        if grund and grund.strip():
            teile.append("Wunsch: " + grund.strip()[:80].replace("·", ","))
        if nutzt.get(wahl[d]):
            teile.append(_('uses ') + ", ".join(_('%s (expires %s)') % (zutaten._anzeige(z if zutaten.eintrag(z) else None, z),
                                                                  _datum(bald[z]["ablauf"]).strftime("%d.%m.")) for z in nutzt[wahl[d]]))
        vorschlagen(d, wahl[d], "KI", quelle="ki", plan_id=pid, stimme=False, notiz=" · ".join(teile) or None)
    info = plan_info(pid)
    info["hinweise"] = hinweise
    info["gesucht"] = gesucht
    return info


def uebersicht(start=None, tage=7, wer=None):
    tage = tage_begrenzen(tage)
    import rezeptsuche
    import vorlieben
    start = _datum(start) if start else heute()
    try:
        eintraege = vorlieben._alle()
    except Exception:  # noqa: BLE001
        eintraege = []
    sterne = vorlieben.schnitte()
    erg = []
    for i in range(tage):
        d = _iso(start + dt.timedelta(days=i))
        t = tag(d)
        if t["gewinner"]:
            v = next(v for v in t["vorschlaege"] if v["id"] == t["gewinner"])
            t["rezept_id"] = v["rezept_id"]
        for v in t["vorschlaege"]:
            v["sterne"] = sterne.get(v["rezept_id"])
            if eintraege:      # nur ja/nein – wer betroffen ist, verrät der Plan nicht
                v["passt_nicht"] = bool(vorlieben.trifft(db.rezept(v["rezept_id"]), eintraege)["allergie"])
        if wer and _datum(d) <= heute():
            t["meine_sterne"] = vorlieben.meine_am(wer, d)
        if (not t["vorschlaege"] or t["status"] == "abgelehnt") and d in rezeptsuche.laufend:
            t["sucht"] = True          # KI sucht gerade im Netz ein Rezept für diesen Tag
        erg.append(t)
    plan_ids = {v["plan_id"] for t in erg for v in t["vorschlaege"] if v["plan_id"]}
    plaene = [plan_info(p) for p in sorted(plan_ids)]
    folge = [(t["datum"], db.rezept(t["rezept_id"]) if t.get("rezept_id") else None) for t in erg]
    return {"tage": erg, "plaene": plaene, "hinweise": abwechslung(folge), "waehler": waehler(), "admins": admins()}
