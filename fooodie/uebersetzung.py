"""Fooodie in further languages: the AI configured in the app translates all interface texts from English.

Files under /data/sprachen/:
  <code>.json       translated by the AI   {english: translation}
  <code>.hand.json  changed by hand        (wins over the AI and survives a new AI run)
  _js.json          texts of the card (sent by the card, the server cannot read them itself)
Shipped with the app: sprachen/<code>.json (works without any AI; fills gaps of an AI run, hand edits go on top).
Placeholders ({0}, %s, %d, %(name)s) must survive, otherwise the English text is kept.
"""
import json
import os
import re
import threading
import time

ORDNER = os.environ.get("FOOODIE_SPRACHEN", "/data/sprachen")
MIT = os.environ.get("FOOODIE_SPRACHEN_APP", os.path.join(os.path.dirname(os.path.abspath(__file__)), "sprachen"))
PAKET = 25
NAMEN = {"fr": "French", "es": "Spanish", "it": "Italian", "nl": "Dutch", "pl": "Polish", "pt": "Portuguese", "sv": "Swedish",
         "da": "Danish", "nb": "Norwegian (Bokmål)", "no": "Norwegian", "fi": "Finnish", "cs": "Czech", "sk": "Slovak",
         "hu": "Hungarian", "tr": "Turkish", "el": "Greek", "ro": "Romanian", "hr": "Croatian", "sl": "Slovenian",
         "uk": "Ukrainian", "ru": "Russian", "bg": "Bulgarian", "lt": "Lithuanian", "lv": "Latvian", "et": "Estonian",
         "ca": "Catalan", "is": "Icelandic", "ja": "Japanese", "zh": "Chinese (simplified)", "ko": "Korean", "he": "Hebrew",
         "ar": "Arabic", "hi": "Hindi", "id": "Indonesian", "vi": "Vietnamese", "th": "Thai", "de": "German", "en": "English"}
# Kernbegriffe: zuerst einmal übersetzt und dann jedem Paket mitgegeben – so heißt „plan“ überall gleich
BEGRIFFE = ["plan", "week", "vote", "voting", "suggestion", "recipe", "recipes", "shopping list", "pantry", "ingredients", "steps",
            "servings", "AI", "AI plan", "settings", "sidebar", "admin", "device", "dish", "starter", "side dish", "dessert",
            "activity", "leftovers", "eating out", "rating", "import", "preview", "bookmarklet", "network storage", "API key"]
ANREDE = ("Address the user informally and ALWAYS the same way: the informal singular (French “tu”, Spanish “tú”, Italian “tu”, "
          "Dutch “je”, Portuguese “tu/você” as usual in the country, Polish “ty”) – never the formal form (no “vous”, “usted”, “Lei”, “u”). "
          "Short button texts use the infinitive or imperative in the same informal form.")
_PLATZ = re.compile(r"\{\d+\}|%\(\w+\)[sd]|%[sd]")
_lock = threading.Lock()
_stand = {}            # code -> {laeuft, fertig, gesamt, fehler}
_cache = {}            # code -> (mtime, dict)


def gueltig(code):
    return bool(re.fullmatch(r"[a-z]{2,3}", str(code or "")))


def name(code):
    return NAMEN.get(code, code)


def _pfad(code, art=""):
    return os.path.join(ORDNER, "%s%s.json" % (code, art))


def _lesen(pfad):
    try:
        with open(pfad, encoding="utf-8") as f:
            d = json.load(f)
        return {str(k): str(v) for k, v in d.items()} if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _schreiben(pfad, d):
    os.makedirs(ORDNER, exist_ok=True)
    tmp = pfad + ".neu"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(tmp, pfad)


def _codes(ordner):
    try:
        return {n[:-5] for n in os.listdir(ordner) if re.fullmatch(r"[a-z]{2,3}\.json", n)}
    except OSError:
        return set()


def vorhanden():
    """Sprachen mit Übersetzung (außer en/de, die eingebaut sind): mitgelieferte und von der KI übersetzte."""
    return sorted(_codes(ORDNER) | _codes(MIT))


def mitgeliefert(code):
    """Die mit der App ausgelieferte Übersetzung (z. B. Spanisch) – {englisch: text}."""
    return _lesen(os.path.join(MIT, "%s.json" % code)) if gueltig(code) else {}


