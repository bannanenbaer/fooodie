"""AI providers as a list (Settings → AI): Ollama, Google Gemini, Anthropic Claude, OpenAI and any OpenAI-compatible service
(OpenRouter, LM Studio, LocalAI …). The order is the order in which they are asked. Keys stay in the app's own settings file
and never go back to the browser (only “stored”).
"""
import base64
import json
import time
import urllib.error
import urllib.request

ARTEN = {   # art: (name, needs url, needs key, default model, default url)
    "ollama": ("Ollama", True, False, "gemma3:4b", "http://192.168.1.10:11434"),
    "gemini": ("Google Gemini", False, True, "gemini-2.5-flash", ""),
    "claude": ("Anthropic Claude", False, True, "claude-haiku-5-5", ""),
    "openai": ("OpenAI", False, True, "gpt-4.1-mini", ""),
    "kompatibel": ("OpenAI-compatible (OpenRouter, LM Studio, LocalAI …)", True, False, "", "https://openrouter.ai/api/v1"),
}


def liste():
    """Gespeicherte Anbieter (mit Schlüsseln – nur für den Server)."""
    import einstellungen
    if "ki_anbieter" in einstellungen._werte:           # einmal gespeichert (auch leer): die Liste gilt
        roh = einstellungen._werte.get("ki_anbieter") or []
    else:
        roh = _aus_alten_feldern()
    return [a for a in roh if isinstance(a, dict) and a.get("art") in ARTEN]


def _aus_alten_feldern():
    """Bis 0.6: einzelne Felder (Ollama-Adresse, Gemini- und Claude-Schlüssel) -> Liste."""
    import einstellungen
    w = einstellungen._werte
    erg = []
    if w.get("ollama_url"):
        erg.append({"id": "a1", "art": "ollama", "url": w["ollama_url"], "modell": w.get("ollama_modell") or "gemma3:4b"})
    if w.get("gemini_key"):
        erg.append({"id": "a2", "art": "gemini", "schluessel": w["gemini_key"], "modell": "gemini-2.5-flash"})
    if w.get("claude_key"):
        erg.append({"id": "a3", "art": "claude", "schluessel": w["claude_key"], "modell": "claude-haiku-5-5"})
    return erg


def fuer_browser(roh=None):
    """Ohne Schlüssel: nur, ob einer hinterlegt ist."""
    return [{k: v for k, v in dict(a, gesetzt=bool(a.get("schluessel"))).items() if k != "schluessel"} for a in (roh if roh is not None else liste())]


def zusammenfuehren(neu, alt):
    """Liste aus dem Browser prüfen; leerer Schlüssel = bisherigen behalten."""
    if not isinstance(neu, list) or len(neu) > 10:
        raise ValueError("At most 10 AI providers.")
    alt_ids = {a.get("id"): a for a in alt}
    erg = []
    for i, a in enumerate(neu):
        if not isinstance(a, dict) or a.get("art") not in ARTEN:
            raise ValueError("Unknown AI provider.")
        art = a["art"]
        x = {"id": str(a.get("id") or "a%d%d" % (int(time.time()) % 100000, i))[:20], "art": art,
             "modell": str(a.get("modell") or "").strip()[:100] or ARTEN[art][3],
             "url": str(a.get("url") or "").strip().rstrip("/")[:300]}
        if ARTEN[art][1] and not x["url"].startswith(("http://", "https://")):
            raise ValueError("%s: please enter an address starting with http:// or https://" % ARTEN[art][0])
        schluessel = str(a.get("schluessel") or "").strip()[:500]
        x["schluessel"] = schluessel or (alt_ids.get(x["id"]) or {}).get("schluessel") or ""
        if ARTEN[art][2] and not x["schluessel"]:
            raise ValueError("%s: an API key is needed." % ARTEN[art][0])
        if art == "kompatibel" and not x["modell"]:
            raise ValueError("%s: please enter the model name." % ARTEN[art][0])
        erg.append(x)
    return erg


