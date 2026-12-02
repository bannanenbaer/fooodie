"""Die KI lernt aus Ablehnungen und Änderungen am Plan .

Signale (je Rezept und je Merkmal wie Gerichtsart, Fleisch/Fisch/vegetarisch, Beilage, Aufwand, Kosten):
- Die Mehrheit ist gegen einen Vorschlag (👎)            -> abgelehnt (stark negativ)
- Ein KI-Vorschlag verliert gegen ein anderes Gericht    -> ersetzt (negativ), das gewählte Gericht -> gewählt (positiv)
  (Abstimmung, „Etwas anderes vorschlagen“, Admin „Festlegen“)
- Ein KI-Tag wird „Aus dem Plan genommen“                 -> entfernt (negativ)
- Ein KI-Vorschlag bleibt und wird gegessen              -> angenommen (leicht positiv)
- „Warum?“-Text bei einer Änderung („kein Fleisch“, „zu aufwendig“, „zu teuer“, „schon wieder“ …) verstärkt das passende Merkmal.

Die meisten Signale werden bei jedem Planen aus dem aktuellen Stand der Datenbank abgeleitet (ändert sich eine Stimme,
ändert sich das Gelernte mit). Nur was beim Löschen eines Tages verloren ginge, wird vorher in `lern_log` gesichert.
Ältere Signale zählen weniger (Halbwertszeit 90 Tage).
"""
import re
import time

import speicher as db

HALBWERT_TAGE = 90
GEWICHT = {"abgelehnt": -3.0, "abgelehnt_hand": -2.0, "ersetzt": -2.0, "entfernt": -1.5, "gewaehlt": 1.5,
           "angenommen": 0.5, "grund": -2.0}
REZEPT_GRENZEN = (-8.0, 3.0)
MERKMAL_FAKTOR = 0.35
MERKMAL_GRENZEN = (-3.0, 1.5)

GRUENDE = [   # (Muster im „Warum?“-Text, Merkmal-Präfix oder "rezept")
    (r"(kein|keine|ohne|weniger|nicht\s+schon\s+wieder|zu\s+viel)\s+fleisch|vegetarisch|veggie|vegan", "fl:fleisch"),
    (r"(kein|keinen|ohne|weniger)\s+fisch", "fl:fisch"),
    (r"(keine|ohne|weniger|nicht\s+schon\s+wieder)\s+nudeln|pasta", "bl:nudeln"),
    (r"(keine|ohne|weniger|nicht\s+schon\s+wieder)\s+kartoffel", "bl:kartoffel"),
    (r"(kein|keinen|ohne|weniger|nicht\s+schon\s+wieder)\s+reis", "bl:reis"),
    (r"aufw(e|ä)ndig|zu\s+lange|dauert|keine\s+zeit|zu\s+viel\s+arbeit|zu\s+kompliziert", "auf:"),
    (r"teuer|zu\s+viel\s+geld", "kost:"),
    (r"schon\s+(wieder|gehabt|oft)|zu\s+oft|letzte\s+woche|gerade\s+erst", "art:"),
    (r"mag\s+(ich|er|sie|keiner|niemand)\s+nicht|schmeckt\s+(nicht|keinem)|eklig|nicht\s+lecker|keine\s+lust", "rezept"),
]


def _tabelle():
    """lern_log steht in speicher.SCHEMA (hier nichts mehr zu tun)."""


def merkmale(rezept):
    """Merkmale eines Rezepts als Liste von Schlüsseln („art:Curry“, „fl:veggie“, „bl:nudeln“, „auf:einfach“, „kost:mittel“)."""
    import auswahl
    import plan
    if not rezept:
        return []
    e = plan.einordnung(rezept)
    st = auswahl.von(rezept)
    m = ["fl:" + (e["fleisch"] or "veggie"), "auf:" + st["aufwand"], "kost:" + st["kosten"]]
    if e["beilage"]:
        m.append("bl:" + e["beilage"])
    ga = plan.gerichtsart(rezept)
    if ga:
        m.append("art:" + ga)
    return m


def _grund_merkmale(text, mm):
    """„Warum?“-Text -> zusätzliche Merkmale (nur solche, die das abgelehnte Rezept auch hat) bzw. "rezept"."""
    erg = []
    t = (text or "").lower()
    if not t.strip():
        return erg
    for muster, ziel in GRUENDE:
        if not re.search(muster, t):
            continue
        if ziel == "rezept":
            erg.append("rezept")
        elif ziel.endswith(":"):
            erg += [m for m in mm if m.startswith(ziel)]
        elif ziel in mm:
            erg.append(ziel)
    return erg


