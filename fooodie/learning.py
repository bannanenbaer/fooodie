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

import db as db

HALF_LIFE_DAYS = 90
WEIGHT = {"rejected": -3.0, "rejected_manual": -2.0, "replaced": -2.0, "entfernt": -1.5, "chosen": 1.5,
           "accepted": 0.5, "reason": -2.0}
RECIPE_LIMITS = (-8.0, 3.0)
FEATURE_FACTOR = 0.35
FEATURE_LIMITS = (-3.0, 1.5)

REASONS = [   # (Muster im „Warum?“-Text, Merkmal-Präfix oder "rezept")
    (r"(kein|keine|ohne|weniger|nicht\s+schon\s+wieder|zu\s+viel)\s+fleisch|vegetarisch|veggie|vegan", "fl:meat"),
    (r"(kein|keinen|ohne|weniger)\s+fisch", "fl:fish"),
    (r"(keine|ohne|weniger|nicht\s+schon\s+wieder)\s+nudeln|pasta", "bl:nudeln"),
    (r"(keine|ohne|weniger|nicht\s+schon\s+wieder)\s+kartoffel", "bl:kartoffel"),
    (r"(kein|keinen|ohne|weniger|nicht\s+schon\s+wieder)\s+reis", "bl:reis"),
    (r"aufw(e|ä)ndig|zu\s+lange|dauert|keine\s+zeit|zu\s+viel\s+arbeit|zu\s+kompliziert", "eff:"),
    (r"teuer|zu\s+viel\s+geld", "cost:"),
    (r"schon\s+(wieder|gehabt|oft)|zu\s+oft|letzte\s+woche|gerade\s+erst", "kind:"),
    (r"mag\s+(ich|er|sie|keiner|niemand)\s+nicht|schmeckt\s+(nicht|keinem)|eklig|nicht\s+lecker|keine\s+lust", "recipe"),
]


def _table():
    """lern_log steht in speicher.SCHEMA (hier nichts mehr zu tun)."""


def features(recipe):
    """Merkmale eines Rezepts als Liste von Schlüsseln („art:Curry“, „fl:veggie“, „bl:nudeln“, „auf:einfach“, „kost:mittel“)."""
    import classify
    import plan
    if not recipe:
        return []
    e = plan.classification(recipe)
    st = classify.author(recipe)
    m = ["fl:" + (e["meat"] or "veggie"), "eff:" + st["effort"], "cost:" + st["cost"]]
    if e["side"]:
        m.append("bl:" + e["side"])
    ga = plan.dish_kind(recipe)
    if ga:
        m.append("kind:" + ga)
    return m


def _reason_features(text, mm):
    """„Warum?“-Text -> zusätzliche Merkmale (nur solche, die das abgelehnte Rezept auch hat) bzw. "rezept"."""
    res = []
    t = (text or "").lower()
    if not t.strip():
        return res
    for pattern, target in REASONS:
        if not re.search(pattern, t):
            continue
        if target == "recipe":
            res.append("recipe")
        elif target.endswith(":"):
            res += [m for m in mm if m.startswith(target)]
        elif target in mm:
            res.append(target)
    return res


def signals():
    """Alle Signale: [{zeit, rezept_id, art, gewicht, extra: [merkmale aus dem Grund], grund_rezept: bool}]."""
    import plan
    _table()
    res = []
    today = plan._iso(plan.today())
    W = plan.voters()
    half = len(W) / 2
    for r in db.all("SELECT DISTINCT date FROM suggestions ORDER BY date"):
        t = plan.day(r["date"])
        res += _day_signals(t, today, half)
    for z in db.all("SELECT * FROM learn_log"):
        res.append({"ts": z["ts"], "recipe_id": z["recipe_id"], "kind": z["kind"], "weight": WEIGHT.get(z["kind"], 0),
                    "reason": z["reason"]})
    return res


