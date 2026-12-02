"""Einkaufsliste: offene Einträge aus HA + Zutaten der geplanten Gerichte -> zusammengerechnet, nach Abteilungen sortiert."""
import datetime as dt
import time

import ki
import plan
import speicher as db
import zutaten
import zutaten_ki
from i18n import _


def _vorrat_db():
    return {r["name"]: bool(r["ist_vorrat"]) for r in db.alle("SELECT * FROM vorrat WHERE ist_vorrat IS NOT NULL")}


def abteilungen_lernen(namen):
    """Unbekannte Zutaten einer Abteilung zuordnen: erst Regeln (sofort), dann einmal die KI (eilig: Gemini über HA zuerst).
    Was die KI sagt, wird gemerkt. „Sonstiges“ wird nur gemerkt, wenn auch keine Regel passt."""
    gemerkt = {r["name"]: r["abteilung"] for r in db.alle("SELECT * FROM abteilung_gemerkt")}
    offen = sorted({str(n)[:80] for n in namen if not zutaten.eintrag(n) and n not in gemerkt and not zutaten.abteilung_regel(n)})[:150]
    if offen:
        prompt = (_('Assign each ingredient/item to exactly one supermarket section. Sections: %s.\nMeat, poultry and fish belong to "Fleisch & Fisch", dough, cheese and dairy to "Kühlregal", nuts, seeds, dried fruit and spices to "Backen & Gewürze".\nAnswer ONLY as a JSON object {"item": "section"} with exactly the items as given.\nItems: %s')
                  % ("; ".join(zutaten.ABTEILUNGEN), "; ".join(offen)))
        try:
            antwort, quelle = ki.frage_json(prompt, eilig=True)
            klein = {str(k).strip().lower(): v for k, v in (antwort or {}).items()}
            for n in offen:
                a = _abteilung_name(klein.get(n))
                if a:
                    db.tu("INSERT OR REPLACE INTO abteilung_gemerkt VALUES (?,?)", n, a)
                    gemerkt[n] = a
            print(_('Sections via AI (%s): %d of %d') % (quelle, sum(1 for n in offen if n in gemerkt), len(offen)), flush=True)
        except Exception as e:  # noqa: BLE001 – ohne KI landet es unter „Sonstiges“ (nicht gemerkt, nächstes Mal neu)
            print(_('Sections via AI failed: %s') % e, flush=True)
    return gemerkt


def _abteilung_name(a):
    """Antwort der KI auf eine der festen Abteilungen abbilden (Groß/klein, „und“ statt „&“, nur der Anfang)."""
    if not isinstance(a, str):
        return None
    t = a.strip().lower().replace(_(' and '), " & ")
    for name in zutaten.ABTEILUNGEN:
        if t == name.lower() or t.split(" &")[0].split(",")[0] == name.lower().split(" &")[0].split(",")[0]:
            return name
    return None