def signale():
    """Alle Signale: [{zeit, rezept_id, art, gewicht, extra: [merkmale aus dem Grund], grund_rezept: bool}]."""
    import plan
    _tabelle()
    erg = []
    heute = plan._iso(plan.heute())
    W = plan.waehler()
    haelfte = len(W) / 2
    for r in db.alle("SELECT DISTINCT datum FROM vorschlaege ORDER BY datum"):
        t = plan.tag(r["datum"])
        erg += _tag_signale(t, heute, haelfte)
    for z in db.alle("SELECT * FROM lern_log"):
        erg.append({"zeit": z["zeit"], "rezept_id": z["rezept_id"], "art": z["art"], "gewicht": GEWICHT.get(z["art"], 0),
                    "grund": z["grund"]})
    return erg


def _tag_signale(t, heute, haelfte):
    import plan
    erg = []
    vs = t["vorschlaege"]
    if not vs:
        return erg
    abgelehnt = {v["id"] for v in vs if len(v["dagegen"]) > haelfte}
    for v in vs:
        if v["id"] in abgelehnt:
            z = max([s.get("zeit") or 0 for s in db.alle("SELECT zeit FROM stimmen WHERE vorschlag_id=?", v["id"])] or [v["zeit"] or 0])
            art = "abgelehnt" if v["quelle"] == "ki" else "abgelehnt_hand"
            erg.append({"zeit": z, "rezept_id": v["rezept_id"], "art": art, "gewicht": GEWICHT[art]})
    g = next((v for v in vs if v["id"] == t["gewinner"]), None)
    ki_weg = [v for v in vs if v["quelle"] == "ki" and (not g or v["id"] != g["id"])]
    if not g:
        return erg
    if g["quelle"] == "ki" and t["datum"] <= heute:
        erg.append({"zeit": g["zeit"] or 0, "rezept_id": g["rezept_id"], "art": "angenommen", "gewicht": GEWICHT["angenommen"]})
    if not ki_weg:
        return erg
    # Ein anderes Gericht hat KI-Vorschläge verdrängt (Abstimmung, Änderung, Festlegen, „KI: etwas anderes“)
    grund = plan._wunsch_text(t["datum"])
    for v in ki_weg:
        if v["id"] not in abgelehnt:
            erg.append({"zeit": g["zeit"] or 0, "rezept_id": v["rezept_id"], "art": "ersetzt", "gewicht": GEWICHT["ersetzt"],
                        "grund": grund})
        elif grund:
            erg.append({"zeit": g["zeit"] or 0, "rezept_id": v["rezept_id"], "art": "grund", "gewicht": 0, "grund": grund})
    if g["quelle"] != "ki":
        erg.append({"zeit": g["zeit"] or 0, "rezept_id": g["rezept_id"], "art": "gewaehlt", "gewicht": GEWICHT["gewaehlt"]})
    return erg


def sichern_vor_loeschen(datum, wer):
    """Vor „Aus dem Plan nehmen“: Signale des Tages festhalten, die sonst mit den Vorschlägen verschwinden."""
    import plan
    _tabelle()
    t = plan.tag(datum)
    jetzt = time.time()
    for s in _tag_signale(t, plan._iso(plan.heute()), len(plan.waehler()) / 2):
        if s["art"] in ("abgelehnt", "abgelehnt_hand", "ersetzt", "grund", "gewaehlt"):
            db.tu("INSERT INTO lern_log (zeit, datum, rezept_id, art, wer, grund) VALUES (?,?,?,?,?,?)",
                  s["zeit"] or jetzt, datum, s["rezept_id"], s["art"], wer, s.get("grund"))
    if datum < plan._iso(plan.heute()):
        return          # alte Tage aufräumen ist keine Ablehnung
    haelfte = len(plan.waehler()) / 2
    for v in t["vorschlaege"]:
        # Ein abgelehnter KI-Vorschlag ist oben schon gesichert; sonst zählt nur der KI-Vorschlag, der an dem Tag galt
        if v["quelle"] == "ki" and len(v["dagegen"]) <= haelfte and t["gewinner"] in (None, v["id"]):
            db.tu("INSERT INTO lern_log (zeit, datum, rezept_id, art, wer, grund) VALUES (?,?,?,?,?,?)",
                  jetzt, datum, v["rezept_id"], "entfernt", wer, None)


def sichern_vorschlag(v, wer):
    """Vor dem Löschen eines einzelnen Vorschlags: Ablehnung bzw. Entfernen eines KI-Vorschlags festhalten."""
    import plan
    t = plan.tag(v["datum"])
    x = next((y for y in t["vorschlaege"] if y["id"] == v["id"]), None)
    if not x:
        return
    jetzt = time.time()
    if len(x["dagegen"]) > len(plan.waehler()) / 2:
        art = "abgelehnt" if x["quelle"] == "ki" else "abgelehnt_hand"
    elif x["quelle"] == "ki" and v["datum"] >= plan._iso(plan.heute()):
        art = "entfernt"
    else:
        return
    db.tu("INSERT INTO lern_log (zeit, datum, rezept_id, art, wer, grund) VALUES (?,?,?,?,?,?)",
          jetzt, v["datum"], v["rezept_id"], art, wer, None)


