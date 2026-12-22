# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The AI learns from rejections and changes to the plan (signals and weights: docs/how-it-works.md#learning)."""
import re
import time
from typing import Any

import db as db

HALF_LIFE_DAYS = 90
WEIGHT = {"rejected": -3.0, "rejected_manual": -2.0, "replaced": -2.0, "removed": -1.5, "chosen": 1.5,
           "accepted": 0.5, "reason": -2.0}
RECIPE_LIMITS = (-8.0, 3.0)
FEATURE_FACTOR = 0.35
FEATURE_LIMITS = (-3.0, 1.5)

REASONS = [   # (pattern in the “Why?” text, feature prefix or "recipe")
    (r"(kein(en?)?|ohne|weniger|nicht\s+schon\s+wieder|zu\s+viel)\s+fleisch|\b(no|without|less)\s+meat\b|vegetari|veggie|vegan", "fl:meat"),
    (r"(kein(en?)?|ohne|weniger)\s+fisch|\b(no|without|less)\s+fish\b", "fl:fish"),
    (r"(kein(en?)?|ohne|weniger|nicht\s+schon\s+wieder)\s+nudeln|pasta|\b(no|without|less)\s+noodles", "bl:nudeln"),
    (r"(kein(en?)?|ohne|weniger|nicht\s+schon\s+wieder)\s+kartoffel|\b(no|without|less)\s+potato", "bl:kartoffel"),
    (r"(kein(en?)?|ohne|weniger|nicht\s+schon\s+wieder)\s+reis|\b(no|without|less)\s+rice\b", "bl:reis"),
    (r"aufw(e|ä)ndig|zu\s+lange|dauert|keine\s+zeit|zu\s+viel\s+arbeit|zu\s+kompliziert", "eff:"),
    (r"teuer|zu\s+viel\s+geld", "cost:"),
    (r"schon\s+(wieder|gehabt|oft)|zu\s+oft|letzte\s+woche|gerade\s+erst", "kind:"),
    (r"mag\s+(ich|er|sie|keiner|niemand)\s+nicht|schmeckt\s+(nicht|keinem)|eklig|nicht\s+lecker|keine\s+lust", "recipe"),
]

# every repetition has a limit: a long text (“vegan/vegan/…”) takes no longer than its length
_FILL = (r"(?:\s+(?:schon|wieder|immer|nur|so|zu|ganz|rein|unbedingt|mehr|mal|wirklich|oft|viel|ein\w*|again|always|only|just|too|so|an?|any"
         r"|more|another|really|often|much|want|like)){0,3}")
_NEVER = r"nichts?|nie(?:mals)?|not|never|\w*n['’]t"
_VEGGIE = r"(?:vegetari|veggie|vegan)\w*"
# “Ideen zu vegetarischen Gerichten” is a wish, “zu vegetarisch” and “zu oft …” are none
_TOO = r"zu(?=\s+(?:(?:oft|viel)\s|(?:vegetarisch|vegan|veggie)(?!\w)))"
_NOT_VEGGIE = (rf"\b(?:{_NEVER}|kein\w*|ohne|{_TOO}|weniger|schon\s+wieder|no|non|without|less|too){_FILL}[\s-]+{_VEGGIE}"
               rf"(?:\s*(?:und|oder|noch|and|or|nor|/)\s*{_VEGGIE}){{0,4}}")
# “vegetarisch, bitte nicht”: only at the end of the part – “vegetarisch, nicht scharf” stays vegetarian. “|” stands between
# two notes of a day (plan.wish_text) and is never crossed
_AFTER = (r"(?:\s*[,.;:?!(–—-]{1,3}\s*|\s+)(?:(?:bitte|please|lieber|rather|heute|today|mal|mag\s+ich|will\s+ich|möchte\s+ich)\s+){0,4}"
          r"(?:nicht|not|nein|no)(?:,?\s+(?:bitte|please|danke|thanks|thank\s+you|heute|today|schon|wieder|again|mehr)){0,4}(?=\s*(?:[,.;:?!)|–—]|$))")
