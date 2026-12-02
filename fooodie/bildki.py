"""KI-Bild per Klick für Rezepte ohne Foto (vor allem selbst geschriebene).

Wege (Einstellung ki_bilder):
- home_assistant: ai_task.generate_image über eine KI-Integration in HA, die Bilder kann (z. B. Google mit Abrechnung, OpenAI)
- pollinations:   kostenloser Dienst ohne Konto (image.pollinations.ai); bekommt nur die Bildbeschreibung (Gericht und
                  Hauptzutaten), kleines Wasserzeichen im Bild
- auto:           erst Home Assistant, klappt das nicht: Pollinations
- aus:            kein KI-Knopf
"""
import json
import os
import random
import re
import threading
import time
import urllib.error
import urllib.error
import urllib.parse
import urllib.request

import ha
from i18n import _

PRO_TAG = 40                  # höchstens so viele Bilder am Tag
_lock = threading.Lock()
_zaehler = {"tag": "", "n": 0}
_MENGE = re.compile(r"^[\d\s.,/½¼¾⅓⅔-]*(?:(?:g|kg|mg|ml|cl|dl|l|el|tl|msp|stk|stück|prise[n]?|dose[n]?|bund|pck|packung(?:en)?|"
                    r"becher|zehe[n]?|scheibe[n]?|handvoll|tasse[n]?|glas|gläser|würfel)\.?\s+)?", re.I)


class Fehler(Exception):
    pass


def weg():
    return os.environ.get("KI_BILDER", "auto")


def beschreibung(r):
    """Englische Bildbeschreibung (die Bild-KIs verstehen Englisch am besten); Zutaten ohne Mengen."""
    zut = []
    for z in r.get("zutaten") or []:
        if str(z).startswith("##"):
            continue
        x = _MENGE.sub("", str(z)).split(",")[0].split("(")[0].strip()
        if x and x.lower() not in ("salz", "pfeffer", "öl", "wasser", "salz und pfeffer"):
            zut.append(x)
    teile = ", made with " + ", ".join(zut[:8]) if zut else ""
    return ('Appetizing, realistic food photograph of the dish "%s"%s. Served on a plate on a home dining table, '
            "45 degree view, soft natural daylight, shallow depth of field. No text, no labels, no people, no hands."
            % (str(r.get("titel") or "")[:120], teile))


def _bild_entity():
    e = os.environ.get("KI_BILD_ENTITY", "").strip()
    if e:
        return e
    for st in ha._ruf("/states") or []:
        if st["entity_id"].startswith("ai_task.") and int((st.get("attributes") or {}).get("supported_features") or 0) & 4:
            return st["entity_id"]
    return None


def _ueber_ha(text):
    if not ha.verfuegbar():
        raise Fehler(_("Home Assistant not reachable"))
    e = _bild_entity()
    if not e:
        raise Fehler(_("Home Assistant has no AI that can create images"))
    try:
        r = ha._ruf("/services/ai_task/generate_image?return_response",
                    {"task_name": "fooodie_bild", "entity_id": e, "instructions": text}, timeout=180)
    except urllib.error.HTTPError as x:
        inhalt = x.read().decode(errors="replace")[:400]
        if "RESOURCE_EXHAUSTED" in inhalt or "429" in inhalt or "quota" in inhalt.lower():
            raise Fehler(_("Image AI in Home Assistant: quota used up (Google needs an account with billing for images)"))
        raise Fehler(_("Image AI in Home Assistant: %s") % (inhalt or x))
    antw = (r or {}).get("service_response") or {}
    url = antw.get("url")
    if not url:
        raise Fehler(_("Image AI in Home Assistant returned no image"))
    basis = ha.URL[:-4] if ha.URL.endswith("/api") else ha.URL
    req = urllib.request.Request(url if url.startswith("http") else basis + url, headers={"Authorization": "Bearer " + ha._token()})
    with urllib.request.urlopen(req, timeout=60) as x:
        return x.read(15 * 1024 * 1024)


def _pollinations(text):
    url = ("https://image.pollinations.ai/prompt/%s?width=1200&height=900&nologo=true&seed=%d"
           % (urllib.parse.quote(text, safe=""), random.randint(1, 10 ** 6)))
    req = urllib.request.Request(url, headers={"User-Agent": "Fooodie (Home Assistant App)"})
    try:
        with urllib.request.urlopen(req, timeout=120) as x:
            if not (x.headers.get("Content-Type") or "").startswith("image/"):
                raise Fehler(_("The image service returned no image"))
            return x.read(15 * 1024 * 1024)
    except urllib.error.URLError as x:
        raise Fehler(_("The free image service is not reachable right now (%s)") % getattr(x, "reason", x))


