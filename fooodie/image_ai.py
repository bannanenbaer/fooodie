# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""AI picture on request for recipes without a photo (mainly those written by hand).

Ways (setting ai_images):
- home_assistant: ai_task.generate_image via an AI integration in HA that can create images (e.g. Google with billing, OpenAI)
- pollinations:   free service without an account (image.pollinations.ai); only gets the picture description (dish and
                  main ingredients), small watermark in the picture
- auto:           Home Assistant first, if that does not work: Pollinations
- off:            no AI button
"""
import http.client
import json
import random
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import TypedDict

import ha
from i18n import _
import runtime

PRO_DAY = 40                  # at most this many pictures per day
_lock = threading.Lock()


class _Counter(TypedDict):
    day: str
    n: int


_counter: _Counter = {"day": "", "n": 0}
_AMOUNT = re.compile(r"^[\d\s.,/½¼¾⅓⅔-]*(?:(?:g|kg|mg|ml|cl|dl|l|el|tl|msp|stk|stück|prise[n]?|dose[n]?|bund|pck|package(?:en)?|"
                    r"becher|zehe[n]?|scheibe[n]?|handvoll|tasse[n]?|glas|gläser|würfel)\.?\s+)?", re.I)


class Error(Exception):
    pass


def away():
    """Where AI images come from: the app's environment, else the setting (off on a new install since 0.9.3.3)."""
    import settings
    return runtime.get("AI_IMAGES") or settings.value("ai_images")


def description(r):
    """English picture description (the image AIs understand English best); ingredients without amounts."""
    ingr = []
    for z in r.get("ingredients") or []:
        if str(z).startswith("##"):
            continue
        x = _AMOUNT.sub("", str(z)).split(",")[0].split("(")[0].strip()
        if x and x.lower() not in ("salz", "pfeffer", "öl", "wasser", "salz und pfeffer"):
            ingr.append(x)
    parts = ", made with " + ", ".join(ingr[:8]) if ingr else ""
    return ('Appetizing, realistic food photograph of the dish "%s"%s. Served on a plate on a home dining table, '
            "45 degree view, soft natural daylight, shallow depth of field. No text, no labels, no people, no hands."
            % (str(r.get("title") or "")[:120], parts))


def _image_entity():
    e = runtime.get("AI_IMAGE_ENTITY", "").strip()
    if e:
        return e
    for st in ha.call("/states") or []:
        if st["entity_id"].startswith("ai_task.") and int((st.get("attributes") or {}).get("supported_features") or 0) & 4:
            return st["entity_id"]
    return None


def _about_ha(text):
    if not ha.available():
        raise Error(_("Home Assistant not reachable"))
    e = _image_entity()
    if not e:
        raise Error(_("Home Assistant has no AI that can create images"))
    try:
        r = ha.call("/services/ai_task/generate_image?return_response",
                    {"task_name": "fooodie_image", "entity_id": e, "instructions": text}, timeout=180)
    except urllib.error.HTTPError as x:
        content = x.read().decode(errors="replace")[:400]
        if "RESOURCE_EXHAUSTED" in content or "429" in content or "quota" in content.lower():
            raise Error(_("Image AI in Home Assistant: quota used up (Google needs an account with billing for images)")) from x
        raise Error(_("Image AI in Home Assistant: %s") % (content or x)) from x
    ans = (r or {}).get("service_response") or {}
    url = ans.get("url")
    if not url:
        raise Error(_("Image AI in Home Assistant returned no image"))
    base = ha.URL[:-4] if ha.URL.endswith("/api") else ha.URL
    req = urllib.request.Request(url if url.startswith("http") else base + url, headers={"Authorization": "Bearer " + ha.token()})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read(15 * 1024 * 1024)


def _pollinations(text):
    url = ("https://image.pollinations.ai/prompt/%s?width=1200&height=900&nologo=true&seed=%d"
           % (urllib.parse.quote(text, safe=""), random.randint(1, 10 ** 6)))
    import net
    try:      # through the network guard: a redirect never leads into the local network (F22)
        data, kind, _end = net.fetch(url, {"User-Agent": "Fooodie (Home Assistant App)"}, timeout=120, max_bytes=15 * 1024 * 1024)
    except (urllib.error.URLError, OSError, ValueError) as x:
        raise Error(_("The free image service is not reachable right now (%s)") % getattr(x, "reason", x)) from x
    if not kind.startswith("image/"):
        raise Error(_("The image service returned no image"))
    return data


