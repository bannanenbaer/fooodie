# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""AI providers as a list (Settings → AI): Ollama, Google Gemini, Anthropic Claude, OpenAI and any OpenAI-compatible service
(OpenRouter, LM Studio, LocalAI …). The order is the order in which they are asked. Keys stay in the app's own settings file
and never go back to the browser (only “stored”).
"""
import base64
import http.client
import ipaddress
import json
import time
import urllib.error
import urllib.parse
import urllib.request

KINDS = {   # art: (name, needs url, needs key, default model, default url)
    "ollama": ("Ollama", True, False, "gemma3:4b", "http://ollama.local:11434"),
    "gemini": ("Google Gemini", False, True, "gemini-2.5-flash", ""),
    "claude": ("Anthropic Claude", False, True, "claude-haiku-5-5", ""),
    "openai": ("OpenAI", False, True, "gpt-4.1-mini", ""),
    "compatible": ("OpenAI-compatible (OpenRouter, LM Studio, LocalAI …)", True, False, "", "https://openrouter.ai/api/v1"),
}

# What asking a provider can raise: network and HTTP errors (_post turns HTTP error codes into RuntimeError), an answer
# that is no JSON, or JSON of an unexpected shape (r["candidates"][0] …).
ERRORS = (OSError, http.client.HTTPException, RuntimeError, ValueError, KeyError, IndexError, TypeError, AttributeError)


def items():
    """Stored providers (with keys – for the server only)."""
    import settings
    if "ai_providers" in settings.current:           # saved once (even empty): the list applies
        raw = settings.current.get("ai_providers") or []
    else:
        raw = _off_old_fields()
    return [a for a in raw if isinstance(a, dict) and a.get("kind") in KINDS]


def _off_old_fields():
    """Up to 0.6: single fields (Ollama address, Gemini and Claude keys) -> list."""
    import settings
    w = settings.current
    res = []
    if w.get("ollama_url"):
        res.append({"id": "a1", "kind": "ollama", "url": w["ollama_url"], "model": w.get("ollama_model") or "gemma3:4b"})
    if w.get("gemini_key"):
        res.append({"id": "a2", "kind": "gemini", "key": w["gemini_key"], "model": "gemini-2.5-flash"})
    if w.get("claude_key"):
        res.append({"id": "a3", "kind": "claude", "key": w["claude_key"], "model": "claude-haiku-5-5"})
    return res


def for_browser(raw=None):
    """Without keys: only whether one is stored."""
    return [{k: v for k, v in dict(a, is_set=bool(a.get("key"))).items() if k != "key"} for a in (raw if raw is not None else items())]


def _origin(url):
    """The server an address points to (scheme, host, port): a stored key belongs to exactly this one."""
    try:
        p = urllib.parse.urlsplit(url or "")
        port = p.port
    except ValueError:                  # “http://host:abc” names no server: only the same text again is the same
        return url
    host = p.hostname
    try:                                # “[::1]” and “[0:0:0:0:0:0:0:1]” are one address
        host = str(ipaddress.ip_address(host or ""))
    except ValueError:
        pass                            # a name
    return p.scheme.lower(), host, port or {"http": 80, "https": 443}.get(p.scheme.lower())


def merge(new, old):
    """Check the list from the browser; an empty key = keep the previous one."""
    if not isinstance(new, list) or len(new) > 10:
        raise ValueError("At most 10 AI providers.")
    old_ids = {a.get("id"): a for a in old}
    res = []
    for i, a in enumerate(new):
        if not isinstance(a, dict) or a.get("kind") not in KINDS:
            raise ValueError("Unknown AI provider.")
        kind = a["kind"]
        x = {"id": str(a.get("id") or "a%d%d" % (int(time.time()) % 100000, i))[:20], "kind": kind,
             "model": str(a.get("model") or "").strip()[:100] or KINDS[kind][3],
             "url": str(a.get("url") or "").strip().rstrip("/")[:300]}
        if KINDS[kind][1] and not x["url"].startswith(("http://", "https://")):
            raise ValueError("%s: please enter an address starting with http:// or https://" % KINDS[kind][0])
        key = str(a.get("key") or "").strip()[:500]
        before = old_ids.get(x["id"]) or {}
        # the stored key only for the same service: another kind or another server never gets it (review) – and not when
        # the browser says there is none any more (what the settings show is what applies)
        same = a.get("is_set") is not False and before.get("kind") == kind and (not KINDS[kind][1] or _origin(before.get("url")) == _origin(x["url"]))
        x["key"] = key or (before.get("key") if same else "") or ""
        if KINDS[kind][2] and not x["key"]:
            raise ValueError("%s: an API key is needed." % KINDS[kind][0])
        if kind == "compatible" and not x["model"]:
            raise ValueError("%s: please enter the model name." % KINDS[kind][0])
        res.append(x)
    return res


def _post(url, data, header=None, timeout=180):
    req = urllib.request.Request(url, json.dumps(data).encode(), {"Content-Type": "application/json", **(header or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError("HTTP %d %s" % (e.code, e.read().decode(errors="replace")[:200])) from e


def _json_off(text):
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("{"):] if "{" in text else text
    a, b = text.find("{"), text.rfind("}")
    if a >= 0 and b > a:
        text = text[a:b + 1]
    return json.loads(text)


def question(a, prompt, images=None, timeout=300):
    """Ask one provider; answer as a JSON object. images: JPEG/PNG as base64 (for photos of recipes)."""
    kind, model = a["kind"], a.get("model") or KINDS[a["kind"]][3]
    if kind == "ollama":
        import ai
        data = {"model": model, "prompt": prompt, "format": "json", "stream": False, "options": {"temperature": 0.1, "num_ctx": 8192}}
        if images:
            data["images"] = images
        with ai.BusyLock():
            r = _post(a["url"] + "/api/generate", data, timeout=timeout)
        return _json_off(r.get("response"))
    if kind == "gemini":
        parts = [{"text": prompt}] + [{"inline_data": {"mime_type": "image/jpeg", "data": b}} for b in (images or [])]
        r = _post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model,
                  {"contents": [{"parts": parts}], "generationConfig": {"response_mime_type": "application/json", "temperature": 0.1}},
                  {"x-goog-api-key": a["key"]}, timeout=timeout)
        return _json_off(r["candidates"][0]["content"]["parts"][0]["text"])
    if kind == "claude":
        content = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b}} for b in (images or [])]
        content.append({"type": "text", "text": prompt + "\n\nAnswer with the JSON object only."})
        r = _post("https://api.anthropic.com/v1/messages", {"model": model, "max_tokens": 8000, "messages": [{"role": "user", "content": content}]},
                  {"x-api-key": a["key"], "anthropic-version": "2023-06-01"}, timeout=timeout)
        return _json_off("".join(t.get("text", "") for t in r.get("content") or []))
    # OpenAI and compatible services (Chat Completions)
    base = "https://api.openai.com/v1" if kind == "openai" else a["url"]
    content = [{"type": "text", "text": prompt}] + [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b}} for b in (images or [])]
    data = {"model": model, "messages": [{"role": "user", "content": content if images else prompt}], "temperature": 0.1}
    if kind == "openai":
        data["response_format"] = {"type": "json_object"}
    header = {"Authorization": "Bearer " + a["key"]} if a.get("key") else {}
    r = _post(base + "/chat/completions", data, header, timeout=timeout)
    return _json_off(r["choices"][0]["message"]["content"])


def image(a, text):
    """Generate an image with a provider that can do it (OpenAI, Gemini). -> bytes"""
    if a["kind"] == "openai":
        r = _post("https://api.openai.com/v1/images/generations",
                  {"model": "gpt-image-1", "prompt": text, "size": "1536x1024", "n": 1},
                  {"Authorization": "Bearer " + a["key"]}, timeout=240)
        return base64.b64decode(r["data"][0]["b64_json"])
    if a["kind"] == "gemini":
        r = _post("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent",
                  {"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseModalities": ["IMAGE"]}},
                  {"x-goog-api-key": a["key"]}, timeout=240)
        for t in r["candidates"][0]["content"]["parts"]:
            if "inlineData" in t or "inline_data" in t:
                return base64.b64decode((t.get("inlineData") or t.get("inline_data"))["data"])
        raise RuntimeError("Gemini returned no image")
    raise RuntimeError("%s cannot create images" % KINDS[a["kind"]][0])


def models(url):
    """Models of an Ollama server (for the choice). Only the address an admin entered."""
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/api/tags", timeout=5) as r:
            return [m["name"] for m in json.loads(r.read()).get("models") or []]
    except ERRORS:
        return []