def _ueber_anbieter(text):
    import anbieter
    gruende = []
    for a in anbieter.liste():
        if a["art"] in ("openai", "gemini"):
            try:
                return anbieter.bild(a, text)
            except Exception as x:  # noqa: BLE001
                gruende.append("%s: %s" % (anbieter.ARTEN[a["art"]][0], x))
    raise Fehler("; ".join(gruende) or _("No AI provider that can create images (OpenAI or Google Gemini with a key)"))


def _eigener_server(text):
    """Eigener Bildserver im Heimnetz: Automatic1111/Forge/SD.Next, Fooocus-API oder OpenAI-kompatibel (LocalAI …)."""
    import base64
    url = os.environ.get("BILD_SERVER", "").strip().rstrip("/")
    if not url.startswith(("http://", "https://")):
        raise Fehler(_("No own image server set"))
    art = os.environ.get("BILD_SERVER_ART", "a1111")
    nein = "text, letters, watermark, people, hands, blurry"

    def post(pfad, daten):
        req = urllib.request.Request(url + pfad, json.dumps(daten).encode(), {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as x:
                return json.loads(x.read().decode())
        except urllib.error.HTTPError as x:
            raise Fehler(_("Own image server: %s") % ("HTTP %d" % x.code))
        except urllib.error.URLError as x:
            raise Fehler(_("Own image server not reachable (%s)") % getattr(x, "reason", x))
    if art == "fooocus":
        r = post("/v1/generation/text-to-image", {"prompt": text, "negative_prompt": nein, "aspect_ratios_selection": "1152*896",
                                                  "image_number": 1, "require_base64": True, "async_process": False})
        b = (r[0] if isinstance(r, list) and r else r or {}).get("base64")
    elif art == "openai":
        r = post("/images/generations", {"prompt": text, "size": "1024x768", "n": 1, "response_format": "b64_json"})
        b = ((r.get("data") or [{}])[0]).get("b64_json")
    else:
        r = post("/sdapi/v1/txt2img", {"prompt": text, "negative_prompt": nein, "width": 1024, "height": 768, "steps": 25})
        b = (r.get("images") or [None])[0]
    if not b:
        raise Fehler(_("Own image server returned no image"))
    return base64.b64decode(b.split(",")[-1])


def erzeugen(r):
    """-> (bytes, weg). Wirft Fehler mit verständlichem Text."""
    w = weg()
    if w == "aus":
        raise Fehler(_("AI images are switched off in the settings."))
    heute = time.strftime("%Y-%m-%d")
    with _lock:
        if _zaehler["tag"] != heute:
            _zaehler.update(tag=heute, n=0)
        if _zaehler["n"] >= PRO_TAG:
            raise Fehler(_("Enough AI images for today (%d). Try again tomorrow.") % PRO_TAG)
        _zaehler["n"] += 1
    text = beschreibung(r)
    gruende = []
    wege = {"auto": ["home_assistant", "anbieter", "eigener", "pollinations"], "home_assistant": ["home_assistant"],
            "anbieter": ["anbieter"], "eigener": ["eigener"], "pollinations": ["pollinations"]}.get(w, ["pollinations"])
    if w == "auto" and not os.environ.get("BILD_SERVER"):
        wege.remove("eigener")
    for name in wege:
        if name == "pollinations":
            break
        try:
            return {"home_assistant": _ueber_ha, "anbieter": _ueber_anbieter, "eigener": _eigener_server}[name](text), name
        except Exception as x:  # noqa: BLE001
            gruende.append(str(x))
    if "pollinations" not in wege:
        raise Fehler("; ".join(gruende))
    try:
        return _pollinations(text), "pollinations"
    except Exception as x:  # noqa: BLE001
        gruende.append(str(x))
    raise Fehler(_("No AI image possible: ") + "; ".join(gruende))


if __name__ == "__main__":         # Probe: python bildki.py "Titel"
    import sys
    print(json.dumps(beschreibung({"titel": sys.argv[1], "zutaten": ["500 g Kartoffeln", "2 EL Öl", "1 Zwiebel, gewürfelt"]})))
