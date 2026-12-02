"""Fooodie am HA-Sprachassistenten (Assist): „What's for dinner today?“, Kochen per Stimme, Einkaufsliste, Plan, Abstimmen.

Die App legt in HA selbst die Automation „Fooodie – voice assistant“ an (Einstellung „sprachassistent“), mit Satz-Auslösern in allen
mitgelieferten Sprachen und – von der KI erzeugt und geprüft – in den KI-übersetzten. HA erkennt den Satz und schickt Absicht,
Platzhalter, Sprache und die Lauf-Kennung per rest_command.fooodie_post an /assist; die Antwort liest HA vor.

Wer spricht: Ein Lautsprecher kennt die Person nicht – er gilt als Haushalt (darf vorschlagen, tauschen, Einkaufsliste füllen).
Die Person zählt nur, wenn HA sie im Ablauf (Trace) dieser Automation festhält; eine mitgeschickte Benutzer-ID wäre fälschbar.
"""
import datetime as dt
import difflib
import io
import json
import os
import re
import threading
import time
import traceback
import unicodedata

import assist_saetze as S
import i18n
import plan
import speicher as db
from i18n import _

AUTOMATION = "fooodie_voice_assistant"
HAUSHALT = plan.HAUSHALT
KOCHEN_GILT = 6 * 3600
_kochen = {}
_lock = threading.Lock()
_stand = {"laeuft": False, "meldung": "", "sprachen": []}


class Fehler(Exception):
    pass


# ---------------------------------------------------------------- Sprachen (mitgeliefert + KI)
def _ki_datei(code):
    import uebersetzung
    return os.path.join(uebersetzung.ORDNER, "%s_assist.json" % code)


