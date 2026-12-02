"""Pflege der mitgelieferten Sprachen (fooodie/sprachen/<code>.json).

  python werkzeuge/sprachen.py pruefen                 fehlende, überzählige und auffällige Texte melden (Exit-Code 1 bei Fehlern)
  python werkzeuge/sprachen.py nachtragen --ki claude  fehlende Texte mit einer KI übersetzen, prüfen und eintragen
  python werkzeuge/sprachen.py offen                   fehlende Texte als Liste nach werkzeuge/offen/<code>.json (zum Übersetzen von Hand)
  python werkzeuge/sprachen.py einspielen              ausgefüllte Listen aus werkzeuge/offen/ prüfen und eintragen
  python werkzeuge/sprachen.py neu pt --ki claude      neue Sprache anlegen und komplett übersetzen

Die Texte kommen aus de.json (Server) und ESSEN_DE in karte.js (Oberfläche) – also genau die Texte, die die App kennt.
KI-Schlüssel nur aus der Umgebung: ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY oder OLLAMA_URL (+ OLLAMA_MODEL).
Optionen: --sprache es (nur diese), --aufraeumen (überzählige Texte entfernen), --modell <name>.
"""
import argparse
import io
import json
import os
import re
import sys
import tempfile
import urllib.request

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(WURZEL, "fooodie")
SPRACHEN = os.path.join(APP, "sprachen")
OFFEN = os.path.join(WURZEL, "werkzeuge", "offen")
os.environ.setdefault("FOOODIE_SPRACHEN", tempfile.mkdtemp())       # nie in /data schreiben
sys.path.insert(0, APP)
import uebersetzung as U  # noqa: E402

PAKET = 40
GLOSSAR = ["Plan", "Recipe", "Recipes", "Shopping list", "Pantry", "Vote", "Suggestion", "Settings", "Ingredients", "Servings",
           "AI plan", "Dish", "Starter", "Side", "Dessert", "Activities", "Admin", "API key", "Import", "Preview"]


def lesen(p):
    try:
        with io.open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def schreiben(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=0, sort_keys=True) + "\n")


def quellen():
    """Alle englischen Texte der App: Server (de.json) und Oberfläche (ESSEN_DE in karte.js)."""
    texte = set(lesen(os.path.join(APP, "de.json"))) | U.karten_texte(os.path.join(APP, "karte.js"))
    return sorted(t for t in texte if t.strip())


def sprachen(nur=None):
    codes = sorted(n[:-5] for n in os.listdir(SPRACHEN) if re.fullmatch(r"[a-z]{2,3}\.json", n))
    return [c for c in codes if not nur or c == nur]


def pruefen(args):
    q = set(quellen())
    fehler = 0
    print("%d Texte in der App" % len(q))
    for c in sprachen(args.sprache):
        d = lesen(os.path.join(SPRACHEN, c + ".json"))
        fehlt, zuviel = sorted(q - set(d)), sorted(set(d) - q)
        hart, weich = [], []
        for en in sorted(q & set(d)):
            g = U.pruefe(c, en, d[en])
            (hart if set(g) & set(U.HART) else weich if g else []).append((en, g)) if g else None
        print("\n%s (%s): %d fehlen, %d überzählig, %d Fehler, %d Hinweise" % (c, U.name(c), len(fehlt), len(zuviel), len(hart), len(weich)))
        for en in fehlt[:10]:
            print("  fehlt:      ", en[:90].replace("\n", "⏎"))
        for en in zuviel[:10]:
            print("  überzählig: ", en[:90].replace("\n", "⏎"))
        for en, g in hart + weich:
            print("  %-12s %s  →  %s" % (",".join(g) + ":", en[:60].replace("\n", "⏎"), d[en][:60].replace("\n", "⏎")))
        fehler += len(fehlt) + len(hart) + (len(zuviel) if args.aufraeumen is False else 0)
    return 1 if fehler else 0


# ---------------------------------------------------------------- KI (nur mit Schlüssel aus der Umgebung)
def _post(url, daten, kopf):
    req = urllib.request.Request(url, json.dumps(daten).encode(), {"Content-Type": "application/json", **kopf})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode())


def _json(text):
    a, b = text.find("{"), text.rfind("}")
    return json.loads(text[a:b + 1])