def berechnen(vorhanden, start=None, tage=7, merken=True, auswahl=None, tage_wahl=None, fortschritt=None, nur_tage=False):
    """vorhanden: offene Einträge der HA-Liste (Texte); bleiben immer.
    auswahl: Namen der Zutaten aus Plan/Mindestbestand, die auf die Liste sollen (None = alle).
    tage_wahl: nur diese Tage (Datum) aus dem Plan nehmen (None = alle). Abgewählte Tage bleiben offen und kommen später dran.
    fortschritt(prozent, text): für den Balken in der App (optional).
    -> {liste, abteilungen (mit posten: name/text), tage, weggelassen}."""
    tage = 0 if str(tage) == "0" else plan.tage_begrenzen(tage)
    melde = fortschritt or (lambda p, t: None)
    melde(10, _('Collecting dishes …'))
    teile, weggelassen, neu_tage, schon = [], [], [], []
    start_d = dt.date.fromisoformat(start) if start else plan.heute()
    if not nur_tage:                 # fremde Sprache/Einheiten: einmal von der KI umschreiben lassen (gemerkt)
        try:
            zeilen_alle = list(vorhanden or [])
            for i in range(int(tage)):
                d = (start_d + dt.timedelta(days=i)).isoformat()
                if tage_wahl is not None and d not in tage_wahl:
                    continue
                for g in plan.gaenge(d):
                    gr = db.rezept(g["rezept_id"]) if g["rezept_id"] else None
                    zeilen_alle += gr["zutaten"] if gr else [g["text"]]
                rid = plan.gewinner_rezept(d)
                if rid:
                    zeilen_alle += (db.rezept(rid) or {}).get("zutaten") or []
            melde(20, _('Understanding ingredients …'))
            zutaten_ki.vorbereiten(zeilen_alle)
        except Exception as e:  # noqa: BLE001
            print(_("Ingredient lines via AI failed: %s") % e, flush=True)
    for t in vorhanden or []:
        for x in zutaten_ki.zerlege(t):          # was jemand selbst einträgt, bleibt – auch Salz
            x["vorhanden"] = True
            teile.append(x)
    vorrat = _vorrat_db()
    start = dt.date.fromisoformat(start) if start else plan.heute()
    for i in range(int(tage)):
        d = (start + dt.timedelta(days=i)).isoformat()
        # menu (starter, sides, dessert): own entries, so that later additions still get onto the list
        for g in plan.gaenge(d):
            schluessel = -g["id"]
            if db.eins("SELECT 1 FROM uebernommen WHERE datum=? AND rezept_id=?", d, schluessel) and (tage_wahl is None or d not in tage_wahl):
                continue
            if tage_wahl is not None and d not in tage_wahl:
                continue
            gr = db.rezept(g["rezept_id"]) if g["rezept_id"] else None
            zeilen = gr["zutaten"] if gr else [g["text"]]
            neu_tage.append({"datum": d, "titel": "+ " + g["titel"], "gang": g["art"]})
            for z in zeilen:
                for x in zutaten_ki.zerlege(z):
                    x["rezept"] = g["titel"]
                    if zutaten.ist_vorrat(x["name"], vorrat):
                        weggelassen.append(x["anzeige"])
                    else:
                        teile.append(x)
            if merken:
                db.tu("INSERT OR REPLACE INTO uebernommen VALUES (?,?,?)", d, schluessel, time.time())
        rid = plan.gewinner_rezept(d)
        if not rid or (db.eins("SELECT status FROM rezepte WHERE id=?", rid) or {}).get("status") == "aktivitaet":
            continue                     # Reste, Essen gehen …: nichts einzukaufen
        # schon übernommen -> nur, wenn der Tag ausdrücklich gewählt ist (Liste wurde z. B. geleert)
        if db.eins("SELECT 1 FROM uebernommen WHERE datum=? AND rezept_id=?", d, rid) and (tage_wahl is None or d not in tage_wahl):
            schon.append({"datum": d, "titel": db.rezept(rid)["titel"]})
            continue
        if tage_wahl is not None and d not in tage_wahl:
            continue
        r = db.rezept(rid)
        neu_tage.append({"datum": d, "titel": r["titel"]})
        for z in r["zutaten"]:
            for x in zutaten_ki.zerlege(z):
                x["rezept"] = r["titel"]               # für die Anzeige „für …“ in der Einkaufsliste
                if zutaten.ist_vorrat(x["name"], vorrat):
                    weggelassen.append(x["anzeige"])
                else:
                    teile.append(x)
        if merken:
            db.tu("INSERT OR REPLACE INTO uebernommen VALUES (?,?,?)", d, rid, time.time())
    if nur_tage:                 # Schritt 1 der Einkaufsliste: nur welche Gerichte infrage kommen (schnell, ohne KI)
        return {"tage": neu_tage, "schon": schon}
    # Mindestbestand unterschritten -> nachkaufen (nur wenn es nicht schon auf der Liste steht)
    try:
        import vorrat
        for k in vorrat.knapp():
            if not any(x["name"] == k["zutat"] for x in teile):
                teile.append(dict(original=k["zutat"], rezept=_('Minimum stock'), menge=k["fehlt"] if k["einheit"] != "stk" else max(1, round(k["fehlt"])),
                                  einheit=None if k["einheit"] == "stk" else k["einheit"], name=k["zutat"],
                                  anzeige=zutaten._anzeige(k["zutat"] if zutaten.eintrag(k["zutat"]) else None, k["zutat"]),
                                  bekannt=True, mz=None))
    except Exception:  # noqa: BLE001 – ohne Vorrat-Tabellen (Tests) einfach weiter
        pass
    for r in db.alle("SELECT name FROM vorrat WHERE alle=1"):
        if not any(x["name"] == r["name"] for x in teile):
            teile += [dict(x, rezept=_('run out')) for x in zutaten.zerlege(r["name"])]
        if merken:
            db.tu("UPDATE vorrat SET alle=0 WHERE name=?", r["name"])
    if auswahl is not None:
        auswahl = set(auswahl)
        teile = [x for x in teile if x.get("vorhanden") or x["name"] in auswahl]
    melde(40, _('Adding up ingredients …'))
    zus = zutaten.zusammenfassen(teile)
    melde(55, _('Sorting unknown ingredients (AI) …'))
    gemerkt = abteilungen_lernen([e["name"] for e in zus])
    melde(90, _('Sorting by supermarket …'))
    sortiert = zutaten.sortieren(zus, gemerkt)
    gruppen = []
    for e in sortiert:
        if not gruppen or gruppen[-1]["name"] != zutaten.abteilung_anzeige(e["abteilung"]):
            gruppen.append({"name": zutaten.abteilung_anzeige(e["abteilung"]), "eintraege": [], "posten": []})
        gruppen[-1]["eintraege"].append(e["text"])
        gruppen[-1]["posten"].append({"name": e["name"], "text": e["text"], "rezepte": e.get("rezepte") or []})
    beschreibungen = {e["text"]: fuer_text(e.get("rezepte")) for e in sortiert if e.get("rezepte")}
    return {"liste": [e["text"] for e in sortiert], "abteilungen": gruppen, "tage": neu_tage, "beschreibungen": beschreibungen,
            "weggelassen": sorted(set(weggelassen))}