def _ki_lesen(code):
    try:
        with io.open(_ki_datei(code), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def saetze(code):
    return S.SAETZE.get(code) or _ki_lesen(code).get("saetze") or {}


def tage(code):
    return S.TAGE.get(code) or _ki_lesen(code).get("tage") or S.TAGE["en"]


def _flach(s):
    s = unicodedata.normalize("NFKD", str(s or "").lower().replace("ß", "ss"))
    return " ".join(re.sub(r"[^a-z0-9' -]+", " ", "".join(c for c in s if not unicodedata.combining(c))).split())


def datum_aus(text, code=None, heute=None):
    """„today“, „morgen“, „mañana“, „le vendredi“, „next Monday“ … -> Datum (None = nicht erkannt)."""
    heute = heute or plan.heute()
    t = _flach(text)
    if not t:
        return heute
    reihe = [code] if code else []
    reihe += [c for c in list(S.TAGE) if c != code]
    wort = lambda w: bool(w) and re.search(r"(^|\s)%s(\s|$)" % re.escape(w), t)       # ganzes Wort
    stamm = lambda w: bool(w) and re.search(r"(^|\s)%s" % re.escape(w), t)            # Wortanfang („nächst“, „próxim“)
    for c in reihe:
        w = [_flach(x) for x in tage(c)[:5]]
        tage_w = [_flach(x) for x in tage(c)[5]]
        if wort(w[2]):
            return heute + dt.timedelta(days=2)
        if wort(w[0]):
            return heute
        if wort(w[1]):
            return heute + dt.timedelta(days=1)
        if wort(w[3]):
            return heute - dt.timedelta(days=1)
        for i, n in enumerate(tage_w):
            if wort(n):
                ab = (i - heute.weekday()) % 7
                if stamm(w[4]) and ab == 0:
                    ab = 7
                return heute + dt.timedelta(days=ab)
    return None


def _tag_text(d, nach_praep=False):
    """„today“, „tomorrow“, „on Saturday“ – nach einer Präposition („for …“) ohne „on“: „for Saturday“."""
    diff = (d - plan.heute()).days
    if diff == 0:
        return _("today")
    if diff == 1:
        return _("tomorrow")
    if diff == 2:
        return _("the day after tomorrow")
    if diff == -1:
        return _("yesterday")
    name = _wochentag(d)
    return name if nach_praep else _("on %s") % name


def _wochentag(d):
    code = i18n.sprache()
    name = tage(code)[5][d.weekday()]
    return name[:1].upper() + name[1:] if code in ("en", "de") else name      # nur EN/DE schreiben Wochentage groß


def _gross(s):
    return s[:1].upper() + s[1:]


def _sprechbar(titel):
    return re.sub(r"\s*/\s*", ", ", str(titel or "")).strip(" ,")


def _aufzaehlen(teile):
    teile = [x for x in teile if x]
    if len(teile) <= 1:
        return "".join(teile)
    return ", ".join(teile[:-1]) + _(" and ") + teile[-1]


# ---------------------------------------------------------------- Rezepte finden
def rezept_finden(text):
    t = _flach(text)
    if not t:
        return None
    woerter = set(t.split())
    best, punkte = None, 0.0
    for r in db.alle("SELECT id, titel FROM rezepte WHERE status IN ('ok','uebernahme','import_fehler')"):
        n = _flach(r["titel"])
        p = max(difflib.SequenceMatcher(None, t, n).ratio(),
                len(woerter & set(n.split())) / max(1, len(woerter)) * 0.9 + (0.1 if t in n else 0))
        if p > punkte:
            best, punkte = r, p
    return db.rezept(best["id"]) if best and punkte >= 0.55 else None


def _gericht_am(d):
    rid = plan.gewinner_rezept(d.isoformat())
    return db.rezept(rid) if rid else None


def _rezept_aus(gericht, tag, code):
    if gericht and datum_aus(gericht, code) is None:
        r = rezept_finden(gericht)
        if not r:
            raise Fehler(_("I couldn't find a recipe called “%s”.") % gericht)
        return r
    d = datum_aus(tag or gericht or "", code)
    r = _gericht_am(d) if d else None
    if not r:
        raise Fehler(_("Nothing is planned for %s.") % _tag_text(d, True) if d else _("Which dish do you mean?"))
    return r


# ---------------------------------------------------------------- Antworten
def essen(tag, code):
    d = datum_aus(tag, code)
    if d is None:
        raise Fehler(_("Which day do you mean?"))
    t = plan.tag(d.isoformat())
    wann = _tag_text(d)
    if not t["gewinner"]:
        if t["vorschlaege"]:
            return _("Nothing is decided for %s yet. Suggested: %s.") % (_tag_text(d, True), _aufzaehlen([_sprechbar(v["titel"]) for v in t["vorschlaege"]]))
        return _("Nothing is planned for %s yet.") % _tag_text(d, True)
    titel = _sprechbar(next(v["titel"] for v in t["vorschlaege"] if v["id"] == t["gewinner"]))
    if t["status"] == "offen":
        satz = _("%s, %s is in the lead – not decided yet.") % (_gross(wann), titel)
    elif d < plan.heute():
        satz = _("%s you had %s.") % (_gross(wann), titel)
    else:
        satz = _("%s there is %s.") % (_gross(wann), titel)
    extra = [_sprechbar(g["titel"]) for g in t.get("gaenge") or [] if g.get("titel")]
    if extra:
        satz += " " + _("With it: %s.") % _aufzaehlen(extra)
    return satz


def woche():
    h = plan.heute()
    teile = []
    for i in range(7):
        d = h + dt.timedelta(days=i)
        r = _gericht_am(d)
        wann = _gross(_tag_text(d)) if i < 2 else _gross(_wochentag(d))
        teile.append("%s: %s" % (wann, _sprechbar(r["titel"]) if r else _("nothing yet")))
    return ". ".join(teile) + "."


EINHEITEN = [("EL", "tablespoons"), ("TL", "teaspoons"), ("tbsp", "tablespoons"), ("tsp", "teaspoons"), ("g", "grams"), ("kg", "kilos"),
             ("ml", "millilitres"), ("l", "litres")]


def _zutat_sprechen(z):
    z = str(z).strip()
    if z.startswith("##"):
        return None
    alt = None
    while alt != z:                                   # Klammer-Notizen („(Note 1)“, „(, minced)“) liest niemand gern vor
        alt, z = z, re.sub(r"\s*\([^()]*\)", "", z)
    z = " ".join(z.replace(" ,", ",").split()).strip(" ,")
    if not z:
        return None
    for a, b in EINHEITEN:
        z = re.sub(r"(\d)\s*%s\b" % re.escape(a), lambda m, b=b: m.group(1) + " " + _(b), z)
    return z


def zutaten(gericht, tag, code):
    r = _rezept_aus(gericht, tag, code)
    z = [x for x in (_zutat_sprechen(z) for z in r.get("zutaten") or []) if x]
    if not z:
        return _("No ingredients are saved for %s.") % _sprechbar(r["titel"])
    if r.get("portionen"):
        return _("For %s (%s servings) you need: %s.") % (_sprechbar(r["titel"]), r["portionen"], _aufzaehlen(z))
    return _("For %s you need: %s.") % (_sprechbar(r["titel"]), _aufzaehlen(z))


def _schritt_satz(r, i):
    s = r["schritte"][i]
    satz = _("Step %d of %d: %s") % (i + 1, len(r["schritte"]), s)
    m = re.search(r"(\d+)\s*(?:-|–|to|bis|a|à)?\s*(\d+)?\s*(?:min|Min)", s)
    if m:
        satz += " " + _("Say “set a timer for %s minutes” if I should count along.") % (m.group(2) or m.group(1))
    return satz


def kochen(geraet, gericht, tag, code):
    r = _rezept_aus(gericht, tag, code)
    if not r.get("schritte"):
        return _("No steps are saved for %s.") % _sprechbar(r["titel"])
    with _lock:
        _kochen[geraet] = {"rezept_id": r["id"], "schritt": 0, "zeit": time.time()}
    return _("Let's cook %s. Say “next step”, “step back” or “repeat the step”.") % _sprechbar(r["titel"]) + " " + _schritt_satz(r, 0)


def schritt(geraet, wie):
    with _lock:
        k = _kochen.get(geraet)
        if not k or time.time() - k["zeit"] > KOCHEN_GILT:
            raise Fehler(_("Nothing is being cooked right now. Say for example: let's cook lasagne."))
        r = db.rezept(k["rezept_id"])
        n = len(r.get("schritte") or [])
        if wie == "ende":
            _kochen.pop(geraet, None)
            return _("Enjoy your meal!")
        neu = k["schritt"] + {"weiter": 1, "zurueck": -1}.get(wie, 0)
        if neu >= n:
            _kochen.pop(geraet, None)
            return _("That was the last step. Enjoy your meal!")
        k.update(schritt=max(0, neu), zeit=time.time())
        return _schritt_satz(r, k["schritt"])


def vorrat_frage(zutat):
    import vorrat
    import zutaten as Z
    if os.environ.get("ESSEN_VORRAT") != "true":
        return _("The pantry is switched off in Fooodie.")
    t = _flach(zutat)
    if not t:
        raise Fehler(_("Which ingredient do you mean?"))
    teile = Z.zerlege(zutat)
    name = teile[0]["name"] if teile and teile[0].get("bekannt") else None
    for g in vorrat.uebersicht()["vorrat"]:
        if (name and g["zutat"] == name) or t in _flach(g["anzeige"]):
            if not g["packungen"]:
                return _("%s is not in the pantry right now.") % g["anzeige"]
            s = g.get("summe") or {}
            satz = _("Yes, there is %s.") % g["anzeige"]
            if s.get("menge"):
                satz = _("Yes, there is %s – about %s %s.") % (g["anzeige"], ("%g" % s["menge"]), s.get("einheit") or "")
            return satz + (" " + _("It's running low.") if g.get("knapp") else "")
    return _("I couldn't find %s in the pantry.") % zutat.strip()


def einkauf(tag, code, fuellen):
    d = datum_aus(tag, code)
    if d is None:
        raise Fehler(_("For which day?"))
    r = _gericht_am(d)
    if not r:
        return _("Nothing is planned for %s yet – there's nothing to put on the list.") % _tag_text(d, True)
    erg = fuellen(d.isoformat())
    return _("The ingredients for %s (%s) are on the shopping list – %d items now.") % (_sprechbar(r["titel"]), _tag_text(d), erg.get("eintraege", 0))


def planen(person, gericht, tag, code):
    d = datum_aus(tag, code)
    if d is None:
        raise Fehler(_("For which day should I plan it?"))
    if d < plan.heute():
        raise Fehler(_("That day is already over."))
    r = rezept_finden(gericht)
    if not r:
        raise Fehler(_("I couldn't find a recipe called “%s”.") % gericht)
    if person:
        plan.vorschlagen(d.isoformat(), r["id"], person)
    else:
        plan.vorschlagen(d.isoformat(), r["id"], HAUSHALT, quelle="sprache", stimme=False)
    t = plan.tag(d.isoformat())
    if t["gewinner"] and next(v["rezept_id"] for v in t["vorschlaege"] if v["id"] == t["gewinner"]) == r["id"]:
        return _("%s is planned for %s.") % (_sprechbar(r["titel"]), _tag_text(d, True))
    return _("%s is suggested for %s – now everyone can vote.") % (_sprechbar(r["titel"]), _tag_text(d, True))


def tauschen(person, tag, code):
    d = datum_aus(tag, code)
    if d is None:
        raise Fehler(_("Which day should I swap?"))
    info = plan.ki_tag(person or HAUSHALT, d.isoformat())
    neu = (db.rezept(info["tage"][0]["rezept_id"]) or {}).get("titel") if info.get("tage") else None
    if not neu:
        return _("I couldn't find anything else that fits for %s right now.") % _tag_text(d, True)
    return _("New suggestion for %s: %s.") % (_tag_text(d, True), _sprechbar(neu))


def stimme(person, gericht, tag, wert, code):
    if not person:
        raise Fehler(_("Voting by voice only works in the Home Assistant app – there I know who you are."))
    d = datum_aus(tag, code) if tag else None
    r = rezept_finden(gericht) if gericht else None
    if d:
        vs = db.alle("SELECT v.id, v.datum, r.titel, v.rezept_id FROM vorschlaege v JOIN rezepte r ON r.id=v.rezept_id WHERE v.datum=?", d.isoformat())
    else:
        vs = db.alle("SELECT v.id, v.datum, r.titel, v.rezept_id FROM vorschlaege v JOIN rezepte r ON r.id=v.rezept_id WHERE v.datum>=? ORDER BY v.datum",
                     plan.heute().isoformat())
    if r:
        vs = [v for v in vs if v["rezept_id"] == r["id"]]
    elif gericht:
        vs = [v for v in vs if _flach(gericht) in _flach(v["titel"])]
    if not vs:
        raise Fehler(_("There's no suggestion to vote on for that."))
    if len(vs) > 1 and not r:
        raise Fehler(_("There are several suggestions: %s. Which one do you mean?") % _aufzaehlen([_sprechbar(v["titel"]) for v in vs[:4]]))
    v = vs[0]
    plan.abstimmen(v["id"], person, wert)
    meinung = {"ja": _("You're for it"), "nein": _("You're against it"), "unbedingt": _("You really want it")}[wert]
    return _("Noted. %s: %s %s.") % (meinung, _sprechbar(v["titel"]), _tag_text(dt.date.fromisoformat(v["datum"])))


def wer_spricht(d):
    """-> ("haushalt", None) Lautsprecher | ("person", Name) darf planen | ("lesen", Name) nur abfragen | ("nein", None) kein Zugriff
    oder kein echter Lauf der Sprach-Automation (z. B. rest_command von Hand aufgerufen)."""
    try:
        import hauser
        l = hauser.lauf(AUTOMATION, d.get("lauf"))
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        l = None
    if l is None:
        return "nein", None
    if not l.get("user_id"):
        return "haushalt", None
    import hauser
    name = next((u.get("name") for u in hauser.benutzer() or [] if u.get("id") == l["user_id"]), None)
    zugriff = plan.zugriff(name) if name else "kein"
    return ("person" if zugriff == "voll" else "lesen" if zugriff == "lesen" else "nein"), name


AENDERN = ("einkauf", "planen", "tauschen", "dafuer", "dagegen", "unbedingt")


def antworten(d, fuellen):
    """d = {absicht, tag, gericht, zutat, geraet, sprache, lauf} -> {"antwort": Satz in der Sprache des Gesprächs}"""
    code = str(d.get("sprache") or "").lower()[:2]
    if code:
        i18n.setzen(code)
    a = str(d.get("absicht") or "").strip()
    tag, gericht = str(d.get("tag") or "").strip(), str(d.get("gericht") or "").strip()
    if gericht and not tag:                         # „I vote for lasagne on Friday“ -> Gericht + Tag
        woerter = gericht.split()
        for n in range(min(3, len(woerter) - 1), 0, -1):
            ende = " ".join(woerter[-n:])
            if datum_aus(ende, code) is not None:
                tag = ende
                gericht = re.sub(r"\s+(on|am|for|für|el|le|il|op|voor|per|pour|para|the)$", "", " ".join(woerter[:-n]), flags=re.I)
                break
    geraet = str(d.get("geraet") or "-")[:80]
    try:
        if a not in S.ABSICHTEN:
            raise Fehler(_("Fooodie can't do that yet."))
        art, name = wer_spricht(d)
        if art == "nein":
            raise Fehler(_("Fooodie only answers its voice assistant – and only people who may use Fooodie."))
        if art == "lesen" and a in AENDERN:
            raise Fehler(_("You can only look things up in Fooodie, not change them."))
        person = name if art == "person" else None
        if a == "essen":
            s = essen(tag, code)
        elif a == "woche":
            s = woche()
        elif a == "zutaten":
            s = zutaten(gericht, tag, code)
        elif a == "kochen":
            s = kochen(geraet, gericht, tag, code)
        elif a in ("weiter", "zurueck", "nochmal", "ende"):
            s = schritt(geraet, a)
        elif a == "einkauf":
            s = einkauf(tag, code, fuellen)
        elif a == "vorrat":
            s = vorrat_frage(d.get("zutat") or gericht)
        elif a == "planen":
            s = planen(person, gericht, tag, code)
        elif a == "tauschen":
            s = tauschen(person, tag, code)
        else:
            s = stimme(person, gericht, tag, {"dafuer": "ja", "dagegen": "nein"}.get(a, a), code)
    except (Fehler, plan.Fehler) as e:
        s = str(e)
    return {"antwort": s}


# ---------------------------------------------------------------- Automation in HA anlegen
def automation(codes):
    """Konfiguration der Automation: je Absicht ein Satz-Auslöser mit den Sätzen aller Sprachen."""
    ausloeser = []
    for a in S.ABSICHTEN:
        befehle = []
        for c in codes:
            for x in saetze(c).get(a) or []:
                if x not in befehle and not S.pruefe_satz(x):
                    befehle.append(x)
        if befehle:
            ausloeser.append({"trigger": "conversation", "id": a, "command": befehle})
    return {
        "alias": "Fooodie – voice assistant",
        "description": "Created by the Fooodie app (Settings → Language → Voice assistant). Changes here are overwritten – "
                       "switch it off in Fooodie instead.",
        "mode": "parallel", "max": 5,
        "triggers": ausloeser,
        "actions": [
            {"action": "rest_command.fooodie_post", "continue_on_error": True, "response_variable": "antwort",
             "data": {"pfad": "assist", "daten": {
                 "absicht": "{{ trigger.id }}",
                 "tag": "{{ trigger.slots.tag | default('') }}",
                 "gericht": "{{ trigger.slots.gericht | default('') }}",
                 "zutat": "{{ trigger.slots.zutat | default('') }}",
                 "sprache": "{{ trigger.user_input.language if trigger.user_input is defined and trigger.user_input else '' }}",
                 "geraet": "{{ trigger.satellite_id or trigger.device_id or '' }}",
                 "lauf": "{{ context.id }}"}}},
            {"set_conversation_response": "{{ antwort.content.antwort if antwort is defined and antwort.content is mapping and "
                                          "antwort.content.antwort is defined else 'Fooodie is not answering right now.' }}"},
        ],
    }


def sprachen():
    """Alle Sprachen, die Fooodie kann: mitgelieferte Sätze + KI-übersetzte (mit oder ohne fertige Sätze)."""
    import uebersetzung
    return sorted(set(S.SAETZE) | set(uebersetzung.vorhanden()))


def _ki_erzeugen(code, frage=None):
    """Sätze und Tageswörter für eine KI-Sprache erzeugen; nur Geprüftes wird gespeichert."""
    import ki
    import uebersetzung
    frage = frage or (lambda p: ki.frage_json(p)[0])
    prompt = ("Translate these voice commands for the Home Assistant voice assistant from English into %s. They use Home Assistant's "
              "sentence template syntax: [optional words], (alternative|words), {slot}. Keep the syntax and keep every {slot} name exactly "
              "({tag} = a day, {gericht} = a dish, {zutat} = an ingredient); never put two {slots} directly next to each other; "
              "lower case, no punctuation at the end; add natural variants a native speaker would say. Also give the words for "
              "today, tomorrow, the day after tomorrow, yesterday, the word for \"next\" (as in next Monday, only its stem) and the weekdays "
              "starting with Monday, all lower case.\nAnswer ONLY as JSON {\"saetze\": {key: [sentences]}, \"tage\": [today, tomorrow, "
              "day_after_tomorrow, yesterday, next, [monday … sunday]]}.\n%s"
              % (uebersetzung.name(code), json.dumps(S.SAETZE["en"], ensure_ascii=False)))
    a = frage(prompt)
    if not isinstance(a, dict) or not S.pruefe_tage(a.get("tage")):
        raise Fehler("AI answer unusable (day words)")
    gut = {}
    for k in S.ABSICHTEN:
        vorlagen = S.SAETZE["en"][k]
        platz = set().union(*[set(S._PLATZ.findall(v)) for v in vorlagen])
        liste = [x.strip() for x in (a.get("saetze") or {}).get(k) or [] if isinstance(x, str)]
        liste = [x for x in liste if not S.pruefe_satz(x) and set(S._PLATZ.findall(x)) <= platz]
        if liste:
            gut[k] = liste[:8]
    if len(gut) < len(S.ABSICHTEN) * 2 // 3:
        raise Fehler("AI answer unusable (too few sentences)")
    os.makedirs(os.path.dirname(_ki_datei(code)), exist_ok=True)
    with io.open(_ki_datei(code), "w", encoding="utf-8") as f:
        json.dump({"saetze": gut, "tage": a["tage"], "zeit": time.time()}, f, ensure_ascii=False, indent=0)
    return gut


def _rest_command_da():
    import ha
    try:
        for d in ha._ruf("/services") or []:
            if d.get("domain") == "rest_command":
                return "fooodie_post" in (d.get("services") or {})
    except Exception:  # noqa: BLE001
        return None
    return False


def einrichten(an=True, ki=True):
    """Automation in HA anlegen/aktualisieren (an) oder entfernen. KI-Sprachen ohne Sätze werden im Hintergrund nachgeholt."""
    import ha
    if not ha.verfuegbar():
        raise Fehler(_("Only possible in the Home Assistant app."))
    if not an:
        try:
            req = __import__("urllib.request").request.Request(ha.URL + "/config/automation/config/" + AUTOMATION,
                                                                headers={"Authorization": "Bearer " + ha._token()}, method="DELETE")
            __import__("urllib.request").request.urlopen(req, timeout=30).read()
        except Exception:  # noqa: BLE001 – gibt es schon nicht
            pass
        _stand.update(meldung=_("Voice assistant switched off."), sprachen=[])
        return dict(_stand)
    codes = [c for c in sprachen() if saetze(c)]
    ha._ruf("/config/automation/config/" + AUTOMATION, automation(codes))
    da = _rest_command_da()
    _stand.update(sprachen=codes, meldung=_("Voice assistant ready in: %s.") % ", ".join(c.upper() for c in codes) +
                  ("" if da is not False else " " + _("Missing in Home Assistant: rest_command.fooodie_post (see the README).")))
    fehlen = [c for c in sprachen() if not saetze(c)]
    if ki and fehlen and not _stand["laeuft"]:
        def los():
            _stand["laeuft"] = True
            try:
                for c in fehlen:
                    try:
                        _ki_erzeugen(c)
                    except Exception as e:  # noqa: BLE001
                        print("Voice assistant: no sentences for %s: %s" % (c, e), flush=True)
                einrichten(True, ki=False)
            finally:
                _stand["laeuft"] = False
        threading.Thread(target=los, daemon=True).start()
    return dict(_stand)


def stand():
    return dict(_stand)
