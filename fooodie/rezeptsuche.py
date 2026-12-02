"""Fehlen dem KI-Plan passende Rezepte: im Netz suchen und das am besten bewertete importieren.

Ablauf (eigener Faden, dauert ein paar Minuten):
1. Gerichtsideen von der KI (passend zum Tag: werktags einfach/günstig, vegetarisch, Fisch …), sonst aus einer Liste.
2. Suche: Google über Gemini (wenn ein Gemini-Schlüssel eingetragen ist), sonst DuckDuckGo.
3. Jede Trefferseite lesen: nur echte Rezepte (schema.org/Recipe) mit Bewertung; Chefkoch, REWE, EDEKA nicht.
4. Das am besten bewertete importieren (Sterne, gewichtet nach Anzahl der Bewertungen), dann die leeren Tage füllen.
"""
import html
import json
import random
import re
import threading
import time
import traceback
import urllib.parse
import urllib.request

import auswahl
import ki
import plan
import rezeptimport
import speicher as db
from i18n import _

AUSLASSEN = ("chefkoch.", "rewe.de", "edeka.de", "youtube.", "pinterest.", "instagram.", "facebook.", "tiktok.",
             "amazon.", "ebay.")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
IDEEN = {
    "werktag": ['Vegetable stir-fry with rice', "Nudelauflauf", 'Lentil dal', 'Chicken and rice pan', "Kartoffelsuppe",
                "Gnocchi-Pfanne", "Shakshuka", 'Chili sin carne', 'Fried potatoes with fried egg', 'Tortellini in cream sauce',
                'Minced meat and leek soup', 'Vegetable curry', 'Savoury pancakes', 'Potato and vegetable traybake',
                "Spinat-Lasagne", 'Rice pan with vegetables', 'Pasta with broccoli', 'Chicken wraps'],
    "vegetarisch": ['Vegetable curry', 'Lentil dal', 'Cheese spaetzle', 'Vegetable lasagne', 'Potato and spinach bake',
                    'Pasta with tomato cream sauce', 'Vegetable soup', "Shakshuka", 'Chickpea curry', 'Roast vegetables with feta'],
    "fisch": ['Homemade fish fingers', 'Salmon with roast vegetables', 'Pollock with potatoes', 'Fish pan with rice',
              'Pasta with tuna', 'Fried fish with potato salad'],
    "wochenende": ["Schweinebraten", "Rinderrouladen", "Lasagne", 'Oven-baked chicken legs', 'Goulash',
                   'Schnitzel with potato salad', "Hackbraten", 'Baked potatoes with quark'],
}
importieren = None      # setzt essen.py: (url, wer) -> Import-Auftrag
melden = None           # setzt essen.py: (titel, text) -> Nachricht an HA
laufend = {}            # datum -> Startzeit (für die Anzeige „sucht …“)
_lock = threading.Lock()


def _art(b):
    return "fisch" if b.get("fisch") else ("vegetarisch" if b.get("vegetarisch") else ("werktag" if b.get("werktag") else "wochenende"))


def ideen(b, n=4):
    """Gerichtsideen für einen Tag. Erst die KI, sonst die Liste. Bekannte Titel werden ausgelassen."""
    titel = [r["titel"] for r in db.alle("SELECT titel FROM rezepte WHERE status='ok'")]
    wunsch = [_('main dish for a family of 3')]
    if b.get("werktag"):
        wunsch.append(_('everyday: at most 40 minutes, easy, inexpensive ingredients'))
    if b.get("vegetarisch"):
        wunsch.append("vegetarisch")
    if b.get("fisch"):
        wunsch.append(_('with fish'))
    if b.get("ohne"):
        wunsch.append(_('not with %s as the main ingredient') % _(' or ').join(b["ohne"]))
    try:
        a, _x = ki.frage_json(
            _('Suggest %d different dish names (just the name, e.g. "Lentil dal"): %s. Not these (already exist): %s. Answer only as JSON: {"gerichte": ["..."]}') % (
                n, "; ".join(wunsch), "; ".join(titel[:150])))
        neu = [str(g).strip() for g in (a or {}).get("gerichte") or [] if 3 <= len(str(g).strip()) <= 60]
    except Exception:  # noqa: BLE001
        neu = []
    if len(neu) < 2:
        liste = [g for g in IDEEN[_art(b)] if not any(g.lower() in t.lower() for t in titel)]
        random.shuffle(liste)
        neu += liste
    return neu[:n]


def _holen(url, timeout=20):
    """Seite holen – über den Netz-Schutz: nichts im eigenen Netz, auch nicht über eine Umleitung."""
    import netz
    inhalt, _typ, ende = netz.holen(url, {"User-Agent": UA, "Accept-Language": "de-DE,de;q=0.9"}, timeout=timeout, max_bytes=3_000_000)
    return ende, inhalt.decode("utf-8", "replace")


def ddg_links(frage):
    _, seite = _holen("https://html.duckduckgo.com/html/?q=" + urllib.parse.quote_plus(frage))
    links = []
    for h in re.findall(r'class="result__a" href="([^"]+)"', seite):
        h = html.unescape(h)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(h).query)
        u = (q.get("uddg") or [h])[0]
        if u.startswith("http") and u not in links:
            links.append(u)
    return links


def suchen(gericht):
    """-> Links zu Rezeptseiten (Google über Gemini, sonst DuckDuckGo)."""
    links = []
    if ki.gemini_schluessel():
        try:
            links = ki.google_links(_('Find well-rated recipes for “%s” (recipe pages with star ratings).') % gericht)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
    if not links:
        links = ddg_links(_('%s recipe') % gericht)
    return links