def texte(code):
    """Übersetzung (KI + von Hand) – für die Karte und für _()."""
    if not gueltig(code) or code in ("en", "de"):
        return {}
    try:
        stempel = max(os.path.getmtime(p) for p in (_pfad(code), _pfad(code, ".hand"), os.path.join(MIT, "%s.json" % code))
                      if os.path.exists(p))
    except ValueError:
        return {}
    alt = _cache.get(code)
    if alt and alt[0] == stempel:
        return alt[1]
    d = _lesen(_pfad(code))
    d.update(mitgeliefert(code))          # die mitgelieferte (geprüfte) Übersetzung geht vor einer KI-Runde
    d.update({k: v for k, v in _lesen(_pfad(code, ".hand")).items() if v})
    d = {k: _rand(k, v) for k, v in d.items() if v}
    _cache[code] = (stempel, d)
    return d


KARTE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "karte.js")
_karte = {"zeit": None, "texte": set()}


def karten_texte(pfad=None):
    """Die Texte der Karte (Schlüssel von ESSEN_DE in karte.js) – liest der Server selbst, damit nichts veraltet."""
    pfad = pfad or KARTE
    try:
        zeit = os.path.getmtime(pfad)
    except OSError:
        return set()
    if pfad == KARTE and _karte["zeit"] == zeit:
        return _karte["texte"]
    with open(pfad, encoding="utf-8") as f:
        js = f.read()
    a = js.find("const ESSEN_DE = {")
    teile = [js[a:js.find("\n};", a)]] if a >= 0 else []
    teile += re.findall(r"^Object\.assign\(ESSEN_DE, (\{.*\})\);$", js, re.M)
    paar = re.compile(r'"((?:[^"\\]|\\.)*)"\s*:\s*"(?:[^"\\]|\\.)*"')
    texte = {json.loads('"%s"' % k) for t in teile for k in paar.findall(t)}
    texte = {t for t in texte if t.strip()}
    if pfad == KARTE:
        _karte.update(zeit=zeit, texte=texte)
    return texte


def quellen(js_texte=None):
    """Alle englischen Texte: die des Servers (Schlüssel von de.json) und die der Karte (aus karte.js; sonst die zuletzt
    von der Karte geschickten)."""
    from i18n import _DE
    if js_texte:
        _schreiben(os.path.join(ORDNER, "_js.json"), {str(t)[:2000]: "" for t in js_texte if isinstance(t, str) and t.strip()})
    js = karten_texte() or set(_lesen(os.path.join(ORDNER, "_js.json")))
    return sorted(set(_DE) | js)


def _rand(en, t):
    """Leerzeichen und Zeilenumbrüche am Anfang und Ende wie im Original (Texte werden aneinandergehängt)."""
    return re.match(r"^\s*", en).group() + t.strip() + re.search(r"\s*$", en).group()


def _passt(en, ueb):
    return isinstance(ueb, str) and ueb.strip() and sorted(_PLATZ.findall(en)) == sorted(_PLATZ.findall(ueb))


# ---------------------------------------------------------------- Prüfung: passt die Übersetzung?
# Förmliche Anrede (die App duzt): ein Treffer ist ein Hinweis, kein Fehler
FORMELL = {"fr": r"\b(?:vous|votre|vos)\b", "es": r"\b(?:usted|ustedes|su receta)\b", "it": r"(?<=\w )\b(?:Lei|Suo|Sua|Suoi|Sue)\b",
           "nl": r"\b(?:u|uw)\b", "pt": r"\b(?:o senhor|a senhora|vocês)\b", "pl": r"\b(?:Pan|Pani|Państwo)\b",
           "cs": r"\b(?:Vy|Vás|Vám|Váš)\b", "sv": r"\bNi\b", "da": r"\bDe\b(?= )", "nb": r"\bDem\b", "ru": r"\b(?:Вы|Вас|Вам|Ваш)\b",
           "uk": r"\b(?:Ви|Вас|Вам|Ваш)\b", "tr": r"\b(?:Siz|Sizin)\b", "el": r"\bΕσείς\b"}
# Sprachen mit eigener Schrift: ohne ein einziges Zeichen dieser Schrift ist der Text nicht übersetzt
SCHRIFT = {"ja": "[\u3040-\u30ff\u4e00-\u9fff]", "zh": "[\u4e00-\u9fff]", "ko": "[\uac00-\ud7af]", "ru": "[\u0400-\u04ff]",
           "uk": "[\u0400-\u04ff]", "bg": "[\u0400-\u04ff]", "sr": "[\u0400-\u04ffa-z]", "el": "[\u0370-\u03ff]",
           "he": "[\u0590-\u05ff]", "ar": "[\u0600-\u06ff]", "fa": "[\u0600-\u06ff]", "ur": "[\u0600-\u06ff]",
           "hi": "[\u0900-\u097f]", "bn": "[\u0980-\u09ff]", "ta": "[\u0b80-\u0bff]", "te": "[\u0c00-\u0c7f]", "th": "[\u0e00-\u0e7f]",
           "ka": "[\u10a0-\u10ff]", "hy": "[\u0530-\u058f]"}
_EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u23F0-\u23FF]")
# Eigennamen dürfen gleich bleiben (Produkte, Gerichte)
NAMEN_RE = re.compile(r"Home Assistant|Fooodie|Google Gemini|Gemini|Google|Anthropic|Claude|OpenAI|OpenRouter|Ollama|Mealie|"
                      r"Pollinations|Open Food Facts|Chili sin carne|LM Studio|LocalAI|Bring!|Todoist|HA|API|via")
HART = ("leer", "platzhalter", "schrift")          # so etwas wird gar nicht erst übernommen
GRUENDE = ("leer", "platzhalter", "schrift", "unuebersetzt", "anrede", "emoji", "umbrueche", "laenge")


def technisch(en):
    """Anweisungen an die KI, HTML, Lesezeichen-Code: bleiben absichtlich (fast) englisch."""
    return bool(re.search(r"javascript:|<!doctype|Answer ONLY|answer only as|^fooodie[ /]|\{\"", en))


def pruefe(code, en, text):
    """Gründe, warum eine Übersetzung nicht passt (leer = passt)."""
    if technisch(en):
        return []
    t = str(text or "")
    if not t.strip():
        return ["leer"]
    g = []
    if sorted(_PLATZ.findall(en)) != sorted(_PLATZ.findall(t)):
        g.append("platzhalter")
    if code in SCHRIFT and re.search(r"[A-Za-z]{3}", en) and not re.search(SCHRIFT[code], t):
        g.append("schrift")
    elif t.strip() == en.strip() and len(re.findall(r"[A-Za-z]{2,}", NAMEN_RE.sub(" ", en))) >= 3:
        g.append("unuebersetzt")
    if code in FORMELL and re.search(FORMELL[code], t):
        g.append("anrede")
    if set(_EMOJI.findall(en)) - set(_EMOJI.findall(t)):
        g.append("emoji")
    if en.count("\n") != t.count("\n"):
        g.append("umbrueche")
    if len(t) > 2.5 * len(en) + 20:
        g.append("laenge")
    return g


def pruefung(code):
    """Alle Texte einer Sprache prüfen -> [{en, text, gruende, hand, mit}] (nur die mit Hinweis)."""
    t = texte(code)
    hand, mit = _lesen(_pfad(code, ".hand")), mitgeliefert(code)
    erg = []
    for en in quellen():
        if en not in t:
            continue
        g = pruefe(code, en, t[en])
        if g:
            erg.append({"en": en, "text": t[en], "gruende": g, "hand": en in hand, "mit": en in mit and en not in hand})
    return erg


def stand(code):
    s = dict(_stand.get(code) or {})
    q = quellen()
    fertig = len([t for t in q if t in texte(code)])
    s.update(gesamt=len(q), fertig=fertig, name=name(code))
    s.setdefault("laeuft", False)
    if not s["laeuft"]:
        s["hinweise"] = len(pruefung(code))
    return s


def starten(code, js_texte=None, frage=None, neu=False, nur_hinweise=False):
    """Übersetzung im Hintergrund starten (nur Fehlendes; neu=True: alles außer den von Hand geänderten Texten).
    frage(prompt) -> (dict, quelle) – Standard: ki.frage_json."""
    if not gueltig(code) or code in ("en", "de"):
        raise ValueError("Unknown language code.")
    with _lock:
        if (_stand.get(code) or {}).get("laeuft"):
            return stand(code)
        _stand[code] = {"laeuft": True, "fehler": None, "start": time.time()}
    alle = quellen(js_texte)
    if neu:
        for p in (_pfad(code), _pfad(code, ".begriffe")):
            if os.path.exists(p):
                os.replace(p, p + ".alt")          # die alte Fassung bleibt als Sicherung liegen
        _schreiben(_pfad(code), {})
        _cache.pop(code, None)
    if not neu:                       # mitgelieferte Texte gelten schon – nur, was dort fehlt
        mit = mitgeliefert(code)
        alle = [t for t in alle if t not in mit]
    nochmal = False
    if nur_hinweise:                  # nur die Texte mit Hinweis (nicht die von Hand geänderten) neu übersetzen
        nochmal = True
        alle = [h["en"] for h in pruefung(code) if not h["hand"] and not h["mit"]]
        d = _lesen(_pfad(code))
        for en in alle:
            d.pop(en, None)
        _schreiben(_pfad(code), d)
        _cache.pop(code, None)
    threading.Thread(target=_laufen, args=(code, alle, frage, nochmal), daemon=True).start()
    return stand(code)