def neu_berechnen(offen, start=None, tage=7, auswahl=None, tage_wahl=None):
    """Liste komplett neu: Einträge, die aus Rezepten des Zeitraums stammen, werden neu gerechnet (mit „für …“),
    selbst eingetragene (passen zu keiner Zutat der Rezepte) bleiben. -> wie berechnen()."""
    tage = 0 if str(tage) == "0" else plan.tage_begrenzen(tage)
    start_d = dt.date.fromisoformat(start) if start else plan.heute()
    tage_liste = [(start_d + dt.timedelta(days=i)).isoformat() for i in range(int(tage))]
    rezept_namen = set()
    for d in tage_liste:
        for v in db.alle("SELECT rezept_id FROM uebernommen WHERE datum=?", d):
            r = db.rezept(v["rezept_id"])
            for z in (r or {}).get("zutaten") or []:
                for x in zutaten.zerlege(z):         # auch die Grundzutat: alte Einträge („Bohnen“ statt „Chili-Bohnen“)
                    rezept_namen |= {x["name"], zutaten.SORTE_BASIS.get(x["name"][:80], x["name"])}
        db.tu("DELETE FROM uebernommen WHERE datum=?", d)
    bleibt = [t for t in offen if not any(x["name"] in rezept_namen for x in zutaten.zerlege(t))]
    return berechnen(bleibt, start=start, tage=tage, auswahl=auswahl, tage_wahl=tage_wahl)


def fuer_merken(zuordnung):
    import json
    db.tu("INSERT OR REPLACE INTO gemerkt VALUES ('_system','einkauf_fuer',?)", json.dumps(zuordnung, ensure_ascii=False))


def fuer_gemerkt():
    """Eintrag auf der Einkaufsliste -> „für …“ (vom letzten Füllen)."""
    import json
    r = db.eins("SELECT wert FROM gemerkt WHERE wer='_system' AND name='einkauf_fuer'")
    try:
        return json.loads(r["wert"]) if r else {}
    except ValueError:
        return {}


def fuer_text(rezepte):
    """[„Kassler mit Sauerkraut – nach Hausfrauenart“, „Gulasch“] -> „für Kassler mit Sauerkraut · Gulasch“ (für Liste und Ausdruck)."""
    import re
    import netz
    kurz = [netz.md_text(re.split(r" – | - | / |: ", r)[0], 60) for r in (rezepte or [])[:20] if r]   # HA zeigt Markdown: keine Links/Bilder
    return (_('for ') + " · ".join(kurz))[:120] if kurz else ""


def ist_alle(name):
    n = zutaten.zerlege(name)
    key = n[0]["name"] if n else name.lower()
    db.tu("INSERT INTO vorrat (name, ist_vorrat, alle) VALUES (?,NULL,1) ON CONFLICT(name) DO UPDATE SET alle=1", key)
    return key


def vorrat_liste():
    # Nur, was jemand selbst als „immer im Haus“ markiert hat (the pantry starts empty)
    eigen = {r["name"]: r for r in db.alle("SELECT * FROM vorrat")}
    namen = sorted(k for k, r in eigen.items() if r["ist_vorrat"])
    erg = []
    for n in namen:
        r = eigen.get(n, {})
        if r.get("ist_vorrat") == 0:
            continue
        erg.append({"name": n, "anzeige": zutaten._anzeige(n if zutaten.eintrag(n) else None, n), "alle": bool(r.get("alle"))})
    return erg


def vorrat_setzen(name, ist):
    n = zutaten.zerlege(name)
    key = n[0]["name"] if n else name.lower()
    db.tu("INSERT INTO vorrat (name, ist_vorrat, alle) VALUES (?,?,0) ON CONFLICT(name) DO UPDATE SET ist_vorrat=?",
          key, 1 if ist else 0, 1 if ist else 0)
    return key