def bewertung(url):
    """Rezeptseite lesen -> {url, titel, sterne, stimmen, minuten, zutaten} oder None (kein Rezept / gesperrt)."""
    if any(a in url for a in AUSLASSEN) and "vertexaisearch" not in url:
        return None
    try:
        ziel, seite = _holen(url)
    except Exception:  # noqa: BLE001
        return None
    if any(a in ziel for a in AUSLASSEN):
        return None
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', seite, re.S | re.I):
        try:
            r = rezeptimport._suche_recipe(json.loads(block, strict=False))
        except ValueError:
            continue
        if not r:
            continue
        ag = r.get("aggregateRating") or {}
        if isinstance(ag, list):
            ag = ag[0] if ag else {}
        try:
            wert = float(str(ag.get("ratingValue") or 0).replace(",", "."))
            best = float(str(ag.get("bestRating") or 5).replace(",", ".")) or 5
            stimmen = int(float(str(ag.get("ratingCount") or ag.get("reviewCount") or 0)))
        except (TypeError, ValueError):
            wert, best, stimmen = 0, 5, 0
        zut = r.get("recipeIngredient") or []
        return {"url": ziel.split("#")[0], "titel": rezeptimport._text(r.get("name")), "sterne": round(wert * 5 / best, 2),
                "stimmen": stimmen, "minuten": rezeptimport._minuten(r.get("totalTime")) or rezeptimport._minuten(r.get("cookTime")),
                "zutaten": [rezeptimport._text(z) for z in (zut if isinstance(zut, list) else [zut])]}
    return None


def punkte(k):
    """Sterne, gewichtet nach Anzahl der Bewertungen (wenige Stimmen zählen weniger)."""
    return (k["stimmen"] * k["sterne"] + 10 * 3.5) / (k["stimmen"] + 10)


def passt(k, b):
    if not k or not k["titel"] or len(k["zutaten"]) < 3 or k["sterne"] <= 0:
        return False
    if db.eins("SELECT 1 FROM rezepte WHERE quelle=? OR lower(titel)=lower(?)", k["url"], k["titel"]):
        return False
    e = auswahl.schaetzen({"titel": k["titel"], "zutaten": k["zutaten"], "minuten": k["minuten"]})
    if e["art"] != "haupt":
        return False
    if b.get("werktag"):
        if k["minuten"] and k["minuten"] > 50:
            return False
        if e["kosten"] == "teuer":
            return False
    if b.get("vegetarisch") and auswahl._FLEISCH.search(" ".join(k["zutaten"])):
        return False
    return True


def bestes_fuer(b, versuche=3):
    """Ein Rezept für den Bedarf b finden -> bester Treffer oder None."""
    gesehen = set()
    for gericht in ideen(b, versuche):
        treffer = []
        for u in suchen(gericht)[:8]:
            if u in gesehen:
                continue
            gesehen.add(u)
            k = bewertung(u)
            if passt(k, b):
                treffer.append(k)
        if treffer:
            return max(treffer, key=punkte)
    return None


def starten(wer, start, tage, bedarf):
    """bedarf: [{datum, werktag, vegetarisch, fisch}] für die Tage, an denen nichts Passendes da war."""
    with _lock:
        bedarf = [b for b in bedarf if b["datum"] not in laufend]
        for b in bedarf:
            laufend[b["datum"]] = time.time()
    if bedarf:
        threading.Thread(target=_ablauf, args=(wer, start, tage, bedarf), daemon=True).start()
    return [b["datum"] for b in bedarf]


def _warten(jobs, bis):
    while time.time() < bis:
        st = [(db.eins("SELECT status, rezept_id FROM importe WHERE id=?", j) or {}) for j in jobs]
        if all(s.get("status") in ("fertig", "fehler") for s in st):
            return [s["rezept_id"] for s in st if s.get("status") == "fertig" and s.get("rezept_id")]
        time.sleep(10)
    return []


def _ablauf(wer, start, tage, bedarf):
    neu, jobs = [], []
    try:
        for b in bedarf:
            try:
                k = bestes_fuer(b)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
                k = None
            if k:
                neu.append(k)
                jobs.append(importieren(k["url"], wer))
        rids = _warten(jobs, time.time() + 30 * 60) if jobs else []
        for rid in rids:          # gezielt als Mittagsgericht gesucht – Aufwand/Kosten schätzen, die KI verfeinert später
            e = auswahl.schaetzen(db.rezept(rid))
            e["art"] = "haupt"
            auswahl.speichern(rid, e, "regel")
        auswahl.anstossen()
        try:
            import filterliste
            filterliste.anstossen()
        except Exception:  # noqa: BLE001
            pass
        info = None
        for b in bedarf:              # „🤖 KI: etwas anderes“ für einen schon belegten Tag
            if b.get("ersetzen"):
                try:
                    plan.ki_tag(wer, b["datum"], b.get("grund"), suchen=False)
                except plan.Fehler:
                    pass
        try:
            info = plan.ki_plan(wer, start, tage, suchen=False)
        except plan.Fehler:
            pass
        if melden:
            text = (_('Newly imported (best rated):\n') + "\n".join(
                _('- %s (%.1f★, %d ratings)') % (netz.md_text(k["titel"]), k["sterne"], k["stimmen"]) for k in neu)) if rids else \
                _('Unfortunately no matching, well-rated recipe found.')
            if info and info.get("tage"):
                text += _('\n\nThe free days in the plan are now filled.')
            melden(_('Fooodie: searched recipes for the plan'), text)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
    finally:
        with _lock:
            for b in bedarf:
                laufend.pop(b["datum"], None)