def _laufen(code, alle, frage, nochmal=False):
    if frage is None:
        import ki
        frage = lambda p: ki.frage_json(p, eilig=True)  # noqa: E731 – KI in HA zuerst (schneller als ein kleines lokales Modell)
    try:
        d = _lesen(_pfad(code))
        offen = [t for t in alle if t not in d]
        begriffe = _lesen(_pfad(code, ".begriffe"))
        if offen and not begriffe:
            try:
                antwort, _quelle = frage("Translate these terms of “Fooodie”, a family meal-planning app, from English into %s. "
                                     "Pick the most natural everyday word for a family app and keep it short.\n"
                                     "Answer ONLY as a JSON object {\"English term\": \"translation\"}.\nTerms:\n%s"
                                     % (name(code), json.dumps(BEGRIFFE, ensure_ascii=False)))
            except Exception:  # noqa: BLE001 – ohne Begriffsliste geht es auch
                antwort = None
            if isinstance(antwort, dict):
                begriffe = {k: str(v).strip() for k, v in antwort.items() if k in BEGRIFFE and isinstance(v, str) and v.strip()}
                _schreiben(_pfad(code, ".begriffe"), begriffe)
        glossar = "; ".join("%s = %s" % (k, v) for k, v in sorted(begriffe.items()))
        pakete = [(offen[i:i + PAKET], nochmal) for i in range(0, len(offen), PAKET)]
        n = 0
        while pakete:
            paket, wieder = pakete.pop(0)
            n += 1
            prompt = ("Translate these user-interface texts of “Fooodie”, a family meal-planning app for Home Assistant, from English "
                      "into %s. Use the informal, friendly tone of a family app and short words that fit on buttons. Keep emoji, "
                      "punctuation, line breaks and placeholders such as {0}, %%s, %%d exactly. Do not translate the name Fooodie or "
                      "Home Assistant.\n%s\nUse these terms consistently: %s.\n%sAnswer ONLY as a JSON object {\"English text\": \"translation\"} "
                      "with exactly the texts given.\nTexts:\n%s" % (
                          name(code), ANREDE, glossar or "-",
                          "These texts were translated before but failed a check (formal address, left in English, wrong script, "
                          "placeholders or emoji missing, far too long) – translate them carefully.\n" if wieder else "",
                          json.dumps(paket, ensure_ascii=False, indent=0)))
            antwort, _quelle = frage(prompt)
            schlecht = []
            if isinstance(antwort, dict):
                for en in paket:
                    t = antwort.get(en)
                    if isinstance(t, str) and _passt(en, t) and not set(pruefe(code, en, t)) & set(HART):
                        d[en] = t.strip()
                    else:
                        schlecht.append(en)
            if schlecht and not wieder:          # was die Prüfung nicht besteht, bekommt die KI einmal mit Hinweis zurück
                pakete.append((schlecht, True))
            _schreiben(_pfad(code), d)
            _stand[code]["fertig_pakete"] = n
    except Exception as e:  # noqa: BLE001 – bis hierher Übersetztes bleibt, nochmal starten macht weiter
        _stand[code]["fehler"] = str(e)[:300]
    finally:
        _stand[code]["laeuft"] = False


def bearbeiten(code, aenderungen):
    """Von Hand geändert: {englisch: text} (leer = wieder die KI-Übersetzung)."""
    if not gueltig(code) or code in ("en", "de") or not isinstance(aenderungen, dict):
        raise ValueError("Invalid change.")
    hand = _lesen(_pfad(code, ".hand"))
    for en, neu in list(aenderungen.items())[:2000]:
        neu = str(neu or "").strip()[:2000]
        if not neu:
            hand.pop(en, None)
        elif _passt(en, neu):
            hand[en] = neu
        else:
            raise ValueError("Placeholders such as {0} or %s must stay in the text: " + en[:80])
    _schreiben(_pfad(code, ".hand"), hand)
    if not os.path.exists(_pfad(code)):
        _schreiben(_pfad(code), {})
    _cache.pop(code, None)
    return liste(code)


def liste(code):
    """Für die Bearbeitung: alle Texte mit Übersetzung und ob von Hand."""
    ki_d, hand, mit = _lesen(_pfad(code)), _lesen(_pfad(code, ".hand")), mitgeliefert(code)
    return {"code": code, "name": name(code), "stand": stand(code), "mitgeliefert": bool(mit),
            "texte": [{"en": t, "text": hand.get(t) or mit.get(t) or ki_d.get(t) or "", "hand": t in hand} for t in quellen()]}
