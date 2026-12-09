# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Maintenance of the built-in languages (fooodie/languages/<code>.json).

  python tools/languages.py check                    report missing, extra and suspicious texts (exit code 1 on errors)
  python tools/languages.py backfill --ai claude     translate missing texts with an AI, check and add them
  python tools/languages.py pending                  export missing texts to tools/pending/<code>.json (to translate by hand)
  python tools/languages.py apply                    check and add the filled-in lists from tools/pending/
  python tools/languages.py new pt --ai claude       add a new language and translate it completely

The texts come from de.json (server) and FOOODIE_DE in card.js (UI) – exactly the texts the app knows.
AI keys only from the environment: ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY or OLLAMA_URL (+ OLLAMA_MODEL).
Options: --language es (only this one), --cleanup (remove extra texts), --model <name>.
"""
import argparse
import io
import importlib
import json
import os
import re
import sys
import tempfile
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "fooodie")
LANGUAGES = os.path.join(APP, "languages")
OPEN = os.path.join(ROOT, "tools", "pending")
os.environ.setdefault("FOOODIE_LANGUAGES", tempfile.mkdtemp())       # never write into /data
sys.path.insert(0, APP)
U = importlib.import_module("translation")   # the app's translation module, from fooodie/

PACKAGE = 40
GLOSSARY = ["Plan", "Recipe", "Recipes", "Shopping list", "Pantry", "Vote", "Suggestion", "Settings", "Ingredients", "Servings",
           "AI plan", "Dish", "Starter", "Side", "Dessert", "Activities", "Admin", "API key", "Import", "Preview"]


def read(p):
    try:
        with io.open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def write(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=0, sort_keys=True) + "\n")


def sources():
    """All English texts of the app: server (de.json) and UI (FOOODIE_DE in card.js)."""
    texts = set(read(os.path.join(APP, "de.json"))) | U.cards_texts(os.path.join(APP, "card.js"))
    return sorted(t for t in texts if t.strip())


def languages(only=None):
    codes = sorted(n[:-5] for n in os.listdir(LANGUAGES) if re.fullmatch(r"[a-z]{2,3}\.json", n))
    return [c for c in codes if not only or c == only]


def check(args):
    q = set(sources())
    error = 0
    print("%d texts in the app" % len(q))
    for c in languages(args.language):
        d = read(os.path.join(LANGUAGES, c + ".json"))
        missing, too_much = sorted(q - set(d)), sorted(set(d) - q)
        hard: list[tuple[str, list[str]]] = []
        soft: list[tuple[str, list[str]]] = []
        for en in sorted(q & set(d)):
            g = U.verify(c, en, d[en])
            (hard if set(g) & set(U.HARD) else soft if g else []).append((en, g)) if g else None
        print("\n%s (%s): %d missing, %d extra, %d errors, %d hints" % (c, U.name(c), len(missing), len(too_much), len(hard), len(soft)))
        for en in missing[:10]:
            print("  missing:    ", en[:90].replace("\n", "⏎"))
        for en in too_much[:10]:
            print("  extra:      ", en[:90].replace("\n", "⏎"))
        for en, g in hard + soft:
            print("  %-12s %s  →  %s" % (",".join(g) + ":", en[:60].replace("\n", "⏎"), d[en][:60].replace("\n", "⏎")))
        error += len(missing) + len(hard) + (len(too_much) if args.cleanup is False else 0)
    return 1 if error else 0


# ---------------------------------------------------------------- AI (only with a key from the environment)
def _post(url, data, header):
    req = urllib.request.Request(url, json.dumps(data).encode(), {"Content-Type": "application/json", **header})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode())


def _json(text):
    a, b = text.find("{"), text.rfind("}")
    return json.loads(text[a:b + 1])


def ai_question(kind, model, prompt):
    if kind == "claude":
        r = _post("https://api.anthropic.com/v1/messages", {"model": model or "claude-sonnet-5-5", "max_tokens": 16000,
                                                             "messages": [{"role": "user", "content": prompt}]},
                  {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"})
        return _json("".join(t.get("text", "") for t in r["content"]))
    if kind == "openai":
        r = _post("https://api.openai.com/v1/chat/completions", {"model": model or "gpt-4.1", "response_format": {"type": "json_object"},
                                                                  "messages": [{"role": "user", "content": prompt}]},
                  {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})
        return _json(r["choices"][0]["message"]["content"])
    if kind == "gemini":
        r = _post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % (model or "gemini-2.5-flash"),
                  {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"response_mime_type": "application/json"}},
                  {"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
        return _json(r["candidates"][0]["content"]["parts"][0]["text"])
    if kind == "ollama":
        r = _post(os.environ["OLLAMA_URL"].rstrip("/") + "/api/generate",
                  {"model": model or os.environ.get("OLLAMA_MODEL", "gemma3:12b"), "prompt": prompt, "format": "json", "stream": False}, {})
        return _json(r["response"])
    raise SystemExit("Unknown AI: %s (claude, openai, gemini, ollama)" % kind)


def translate(c, texts, d, kind, model):
    """Translate the missing texts of a language with the AI; only what passes the check is taken over."""
    glossary = "; ".join("%s = %s" % (k, d[k]) for k in GLOSSARY if d.get(k))
    new, bad = {}, []
    packages = [(texts[i:i + PACKAGE], False) for i in range(0, len(texts), PACKAGE)]
    while packages:
        package, again = packages.pop(0)
        prompt = ("Translate these user-interface texts of “Fooodie”, a family meal-planning app for Home Assistant, from English into %s. "
                  "Friendly family tone, short words that fit on buttons. Keep emoji, punctuation, line breaks, leading/trailing spaces and "
                  "placeholders such as {0}, %%s, %%d exactly. Do not translate Fooodie, Home Assistant or product names.\n%s\n"
                  "Use these terms exactly as the app already does: %s.\n%sAnswer ONLY as a JSON object {\"English text\": \"translation\"} "
                  "with exactly the texts given.\nTexts:\n%s"
                  % (U.name(c), U.SALUTATION, glossary or "-",
                     "These texts failed a check before (formal address, untranslated, placeholders, emoji) – translate carefully.\n" if again else "",
                     json.dumps(package, ensure_ascii=False, indent=0)))
        try:
            answer = ai_question(kind, model, prompt)
        except (OSError, ValueError, KeyError, IndexError, TypeError) as e:   # network, JSON, unexpected answer shape
            print("  AI error: %s" % e)
            bad += package
            continue
        retry = []
        for en in package:
            t = answer.get(en) if isinstance(answer, dict) else None
            g = U.verify(c, en, t) if isinstance(t, str) else ["empty"]
            if g:
                retry.append(en)
            else:
                new[en] = U.edge(en, t)
        if retry and not again:
            packages.append((retry, True))
        elif retry:
            bad += retry
        print("  %s: %d of %d translated" % (c, len(new), len(texts)))
    return new, bad


def backfill(args, new_code=None):
    if not args.ai:
        raise SystemExit("Please give --ai claude|openai|gemini|ollama (or use “pending” to translate by hand).")
    q = sources()
    codes = [new_code] if new_code else languages(args.language)
    for c in codes:
        p = os.path.join(LANGUAGES, c + ".json")
        d = read(p)
        missing = [t for t in q if t not in d]
        print("%s: %d missing" % (c, len(missing)))
        if missing:
            new, bad = translate(c, missing, d, args.ai, args.model)
            d.update(new)
            for en in bad:
                print("  not taken over (check): %s" % en[:80])
        if args.cleanup:
            for en in [t for t in d if t not in set(q)]:
                del d[en]
        write(p, d)
    return 0


def pending(args):
    q = sources()
    for c in languages(args.language):
        d = read(os.path.join(LANGUAGES, c + ".json"))
        missing = {t: "" for t in q if t not in d}
        if missing:
            write(os.path.join(OPEN, c + ".json"), missing)
            print("%s: %d texts to %s" % (c, len(missing), os.path.join(OPEN, c + ".json")))
    return 0


def apply(args):
    rc = 0
    for n in sorted(os.listdir(OPEN)) if os.path.isdir(OPEN) else []:
        c = n[:-5]
        if not re.fullmatch(r"[a-z]{2,3}", c):
            continue
        new = read(os.path.join(OPEN, n))
        p = os.path.join(LANGUAGES, c + ".json")
        d = read(p)
        ok = 0
        for en, t in new.items():
            g = U.verify(c, en, t)
            if g:
                print("  %s: %s  →  %s" % (",".join(g), en[:60], str(t)[:60]))
                rc = 1
            else:
                d[en] = U.edge(en, t)
                ok += 1
        write(p, d)
        print("%s: %d added" % (c, ok))
    return rc


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("command", choices=["check", "backfill", "pending", "apply", "new"])
    a.add_argument("code", nargs="?")
    a.add_argument("--language")
    a.add_argument("--ai")
    a.add_argument("--model")
    a.add_argument("--cleanup", action="store_true", default=False)
    args = a.parse_args()
    if args.command == "check":
        return check(args)
    if args.command == "backfill":
        return backfill(args)
    if args.command == "pending":
        return pending(args)
    if args.command == "apply":
        return apply(args)
    if not args.code or not U.valid(args.code):
        raise SystemExit("Give a language code, e.g.: new pt --ai claude")
    return backfill(args, args.code)


if __name__ == "__main__":
    sys.exit(main())