def _about_providers(text):
    import providers
    reasons = []
    for a in providers.items():
        if a["kind"] in ("openai", "gemini"):
            try:
                return providers.image(a, text)
            except providers.ERRORS as x:
                reasons.append("%s: %s" % (providers.KINDS[a["kind"]][0], x))
    raise Error("; ".join(reasons) or _("No AI provider that can create images (OpenAI or Google Gemini with a key)"))


def _own_server(text):
    """Own image server in the home network: Automatic1111/Forge/SD.Next, Fooocus API or OpenAI-compatible (LocalAI …)."""
    import base64
    url = runtime.get("IMAGE_SERVER", "").strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
        raise Error(_("No own image server set"))
    kind = runtime.get("IMAGE_SERVER_KIND", "a1111")
    no = "text, letters, watermark, people, hands, blurry"

    def post(path, data):
        req = urllib.request.Request(url + path, json.dumps(data).encode(), {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as x:
                return json.loads(x.read().decode())
        except urllib.error.HTTPError as x:
            raise Error(_("Own image server: %s") % ("HTTP %d" % x.code)) from x
        except urllib.error.URLError as x:
            raise Error(_("Own image server not reachable (%s)") % getattr(x, "reason", x)) from x
    if kind == "fooocus":
        r = post("/v1/generation/text-to-image", {"prompt": text, "negative_prompt": no, "aspect_ratios_selection": "1152*896",
                                                  "image_number": 1, "require_base64": True, "async_process": False})
        b = (r[0] if isinstance(r, list) and r else r or {}).get("base64")
    elif kind == "openai":
        r = post("/images/generations", {"prompt": text, "size": "1024x768", "n": 1, "response_format": "b64_json"})
        b = ((r.get("data") or [{}])[0]).get("b64_json")
    else:
        r = post("/sdapi/v1/txt2img", {"prompt": text, "negative_prompt": no, "width": 1024, "height": 768, "steps": 25})
        b = (r.get("images") or [None])[0]
    if not b:
        raise Error(_("Own image server returned no image"))
    return base64.b64decode(b.split(",")[-1])


def generate(r):
    """-> (bytes, way). Raises errors with an understandable text."""
    w = away()
    if w == "off":
        raise Error(_("AI images are switched off in the settings."))
    today = time.strftime("%Y-%m-%d")
    with _lock:
        if _counter["day"] != today:
            _counter.update({"day": today, "n": 0})
        if _counter["n"] >= PRO_DAY:
            raise Error(_("Enough AI images for today (%d). Try again tomorrow.") % PRO_DAY)
        _counter["n"] += 1
    import providers
    text = description(r)
    reasons = []
    ways = {"auto": ["home_assistant", "providers", "custom", "pollinations"], "home_assistant": ["home_assistant"],
            "providers": ["providers"], "custom": ["custom"], "pollinations": ["pollinations"]}.get(w, ["pollinations"])
    if w == "auto" and not runtime.get("IMAGE_SERVER"):
        ways.remove("custom")
    for name in ways:
        if name == "pollinations":
            break
        try:
            return {"home_assistant": _about_ha, "providers": _about_providers, "custom": _own_server}[name](text), name
        except (Error, *providers.ERRORS, *ha.ERRORS) as x:
            reasons.append(str(x))
    if "pollinations" not in ways:
        raise Error("; ".join(reasons))
    try:
        return _pollinations(text), "pollinations"
    except (Error, OSError, http.client.HTTPException) as x:
        reasons.append(str(x))
    raise Error(_("No AI image possible: ") + "; ".join(reasons))


if __name__ == "__main__":         # try it: python image_ai.py "Title"
    import sys
    print(json.dumps(description({"title": sys.argv[1], "ingredients": ["500 g Kartoffeln", "2 EL Öl", "1 Zwiebel, gewürfelt"]})))