def _day_signals(t, today, half):
    import plan
    res = []
    vs = t["suggestions"]
    if not vs:
        return res
    rejected = {v["id"] for v in vs if len(v["against"]) > half}
    for v in vs:
        if v["id"] in rejected:
            z = max([s.get("ts") or 0 for s in db.all("SELECT ts FROM votes WHERE suggestion_id=?", v["id"])] or [v["ts"] or 0])
            kind = "rejected" if v["source"] == "ai" else "rejected_manual"
            res.append({"ts": z, "recipe_id": v["recipe_id"], "kind": kind, "weight": WEIGHT[kind]})
    g = next((v for v in vs if v["id"] == t["winner"]), None)
    ai_away = [v for v in vs if v["source"] == "ai" and (not g or v["id"] != g["id"])]
    if not g:
        return res
    if g["source"] == "ai" and t["date"] <= today:
        res.append({"ts": g["ts"] or 0, "recipe_id": g["recipe_id"], "kind": "accepted", "weight": WEIGHT["accepted"]})
    if not ai_away:
        return res
    # Ein anderes Gericht hat KI-Vorschläge verdrängt (Abstimmung, Änderung, Festlegen, „KI: etwas anderes“)
    reason = plan._wish_text(t["date"])
    for v in ai_away:
        if v["id"] not in rejected:
            res.append({"ts": g["ts"] or 0, "recipe_id": v["recipe_id"], "kind": "replaced", "weight": WEIGHT["replaced"],
                        "reason": reason})
        elif reason:
            res.append({"ts": g["ts"] or 0, "recipe_id": v["recipe_id"], "kind": "reason", "weight": 0, "reason": reason})
    if g["source"] != "ai":
        res.append({"ts": g["ts"] or 0, "recipe_id": g["recipe_id"], "kind": "chosen", "weight": WEIGHT["chosen"]})
    return res


def backup_before_delete(date, who):
    """Vor „Aus dem Plan nehmen“: Signale des Tages festhalten, die sonst mit den Vorschlägen verschwinden."""
    import plan
    _table()
    t = plan.day(date)
    now = time.time()
    for s in _day_signals(t, plan._iso(plan.today()), len(plan.voters()) / 2):
        if s["kind"] in ("rejected", "rejected_manual", "replaced", "reason", "chosen"):
            db.run("INSERT INTO learn_log (ts, date, recipe_id, kind, who, reason) VALUES (?,?,?,?,?,?)",
                  s["ts"] or now, date, s["recipe_id"], s["kind"], who, s.get("reason"))
    if date < plan._iso(plan.today()):
        return          # alte Tage aufräumen ist keine Ablehnung
    half = len(plan.voters()) / 2
    for v in t["suggestions"]:
        # Ein abgelehnter KI-Vorschlag ist oben schon gesichert; sonst zählt nur der KI-Vorschlag, der an dem Tag galt
        if v["source"] == "ai" and len(v["against"]) <= half and t["winner"] in (None, v["id"]):
            db.run("INSERT INTO learn_log (ts, date, recipe_id, kind, who, reason) VALUES (?,?,?,?,?,?)",
                  now, date, v["recipe_id"], "entfernt", who, None)


def backup_suggestion(v, who):
    """Vor dem Löschen eines einzelnen Vorschlags: Ablehnung bzw. Entfernen eines KI-Vorschlags festhalten."""
    import plan
    t = plan.day(v["date"])
    x = next((y for y in t["suggestions"] if y["id"] == v["id"]), None)
    if not x:
        return
    now = time.time()
    if len(x["against"]) > len(plan.voters()) / 2:
        kind = "rejected" if x["source"] == "ai" else "rejected_manual"
    elif x["source"] == "ai" and v["date"] >= plan._iso(plan.today()):
        kind = "entfernt"
    else:
        return
    db.run("INSERT INTO learn_log (ts, date, recipe_id, kind, who, reason) VALUES (?,?,?,?,?,?)",
          now, v["date"], v["recipe_id"], kind, who, None)


def _decay(ts, now):
    days = max(0.0, (now - (ts or now)) / 86400)
    return 0.5 ** (days / HALF_LIFE_DAYS)


