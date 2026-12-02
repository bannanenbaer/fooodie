"""Erinnerungen aufs Handy: offene Abstimmung, Auftauen am Vorabend, für den nächsten Tag noch nicht Eingekauftes.

Läuft als eigener Faden, schaut jede Minute auf die Uhr. Was an einem Tag schon verschickt wurde, steht in der Tabelle
„erinnert“ – so kommt nach einem Neustart nichts doppelt.
"""
import datetime as dt
import time
import traceback

import einstellungen
import plan
import speicher as db
import zutaten
from i18n import _

_TAGE = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _schon(art, datum):
    return db.eins("SELECT 1 FROM erinnert WHERE art=? AND datum=?", art, datum)


def _gemacht(art, datum):
    db.tu("INSERT OR IGNORE INTO erinnert VALUES (?,?)", art, datum)


def _faellig(art, jetzt):
    """True genau einmal am Tag, sobald die eingestellte Uhrzeit erreicht ist (und die Erinnerung an ist)."""
    if not einstellungen.wert(art + ("_erinnern" if art != "einkauf" else "_pruefen")):
        return False
    h, m = (int(x) for x in einstellungen.wert(art + "_uhrzeit").split(":"))
    heute = jetzt.date().isoformat()
    if (jetzt.hour, jetzt.minute) < (h, m) or _schon(art, heute):
        return False
    return True


# ---------------------------------------------------------------- die drei Prüfungen (ohne Versand – gut zu testen)
def offene_abstimmung():
    """{Name: Anzahl offener Karten}"""
    erg = {}
    for w in plan.waehler():
        n = len(plan.offene_karten(w)["karten"])
        if n:
            erg[w] = n
    return erg


def auftauen(morgen):
    """Steht morgen Fleisch oder Fisch an? -> {titel, zutaten:[…]} oder None"""
    rid = plan.gewinner_rezept(morgen.isoformat())
    if not rid:
        return None
    r = db.rezept(rid)
    teile = []
    for z in r["zutaten"]:
        for t in zutaten.zerlege(z):
            if zutaten.art_von(t["name"]) in ("fleisch", "fisch") and t["anzeige"] not in teile:
                teile.append(t["anzeige"])
    return {"titel": r["titel"], "zutaten": teile} if teile else None


def zu_pruefende_tage(heute):
    """Morgen – und solange morgen ein Tag ohne Einkauf ist, auch der Tag danach (Sa: So und Mo)."""
    kein = einstellungen.wert("kein_einkauf_tage") or []
    tage, d = [], heute + dt.timedelta(days=1)
    while True:
        tage.append(d)
        if einstellungen.TAGE[d.weekday()] not in kein or len(tage) >= 7:
            break
        d += dt.timedelta(days=1)
    # Ist morgen selbst kein Einkaufstag, muss das, was danach kommt, auch heute besorgt sein (siehe Schleife)
    return tage


def fehlender_einkauf(heute, offene_eintraege):
    """-> Liste {datum, titel, art: 'nicht_auf_liste'|'offen', zutaten:[…]} für die zu prüfenden Tage."""
    vorrat = {r["name"]: r["ist_vorrat"] for r in db.alle("SELECT name, ist_vorrat FROM vorrat")}
    offen_namen = {}
    for e in offene_eintraege:
        for t in zutaten.zerlege(e):
            offen_namen[t["name"]] = e
    erg = []
    for d in zu_pruefende_tage(heute):
        rid = plan.gewinner_rezept(d.isoformat())
        if not rid:
            continue
        r = db.rezept(rid)
        noetig = []
        for z in r["zutaten"]:
            for t in zutaten.zerlege(z):
                if not zutaten.ist_vorrat(t["name"], vorrat):
                    noetig.append(t)
        if not db.eins("SELECT 1 FROM uebernommen WHERE datum=? AND rezept_id=?", d.isoformat(), rid):
            if noetig:
                erg.append({"datum": d.isoformat(), "titel": r["titel"], "art": "nicht_auf_liste",
                            "zutaten": sorted({t["anzeige"] for t in noetig})})
            continue
        fehlt = sorted({offen_namen[t["name"]] for t in noetig if t["name"] in offen_namen})
        if fehlt:
            erg.append({"datum": d.isoformat(), "titel": r["titel"], "art": "offen", "zutaten": fehlt})
    return erg


# ---------------------------------------------------------------- Versand
def pruefen(jetzt, senden, offene_liste):
    """Eine Runde: alles Fällige verschicken. senden(namen, titel, text, ziel) ; offene_liste() -> offene Texte der Einkaufsliste."""
    heute = jetzt.date()
    if _faellig("abstimmen", jetzt):
        for w, n in offene_abstimmung().items():
            senden([w], _('🍽 Still to vote'), (_('Your vote is still missing for 1 dish – tap and swipe.') if n == 1 else
                                                 _('Your vote is still missing for %d dishes – tap and swipe.') % n), "abstimmen")
        _gemacht("abstimmen", heute.isoformat())
    if _faellig("auftauen", jetzt):
        a = auftauen(heute + dt.timedelta(days=1))
        if a:
            senden(plan.waehler(), "🧊 Ans Auftauen denken", _("Tomorrow it's %s – take %s out of the freezer if frozen.")
                   % (a["titel"], ", ".join(a["zutaten"])), "plan")
        _gemacht("auftauen", heute.isoformat())
    if _faellig("einkauf", jetzt):
        fehlt = fehlender_einkauf(heute, offene_liste())
        if fehlt:
            kein = einstellungen.wert("kein_einkauf_tage") or []
            morgen_zu = einstellungen.TAGE[(heute + dt.timedelta(days=1)).weekday()] in kein
            zeilen = []
            for f in fehlt:
                tag = _(_TAGE[dt.date.fromisoformat(f["datum"]).weekday()])
                if f["art"] == "nicht_auf_liste":
                    zeilen.append(_('%s (%s): not on the shopping list yet') % (f["titel"], tag))
                else:
                    zeilen.append(_('%s (%s): still open – %s') % (f["titel"], tag, ", ".join(f["zutaten"][:8])))
            senden(plan.waehler(), "🛒 Noch einkaufen" + (_(' – no shopping possible tomorrow!') if morgen_zu else ""), "\n".join(zeilen), "einkauf")
        _gemacht("einkauf", heute.isoformat())


def laufen(senden, offene_liste):
    while True:
        try:
            pruefen(dt.datetime.now(), senden, offene_liste)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
        time.sleep(60)