def _post(url, daten, kopf=None, timeout=180):
    req = urllib.request.Request(url, json.dumps(daten).encode(), {"Content-Type": "application/json", **(kopf or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError("HTTP %d %s" % (e.code, e.read().decode(errors="replace")[:200]))


def _json_aus(text):
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{"):] if "{" in text else text
    a, b = text.find("{"), text.rfind("}")
    if a >= 0 and b > a:
        text = text[a:b + 1]
    return json.loads(text)


def frage(a, prompt, bilder=None, timeout=300):
    """Einen Anbieter fragen; Antwort als JSON-Objekt. bilder: JPEG/PNG als base64 (für Fotos von Rezepten)."""
    art, modell = a["art"], a.get("modell") or ARTEN[a["art"]][3]
    if art == "ollama":
        import ki
        daten = {"model": modell, "prompt": prompt, "format": "json", "stream": False, "options": {"temperature": 0.1, "num_ctx": 8192}}
        if bilder:
            daten["images"] = bilder
        with ki._Sperre():
            r = _post(a["url"] + "/api/generate", daten, timeout=timeout)
        return _json_aus(r.get("response"))
    if art == "gemini":
        teile = [{"text": prompt}] + [{"inline_data": {"mime_type": "image/jpeg", "data": b}} for b in (bilder or [])]
        r = _post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % modell,
                  {"contents": [{"parts": teile}], "generationConfig": {"response_mime_type": "application/json", "temperature": 0.1}},
                  {"x-goog-api-key": a["schluessel"]}, timeout=timeout)
        return _json_aus(r["candidates"][0]["content"]["parts"][0]["text"])
    if art == "claude":
        inhalt = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b}} for b in (bilder or [])]
        inhalt.append({"type": "text", "text": prompt + "\n\nAnswer with the JSON object only."})
        r = _post("https://api.anthropic.com/v1/messages", {"model": modell, "max_tokens": 8000, "messages": [{"role": "user", "content": inhalt}]},
                  {"x-api-key": a["schluessel"], "anthropic-version": "2023-06-01"}, timeout=timeout)
        return _json_aus("".join(t.get("text", "") for t in r.get("content") or []))
    # OpenAI und kompatible Dienste (Chat Completions)
    basis = "https://api.openai.com/v1" if art == "openai" else a["url"]
    inhalt = [{"type": "text", "text": prompt}] + [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}} for b in (bilder or [])]
    daten = {"model": modell, "messages": [{"role": "user", "content": inhalt if bilder else prompt}], "temperature": 0.1}
    if art == "openai":
        daten["response_format"] = {"type": "json_object"}
    kopf = {"Authorization": "Bearer " + a["schluessel"]} if a.get("schluessel") else {}
    r = _post(basis + "/chat/completions", daten, kopf, timeout=timeout)
    return _json_aus(r["choices"][0]["message"]["content"])


def bild(a, text):
    """Bild erzeugen mit einem Anbieter, der das kann (OpenAI, Gemini). -> bytes"""
    if a["art"] == "openai":
        r = _post("https://api.openai.com/v1/images/generations",
                  {"model": "gpt-image-1", "prompt": text, "size": "1536x1024", "n": 1},
                  {"Authorization": "Bearer " + a["schluessel"]}, timeout=240)
        return base64.b64decode(r["data"][0]["b64_json"])
    if a["art"] == "gemini":
        r = _post("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent",
                  {"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseModalities": ["IMAGE"]}},
                  {"x-goog-api-key": a["schluessel"]}, timeout=240)
        for t in r["candidates"][0]["content"]["parts"]:
            if "inlineData" in t or "inline_data" in t:
                return base64.b64decode((t.get("inlineData") or t.get("inline_data"))["data"])
        raise RuntimeError("Gemini returned no image")
    raise RuntimeError("%s cannot create images" % ARTEN[a["art"]][0])


def modelle(url):
    """Modelle eines Ollama-Servers (für die Auswahl). Nur die Adresse, die ein Admin eingetragen hat."""
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/api/tags", timeout=5) as r:
            return [m["name"] for m in json.loads(r.read()).get("models") or []]
    except Exception:  # noqa: BLE001
        return []