_VEGGIE_NOT = rf"\b{_VEGGIE}(?:\s*(?:und|oder|and|or|/)\s*{_VEGGIE}){{0,4}}{_AFTER}"
# “vegetarische Lasagne bitte nicht”: one word between, only after the German ending (“Nudeln vegetarisch, Fisch nicht” is another matter)
_VEGGIE_DISH_NOT = (rf"\b(?:vegetarisch|vegan)e[nmrs]?(?:\s+(?:und|oder)\s+{_VEGGIE}){{0,4}}"
                    r"\s+(?!(?:ohne|kein\w*|nicht|no|not|without|mit|with|und|and|oder|or|aber|but|sondern)\b)"
                    rf"[^\W\d_][\w-]*{_AFTER}")
_NOT_WITHOUT = rf"\b(?:{_NEVER}){_FILL}\s+(?:ohne|kein\w*|without|no)\s+(?:any\s+)?\w+"
# “warum nicht mal vegetarisch?” and “ab und zu vegetarisch” are wishes: their “nicht” and “zu” mean something else
_NO_NEGATION = (rf"\b(?:ab\s+und\s+zu\b|(?:warum|wieso|weshalb|why)\s+(?:nicht|not){_FILL}(?=[\s-]+(?:{_VEGGIE}|(?:ohne|kein\w*|without|no)\s)))")


def _not_turned_round(text):
    """“not vegetarian again”, “vegetarisch bitte nicht”, “nicht ohne Fleisch” are the opposite wish: taken out before the
    patterns look for the words (the search box does the same: _negatedOut in card.js)."""
    for pattern in (_NO_NEGATION, _VEGGIE_NOT, _VEGGIE_DISH_NOT, _NOT_VEGGIE, _NOT_WITHOUT):
        text = re.sub(pattern, " ", text)
    return text


def _table():
    """learn_log is in db.SCHEMA (nothing left to do here)."""


def features(recipe):
    """Features of a recipe as a list of keys (“kind:Curry”, “fl:veggie”, “bl:nudeln”, “eff:simple”, “cost:medium”)."""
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
    """“Why?” text -> additional features (only those the rejected recipe has as well) or "recipe"."""
    res: list[str] = []
    t = (text or "").lower()
    if not t.strip():
        return res
    food = _not_turned_round(t)            # only for what is in the dish: “schon wieder”, “schmeckt nicht” count as typed
    for pattern, target in REASONS:
        if not re.search(pattern, food if target.startswith(("fl:", "bl:")) else t):
            continue
        if target == "recipe":
            res.append("recipe")
        elif target.endswith(":"):
            res += [m for m in mm if m.startswith(target)]
        elif target in mm:
            res.append(target)
    return res


def signals():
    """All signals: [{ts, recipe_id, kind, weight, extra: [features from the reason], reason_recipe: bool}]."""
    import plan
    _table()
    res = []
    today = plan.iso(plan.today())
    W = plan.voters()
    half = len(W) / 2
    for r in db.rows("SELECT DISTINCT date FROM suggestions ORDER BY date"):
        t = plan.day(r["date"])
        res += _day_signals(t, today, half)
    for z in db.rows("SELECT * FROM learn_log"):
        res.append({"ts": z["ts"], "recipe_id": z["recipe_id"], "kind": z["kind"], "weight": WEIGHT.get(z["kind"], 0),
                    "reason": z["reason"]})
    return res


def _day_signals(t, today, half):
    import plan
    res: list[dict[str, Any]] = []
    vs = t["suggestions"]
    if not vs:
        return res
    rejected = {v["id"] for v in vs if len(v["against"]) > half}
    for v in vs:
        if v["id"] in rejected:
            z = max([s.get("ts") or 0 for s in db.rows("SELECT ts FROM votes WHERE suggestion_id=?", v["id"])] or [v["ts"] or 0])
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
    # Another dish pushed AI suggestions aside (vote, change, fix, “AI: something else”)
    reason = plan.wish_text(t["date"])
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
    """Before “Take out of the plan”: keep the signals of the day that would otherwise disappear with the suggestions."""
    import plan
    _table()
    t = plan.day(date)
    now = time.time()
    for s in _day_signals(t, plan.iso(plan.today()), len(plan.voters()) / 2):
        if s["kind"] in ("rejected", "rejected_manual", "replaced", "reason", "chosen"):
            db.run("INSERT INTO learn_log (ts, date, recipe_id, kind, who, reason) VALUES (?,?,?,?,?,?)",
                  s["ts"] or now, date, s["recipe_id"], s["kind"], who, s.get("reason"))
    if date < plan.iso(plan.today()):
        return          # cleaning up old days is no rejection
    half = len(plan.voters()) / 2
    for v in t["suggestions"]:
        # A rejected AI suggestion is already saved above; otherwise only the AI suggestion valid on that day counts
        if v["source"] == "ai" and len(v["against"]) <= half and t["winner"] in (None, v["id"]):
            db.run("INSERT INTO learn_log (ts, date, recipe_id, kind, who, reason) VALUES (?,?,?,?,?,?)",
                  now, date, v["recipe_id"], "removed", who, None)