def ki_frage(art, modell, prompt):
    if art == "claude":
        r = _post("https://api.anthropic.com/v1/messages", {"model": modell or "claude-sonnet-5-5", "max_tokens": 16000,
                                                             "messages": [{"role": "user", "content": prompt}]},
                  {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
        return _json("".join(t.get("text", "") for t in r["content"]))
    if art == "openai":
        r = _post("https://api.openai.com/v1/chat/completions", {"model": modell or "gpt-4.1", "response_format": {"type": "json_object"},
                                                                  "messages": [{"role": "user", "content": prompt}]},
                  {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})
        return _json(r["choices"][0]["message"]["content"])
    if art == "gemini":
        r = _post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % (modell or "gemini-2.5-flash"),
                  {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"response_mime_type": "application/json"}},
                  {"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
        return _json(r["candidates"][0]["content"]["parts"][0]["text"])
    if art == "ollama":
        r = _post(os.environ["OLLAMA_URL"].rstrip("/") + "/api/generate",
                  {"model": modell or os.environ.get("OLLAMA_MODEL", "gemma3:12b"), "prompt": prompt, "format": "json", "stream": False}, {})
        return _json(r["response"])
    raise SystemExit("Unbekannte KI: %s (claude, openai, gemini, ollama)" % art)


def uebersetzen(c, texte, d, art, modell):
    """Fehlende Texte einer Sprache mit der KI übersetzen; nur, was die Prüfung besteht, wird übernommen."""
    glossar = "; ".join("%s = %s" % (k, d[k]) for k in GLOSSAR if d.get(k))
    neu, schlecht = {}, []
    pakete = [(texte[i:i + PAKET], False) for i in range(0, len(texte), PAKET)]
    while pakete:
        paket, wieder = pakete.pop(0)
        prompt = ("Translate these user-interface texts of “Fooodie”, a family meal-planning app for Home Assistant, from English into %s. "
                  "Friendly family tone, short words that fit on buttons. Keep emoji, punctuation, line breaks, leading/trailing spaces and "
                  "placeholders such as {0}, %%s, %%d exactly. Do not translate Fooodie, Home Assistant or product names.\n%s\n"
                  "Use these terms exactly as the app already does: %s.\n%sAnswer ONLY as a JSON object {\"English text\": \"translation\"} "
                  "with exactly the texts given.\nTexts:\n%s"
                  % (U.name(c), U.ANREDE, glossar or "-",
                     "These texts failed a check before (formal address, untranslated, placeholders, emoji) – translate carefully.\n" if wieder else "",
                     json.dumps(paket, ensure_ascii=False, indent=0)))
        try:
            antwort = ki_frage(art, modell, prompt)
        except Exception as e:  # noqa: BLE001
            print("  KI-Fehler: %s" % e)
            schlecht += paket
            continue
        nochmal = []
        for en in paket:
            t = antwort.get(en) if isinstance(antwort, dict) else None
            g = U.pruefe(c, en, t) if isinstance(t, str) else ["leer"]
            if g:
                nochmal.append(en)
            else:
                neu[en] = U._rand(en, t)
        if nochmal and not wieder:
            pakete.append((nochmal, True))
        elif nochmal:
            schlecht += nochmal
        print("  %s: %d von %d übersetzt" % (c, len(neu), len(texte)))
    return neu, schlecht


def nachtragen(args, neu_code=None):
    if not args.ki:
        raise SystemExit("Bitte --ki claude|openai|gemini|ollama angeben (oder „offen“ für Handarbeit).")
    q = quellen()
    codes = [neu_code] if neu_code else sprachen(args.sprache)
    for c in codes:
        p = os.path.join(SPRACHEN, c + ".json")
        d = lesen(p)
        fehlt = [t for t in q if t not in d]
        print("%s: %d fehlen" % (c, len(fehlt)))
        if fehlt:
            neu, schlecht = uebersetzen(c, fehlt, d, args.ki, args.modell)
            d.update(neu)
            for en in schlecht:
                print("  nicht übernommen (Prüfung): %s" % en[:80])
        if args.aufraeumen:
            for en in [t for t in d if t not in set(q)]:
                del d[en]
        schreiben(p, d)
    return 0


def offen(args):
    q = quellen()
    for c in sprachen(args.sprache):
        d = lesen(os.path.join(SPRACHEN, c + ".json"))
        fehlt = {t: "" for t in q if t not in d}
        if fehlt:
            schreiben(os.path.join(OFFEN, c + ".json"), fehlt)
            print("%s: %d Texte nach %s" % (c, len(fehlt), os.path.join(OFFEN, c + ".json")))
    return 0


def einspielen(args):
    rc = 0
    for n in sorted(os.listdir(OFFEN)) if os.path.isdir(OFFEN) else []:
        c = n[:-5]
        if not re.fullmatch(r"[a-z]{2,3}", c):
            continue
        neu = lesen(os.path.join(OFFEN, n))
        p = os.path.join(SPRACHEN, c + ".json")
        d = lesen(p)
        ok = 0
        for en, t in neu.items():
            g = U.pruefe(c, en, t)
            if g:
                print("  %s: %s  →  %s" % (",".join(g), en[:60], str(t)[:60]))
                rc = 1
            else:
                d[en] = U._rand(en, t)
                ok += 1
        schreiben(p, d)
        print("%s: %d eingetragen" % (c, ok))
    return rc


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("befehl", choices=["pruefen", "nachtragen", "offen", "einspielen", "neu"])
    a.add_argument("code", nargs="?")
    a.add_argument("--sprache")
    a.add_argument("--ki")
    a.add_argument("--modell")
    a.add_argument("--aufraeumen", action="store_true", default=False)
    args = a.parse_args()
    if args.befehl == "pruefen":
        return pruefen(args)
    if args.befehl == "nachtragen":
        return nachtragen(args)
    if args.befehl == "offen":
        return offen(args)
    if args.befehl == "einspielen":
        return einspielen(args)
    if not args.code or not U.gueltig(args.code):
        raise SystemExit("Sprachcode angeben, z. B.: neu pt --ki claude")
    return nachtragen(args, args.code)


if __name__ == "__main__":
    sys.exit(main())