def _abklingen(zeit, jetzt):
    tage = max(0.0, (jetzt - (zeit or jetzt)) / 86400)
    return 0.5 ** (tage / HALBWERT_TAGE)


def gelernt(rezepte=None, jetzt=None):
    """-> {"rezept": {id: punkte}, "merkmal": {merkmal: punkte}}. rezepte: {id: rezept_dict} (sonst aus der Datenbank)."""
    jetzt = jetzt or time.time()
    if not rezepte:
        rezepte = {r["id"]: db.rezept(r["id"]) for r in db.alle("SELECT id FROM rezepte WHERE status IN ('ok','uebernahme','import_fehler')")}
    rezepte = dict(rezepte)
    rez, mm_summe, mm_cache = {}, {}, {}

    def mm_von(rid):
        if rid not in mm_cache:
            r = rezepte.get(rid) or db.rezept(rid)
            mm_cache[rid] = merkmale(r) if r else None
        return mm_cache[rid]

    # Wie häufig ist ein Merkmal überhaupt? Ein Merkmal, das fast jedes Rezept hat („einfach“), sagt über eine Ablehnung
    # wenig – gelernt wird nur, was am abgelehnten Rezept besonders ist (Merkmal minus seine Häufigkeit).
    haeufig = {}
    for rid in rezepte:
        for m in mm_von(rid) or []:
            haeufig[m] = haeufig.get(m, 0) + 1
    haeufig = {m: n / max(1, len(rezepte)) for m, n in haeufig.items()}

    for s in signale():
        mm = mm_von(s["rezept_id"])
        if mm is None:              # Rezept gelöscht
            continue
        f = _abklingen(s["zeit"], jetzt)
        w = s["gewicht"] * f
        rez[s["rezept_id"]] = rez.get(s["rezept_id"], 0) + w
        if w:
            for m in set(mm) | {k for k in haeufig if k.split(":")[0] in {x.split(":")[0] for x in mm}}:
                anteil = (1.0 if m in mm else 0.0) - haeufig.get(m, 0)
                mm_summe[m] = mm_summe.get(m, 0) + w * MERKMAL_FAKTOR * anteil
        for x in _grund_merkmale(s.get("grund"), mm) if s["gewicht"] <= 0 else []:
            if x == "rezept":
                rez[s["rezept_id"]] += GEWICHT["grund"] * f
            else:
                mm_summe[x] = mm_summe.get(x, 0) + GEWICHT["grund"] * f
    rez = {k: max(REZEPT_GRENZEN[0], min(REZEPT_GRENZEN[1], v)) for k, v in rez.items()}
    mm_summe = {k: max(MERKMAL_GRENZEN[0], min(MERKMAL_GRENZEN[1], v)) for k, v in mm_summe.items()}
    return {"rezept": rez, "merkmal": mm_summe}


def punkte(rezept, g):
    """Zusatzpunkte für den KI-Plan aus dem Gelernten (g = gelernt())."""
    p = g["rezept"].get(rezept["id"], 0)
    for m in merkmale(rezept):
        p += g["merkmal"].get(m, 0)
    return p


def uebersicht():
    """Für Admins: was die KI bisher gelernt hat (die deutlichsten Merkmale und Rezepte)."""
    g = gelernt()
    namen = {r["id"]: r["titel"] for r in db.alle("SELECT id, titel FROM rezepte")}
    mm = sorted(g["merkmal"].items(), key=lambda x: x[1])
    rz = sorted(((namen[k], round(v, 1)) for k, v in g["rezept"].items() if k in namen and abs(v) >= 0.5), key=lambda x: x[1])
    return {"merkmale_weniger": [(k, round(v, 1)) for k, v in mm if v <= -0.5][:10],
            "merkmale_mehr": [(k, round(v, 1)) for k, v in reversed(mm) if v >= 0.5][:10],
            "rezepte_weniger": [x for x in rz if x[1] < 0][:15], "rezepte_mehr": [x for x in reversed(rz) if x[1] > 0][:15]}


def wunsch(text):
    """„Warum?“-Text eines Tages -> Vorgaben für den Ersatz an genau diesem Tag (z. B. „Kein Fleisch“ -> ohne Fleisch)."""
    t = (text or "").lower()
    w = {"ohne_fleisch": bool(re.search(GRUENDE[0][0], t)), "ohne_fisch": bool(re.search(GRUENDE[1][0], t)), "ohne_beilage": set(),
         "einfach": bool(re.search(GRUENDE[5][0], t)), "guenstig": bool(re.search(GRUENDE[6][0], t))}
    for muster, ziel in GRUENDE[2:5]:
        if re.search(muster, t):
            w["ohne_beilage"].add(ziel.split(":")[1])
    if re.search(r"vegetarisch|veggie|vegan", t):
        w["ohne_fisch"] = True
    return w