def backup_suggestion(v, who):
    """Before deleting a single suggestion: keep the rejection or removal of an AI suggestion."""
    import plan
    t = plan.day(v["date"])
    x = next((y for y in t["suggestions"] if y["id"] == v["id"]), None)
    if not x:
        return
    now = time.time()
    if len(x["against"]) > len(plan.voters()) / 2:
        kind = "rejected" if x["source"] == "ai" else "rejected_manual"
    elif x["source"] == "ai" and v["date"] >= plan.iso(plan.today()):
        kind = "removed"
    else:
        return
    db.run("INSERT INTO learn_log (ts, date, recipe_id, kind, who, reason) VALUES (?,?,?,?,?,?)",
          now, v["date"], v["recipe_id"], kind, who, None)


def _decay(ts, now):
    days = max(0.0, (now - (ts or now)) / 86400)
    return 0.5 ** (days / HALF_LIFE_DAYS)


def learned(recipes=None, now=None):
    """-> {"recipe": {id: points}, "feature": {feature: points}}. recipes: {id: recipe_dict} (otherwise from the database)."""
    now = now or time.time()
    if not recipes:
        recipes = {r["id"]: db.recipe(r["id"]) for r in db.rows("SELECT id FROM recipes WHERE status IN ('ok','takeover','import_error')")}
    recipes = dict(recipes)
    rec: dict[int, float] = {}
    mm_sum: dict[str, float] = {}
    mm_cache = {}

    def mm_by(rid):
        if rid not in mm_cache:
            r = recipes.get(rid) or db.recipe(rid)
            mm_cache[rid] = features(r) if r else None
        return mm_cache[rid]

    # How common is a feature at all? A feature almost every recipe has (“simple”) says little about a rejection
    # – only what is special about the rejected recipe is learned (feature minus its frequency).
    frequent: dict[str, float] = {}
    for rid in recipes:
        for m in mm_by(rid) or []:
            frequent[m] = frequent.get(m, 0) + 1
    frequent = {m: n / max(1, len(recipes)) for m, n in frequent.items()}

    for s in signals():
        mm = mm_by(s["recipe_id"])
        if mm is None:              # recipe deleted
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
    """Extra points for the AI plan from what was learned (g = learned())."""
    p = g["recipe"].get(recipe["id"], 0)
    for m in features(recipe):
        p += g["feature"].get(m, 0)
    return p


def overview():
    """For admins: what the AI has learned so far (the clearest features and recipes)."""
    g = learned()
    names = {r["id"]: r["title"] for r in db.rows("SELECT id, title FROM recipes")}
    mm = sorted(g["feature"].items(), key=lambda x: x[1])
    rz = sorted(((names[k], round(v, 1)) for k, v in g["recipe"].items() if k in names and abs(v) >= 0.5), key=lambda x: x[1])
    return {"features_less": [(k, round(v, 1)) for k, v in mm if v <= -0.5][:10],
            "features_more": [(k, round(v, 1)) for k, v in reversed(mm) if v >= 0.5][:10],
            "recipes_less": [x for x in rz if x[1] < 0][:15], "recipes_more": [x for x in reversed(rz) if x[1] > 0][:15]}


def wish(text):
    """“Why?” text of a day -> requirements for the replacement on exactly this day (e.g. “No meat” -> without meat)."""
    t = _not_turned_round((text or "").lower())
    sides: set[str] = set()
    w = {"without_meat": bool(re.search(REASONS[0][0], t)), "without_fish": bool(re.search(REASONS[1][0], t)), "without_side": sides,
         "simple": bool(re.search(REASONS[5][0], t)), "cheap": bool(re.search(REASONS[6][0], t))}
    for pattern, target in REASONS[2:5]:
        if re.search(pattern, t):
            sides.add(target.split(":")[1])
    if re.search(r"vegetari|veggie|vegan", t):
        w["without_fish"] = True
    return w