def learned(recipes=None, now=None):
    """-> {"rezept": {id: punkte}, "merkmal": {merkmal: punkte}}. rezepte: {id: rezept_dict} (sonst aus der Datenbank)."""
    now = now or time.time()
    if not recipes:
        recipes = {r["id"]: db.recipe(r["id"]) for r in db.all("SELECT id FROM recipes WHERE status IN ('ok','takeover','import_error')")}
    recipes = dict(recipes)
    rec, mm_sum, mm_cache = {}, {}, {}

    def mm_by(rid):
        if rid not in mm_cache:
            r = recipes.get(rid) or db.recipe(rid)
            mm_cache[rid] = features(r) if r else None
        return mm_cache[rid]

    # Wie häufig ist ein Merkmal überhaupt? Ein Merkmal, das fast jedes Rezept hat („einfach“), sagt über eine Ablehnung
    # wenig – gelernt wird nur, was am abgelehnten Rezept besonders ist (Merkmal minus seine Häufigkeit).
    frequent = {}
    for rid in recipes:
        for m in mm_by(rid) or []:
            frequent[m] = frequent.get(m, 0) + 1
    frequent = {m: n / max(1, len(recipes)) for m, n in frequent.items()}

    for s in signals():
        mm = mm_by(s["recipe_id"])
        if mm is None:              # Rezept gelöscht
            continue
        f = _decay(s["ts"], now)
        w = s["weight"] * f
        rec[s["recipe_id"]] = rec.get(s["recipe_id"], 0) + w
        if w:
            for m in set(mm) | {k for k in frequent if k.split(":")[0] in {x.split(":")[0] for x in mm}}:
                share = (1.0 if m in mm else 0.0) - frequent.get(m, 0)
                mm_sum[m] = mm_sum.get(m, 0) + w * FEATURE_FACTOR * share
        for x in _reason_features(s.get("reason"), mm) if s["weight"] <= 0 else []:
            if x == "recipe":
                rec[s["recipe_id"]] += WEIGHT["reason"] * f
            else:
                mm_sum[x] = mm_sum.get(x, 0) + WEIGHT["reason"] * f
    rec = {k: max(RECIPE_LIMITS[0], min(RECIPE_LIMITS[1], v)) for k, v in rec.items()}
    mm_sum = {k: max(FEATURE_LIMITS[0], min(FEATURE_LIMITS[1], v)) for k, v in mm_sum.items()}
    return {"recipe": rec, "feature": mm_sum}


def points(recipe, g):
    """Zusatzpunkte für den KI-Plan aus dem Gelernten (g = gelernt())."""
    p = g["recipe"].get(recipe["id"], 0)
    for m in features(recipe):
        p += g["feature"].get(m, 0)
    return p


def overview():
    """Für Admins: was die KI bisher gelernt hat (die deutlichsten Merkmale und Rezepte)."""
    g = learned()
    names = {r["id"]: r["title"] for r in db.all("SELECT id, title FROM recipes")}
    mm = sorted(g["feature"].items(), key=lambda x: x[1])
    rz = sorted(((names[k], round(v, 1)) for k, v in g["recipe"].items() if k in names and abs(v) >= 0.5), key=lambda x: x[1])
    return {"features_less": [(k, round(v, 1)) for k, v in mm if v <= -0.5][:10],
            "features_mehr": [(k, round(v, 1)) for k, v in reversed(mm) if v >= 0.5][:10],
            "recipes_less": [x for x in rz if x[1] < 0][:15], "recipes_mehr": [x for x in reversed(rz) if x[1] > 0][:15]}


def wish(text):
    """„Warum?“-Text eines Tages -> Vorgaben für den Ersatz an genau diesem Tag (z. B. „Kein Fleisch“ -> ohne Fleisch)."""
    t = (text or "").lower()
    w = {"without_meat": bool(re.search(REASONS[0][0], t)), "without_fish": bool(re.search(REASONS[1][0], t)), "without_side": set(),
         "simple": bool(re.search(REASONS[5][0], t)), "cheap": bool(re.search(REASONS[6][0], t))}
    for pattern, target in REASONS[2:5]:
        if re.search(pattern, t):
            w["without_side"].add(target.split(":")[1])
    if re.search(r"vegetarisch|veggie|vegan", t):
        w["without_fish"] = True
    return w
