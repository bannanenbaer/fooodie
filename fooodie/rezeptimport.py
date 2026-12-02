"""Rezept-Import: Seite mit Chromium laden (oder eingefügten Text nehmen), schema.org-Recipe auslesen, sonst KI, Bild lokal speichern."""
import netz
import html
import io
import json
import os
import re
import threading
import time
import urllib.parse

import ki
from i18n import _

BILDER = os.environ.get("ESSEN_BILDER", "/data/bilder")

try:      # riesige Bilder (Dekompressionsbombe) nicht entpacken
    from PIL import Image as _Image
    _Image.MAX_IMAGE_PIXELS = 30_000_000          # über 60 MP bricht PIL ab
except ImportError:
    pass


# ---------------------------------------------------------------- Bilder notfalls aufs NAS (Einstellung nas_ordner)
def nas_bilder():
    """Bilder-Ordner auf dem NAS oder None (nicht eingestellt bzw. Freigabe gerade nicht da)."""
    n = (os.environ.get("ESSEN_NAS") or "").strip()
    return os.path.join(n, "bilder") if n and os.path.isdir(n) else None


def frei_mb(pfad):
    try:
        st = os.statvfs(pfad)
        return st.f_bavail * st.f_frsize // (1024 * 1024)
    except (AttributeError, OSError):          # Windows (Tests) oder Ordner fehlt
        return 10 ** 9


def nas_noetig():
    modus = os.environ.get("ESSEN_NAS_MODUS", "wenn_voll")
    if not nas_bilder() or modus == "nie":
        return False
    return modus == "immer" or frei_mb(os.path.dirname(BILDER) or "/") < int(os.environ.get("ESSEN_NAS_AB_MB") or 1024)


def schreib_ordner():
    d = nas_bilder() if nas_noetig() else BILDER
    os.makedirs(d, exist_ok=True)
    return d


def bild_finden(name):
    """Bilddatei suchen – erst auf der VM, dann auf dem NAS. Gibt es sie nirgends: Pfad auf der VM."""
    for d in (BILDER, nas_bilder()):
        if d and os.path.exists(os.path.join(d, name)):
            return os.path.join(d, name)
    return os.path.join(BILDER, name)


def _speichern(im, name, **kw):
    """Bild ablegen und eine ältere Fassung am anderen Ort entfernen (sonst würde die alte zuerst gefunden)."""
    ziel = schreib_ordner()
    im.save(os.path.join(ziel, name), "JPEG", **kw)
    for d in (BILDER, nas_bilder()):
        if d and d != ziel and os.path.exists(os.path.join(d, name)):
            try:
                os.remove(os.path.join(d, name))
            except OSError:
                pass
BROWSER = threading.Lock()      # Import und Nachholen der Schrittbilder nie gleichzeitig mit Chromium


def _text(x):
    if x is None:
        return ""
    if isinstance(x, (int, float)):
        return str(x)
    if isinstance(x, dict):
        return _text(x.get("text") or x.get("name") or "")
    if isinstance(x, list):
        return " ".join(_text(y) for y in x)
    t = re.sub(r"<[^>]+>", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(x))))     # auch &lt;img&gt; nach dem Entschlüsseln
    return re.sub(r"\s+", " ", t).strip()


def _suche_recipe(o):
    if isinstance(o, list):
        for x in o:
            r = _suche_recipe(x)
            if r:
                return r
    elif isinstance(o, dict):
        typ = o.get("@type")
        typen = typ if isinstance(typ, list) else [typ]
        if "Recipe" in typen:
            return o
        for k in ("@graph", "mainEntity", "itemListElement"):
            if k in o:
                r = _suche_recipe(o[k])
                if r:
                    return r
    return None


def _schritt_paare(x):
    """recipeInstructions -> [(Schritt-Text, Bild-URL oder None)]"""
    if not x:
        return []
    if isinstance(x, str):
        teile = [t.strip() for t in re.split(r"\n+|(?<=\.)\s+(?=\d+\.\s)", _text_mit_umbruch(x)) if t.strip()]
        return [(re.sub(r"^\d+[.)]\s*", "", t), None) for t in teile]
    if isinstance(x, dict):
        if x.get("itemListElement"):
            return _schritt_paare(x["itemListElement"])
        t = _text(x.get("text") or x.get("name"))
        return [(t, _bild_url(x.get("image")))] if t else []
    erg = []
    for y in x:
        erg += _schritt_paare(y)
    return erg


def _schritte(x):
    return [t for t, _ in _schritt_paare(x)]


def _text_mit_umbruch(s):
    s = re.sub(r"<\s*(br|/p|/li)\s*/?>", "\n", str(s), flags=re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", s))


def _bild_url(x):
    if not x:
        return None
    if isinstance(x, str):
        return x
    if isinstance(x, list):
        return _bild_url(x[0]) if x else None
    if isinstance(x, dict):
        return x.get("url") or x.get("contentUrl")
    return None


def _minuten(iso):
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?", str(iso or ""))
    if not m or not any(m.groups()):
        return None
    d, h, mi = (int(g or 0) for g in m.groups())
    return d * 1440 + h * 60 + mi or None


def _portionen(x):
    if isinstance(x, list):
        x = next((y for y in x if re.search(r"\d", str(y))), x[0] if x else None)
    m = re.search(r"\d+", str(x or ""))
    return int(m.group()) if m else None


def aus_jsonld(bloecke):
    """bloecke: Liste der Texte aus <script type="application/ld+json">. -> dict oder None."""
    for b in bloecke:
        try:
            o = json.loads(b, strict=False)
        except ValueError:
            continue
        r = _suche_recipe(o)
        if r:
            zut = r.get("recipeIngredient") or r.get("ingredients") or []
            if isinstance(zut, str):
                zut = [z for z in re.split(r"\n|,\s(?=\d)", zut) if z.strip()]
            return {
                "titel": _text(r.get("name")),
                "zutaten": [_text(z) for z in zut if _text(z)],
                "schritte": [s for s, _ in _schritt_paare(r.get("recipeInstructions")) if s],
                "schritt_bild_urls": [b for s, b in _schritt_paare(r.get("recipeInstructions")) if s],
                "portionen": _portionen(r.get("recipeYield")),
                "minuten": _minuten(r.get("totalTime")) or _minuten(r.get("cookTime")),
                "bild_url": _bild_url(r.get("image")),
                "url": r.get("url") if isinstance(r.get("url"), str) else None,
            }
    return None


# Schritte, die direkt aus einer Seite gelesen wurden (ohne Rezeptdaten), enthalten oft Werbung, FAQ, Links zu anderen Rezepten
# und den Shop-Fußbereich („Bestellwert“, „Versand“ …). Die echten Schritte stehen vorne.
_STOPP = re.compile(r"offene fragen|bestellwert|warenkorb|kostenlose[nr]? versand|zurück ?senden|recycelten|newsletter|cookie|"
                    r"^fazit|^❓|^faq|alles was du brauchst|wusstest du|wie kann man|^häufige fragen|^das könnte dich", re.I)
_ERZAEHLT = re.compile(r"ursprünglich|stammt|einfachheit|geschmackserlebnis|nächste[ns]? level|unglaublich lecker|perfekte[n]? einstieg|"
                       r"wer also lust|liebhaber|ideal für (?:jede|alle)|ein echter klassiker|beliebten klassiker", re.I)


def schritte_bereinigen(schritte):
    """Werbung, FAQ, Links und Shop-Text aus aus der Seite gelesenen Schritten entfernen."""
    zahl = {}
    for x in schritte:
        zahl[x] = zahl.get(x, 0) + 1
    erg = []
    for x in schritte:
        t = re.sub(r"^\s*(schritt|step)\s*\d+\s*[:.)-]\s*", "", x, flags=re.I).strip()
        if _STOPP.search(t):
            break                                  # ab hier kommt nur noch Seitenrest
        if zahl[x] > 1 or not t:
            continue                               # mehrfach = Linkliste („Cremige Tomaten Pasta …“ ×7)
        if len(erg) >= 2 and len(t) > 150 and _ERZAEHLT.search(t):
            break                                  # nach den Schritten: Werbe-/Erzähltext über das Gericht
        erg.append(t)
    return erg



def vollstaendig(r):
    return bool(r and r.get("titel") and len(r.get("zutaten") or []) >= 2 and r.get("schritte"))


KI_PROMPT = 'Below is text from a web page, from a PDF or from text recognition of a photo of a cookbook page\n(in which case it may contain recognition errors). Check whether it contains a recipe.\nAnswer ONLY with JSON in this form:\n{"rezept_gefunden": true or false, "titel": "", "portionen": null, "zutaten": [], "schritte": []}\nRules:\n- If the text contains no recipe (e.g. error page, blocking page, home page), then "rezept_gefunden": false and everything else empty.\n- Only take what is in the text. Invent nothing, add nothing. You may fix obvious recognition errors (e.g. "0nion").\n- Ingredients with quantity and unit as in the text, one ingredient per entry. Steps complete, in order, without numbers.\n- Keep the language of the recipe (do not translate).\n\nText:\n'

SPERRE = ("nur einen moment", "access denied", "just a moment", "attention required", "kein roboter",
          "are you a robot", "zugriff verweigert", "request blocked", "captcha")


class Gesperrt(RuntimeError):
    pass


def plausibel(r, quelltext):
    """Stehen die Zutaten wirklich im Text? Schützt vor erfundenen KI-Rezepten."""
    import zutaten
    text = quelltext.lower()
    treffer = 0
    liste = [z for z in r.get("zutaten") or [] if not zutaten.ist_ueberschrift(z)]
    for z in liste:
        teile = zutaten.zerlege(z)
        namen = [t["name"] for t in teile] + [w for w in re.findall(r"[a-zäöüß]{4,}", z.lower())]
        if any(n and n.split(" ")[-1][:6] in text for n in namen):
            treffer += 1
    n = len(liste)
    return n >= 2 and treffer >= max(2, 0.7 * n)


# Fortschritt des laufenden Imports (setzt essen.py pro Auftrag; der Import-Arbeiter läuft allein)
melde = lambda prozent, text: None  # noqa: E731


def aus_text_mit_ki(text, titel=None):
    melde(55, _('AI is reading the recipe …'))
    t = text
    i = t.lower().find("zutaten")
    if i > 1500:
        t = t[i - 1500:]
    t = t[:9000]
    erg, quelle = ki.frage_json(KI_PROMPT + t)
    if not erg.get("rezept_gefunden"):
        raise RuntimeError(_('There is no recipe in the text.'))
    r = {"titel": _text(erg.get("titel")) or titel or "", "zutaten": [_text(z) for z in erg.get("zutaten") or [] if _text(z)],
         "schritte": [_text(s) for s in erg.get("schritte") or [] if _text(s)], "portionen": _portionen(erg.get("portionen"))}
    if not plausibel(r, t):
        raise RuntimeError(_('The AI answer does not match the text (ingredients are not in it) – discarded.'))
    r["ki"] = quelle
    return r


# Seiten ohne Rezept-Daten (z. B. BR „Wir in Bayern“): Zutatenlisten und Zubereitungs-Absätze direkt aus der Seite lesen –
# geht in Sekunden statt Minuten mit der KI. Eine Liste zählt als Zutatenliste, wenn die meisten Einträge wie Zutaten aussehen.
HTML_REZEPT_JS = r"""() => {
  const zutat = (t) => /^(\d|[½¼¾⅓⅔⅛]|ca\.?\s|etwas|einige|ein\s|eine\s|einen\s|1\/|Salz|Pfeffer|Prise|Msp|n\.\s?B\.|nach Geschmack|evtl\.|Öl|Butter|Zucker|Mehl)/i.test(t);
  // Überschrift: die sichtbare h1, die nicht Navigation/Logo ist (sonst og:title ohne „Sendung | Rezept:“ und „| Seite“)
  const h1 = [...document.querySelectorAll("h1")].find((h) => h.offsetParent !== null && !h.closest("nav,header") && h.innerText.trim().length > 3 && !/navigation|logo/i.test(h.className + " " + h.innerText));
  const og = (document.querySelector('meta[property="og:title"]') || {}).content || "";
  let titel = h1 ? h1.innerText.replace(/\s+/g, " ").trim() : og.split("|").map((x) => x.trim()).sort((a, b) => b.length - a.length)[0] || "";
  titel = titel.replace(/^Rezept(\s+von\s+[^:]{2,60})?\s*:\s*/i, "");   // „Rezept:“ / „Rezept von Andreas Geitl :“ weg
  let teil = "", teile = 0, zutaten = [], schritte = [], gesehen = false, letzter = "";
  for (const e of document.querySelectorAll("h2,h3,h4,ul,ol,p")) {
    if (e.closest("nav,header,footer,aside,form,[role=navigation],[class*=comment],[class*=teaser]")) continue;
    const tag = e.tagName;
    if (/^H[2-4]$/.test(tag)) { if (gesehen && /kommentar|mehr zum thema|das könnte|weitere rezepte|newsletter/i.test(e.innerText)) break; teil = e.textContent.replace(/\s+/g, " ").trim(); continue; }   // textContent: ohne CSS-Großschrift
    if (tag === "UL" || tag === "OL") {
      const li = [...e.querySelectorAll(":scope > li")].map((x) => x.innerText.replace(/\s+/g, " ").trim()).filter(Boolean);
      if (li.length >= 2 && li.filter(zutat).length >= 0.6 * li.length) {
        if (teil && teil !== titel && teil !== letzter) { teile++; zutaten.push("§" + teil); letzter = teil; }
        zutaten.push(...li); gesehen = true; continue;
      }
      if (tag === "OL" && gesehen) schritte.push(...li);
      continue;
    }
    // Kurzer Absatz direkt vor einer Liste („Für die Rösti:“, oft nur fett) = Überschrift dieser Liste
    const nach = e.nextElementSibling;
    if (tag === "P" && nach && /^(UL|OL)$/.test(nach.tagName) && !e.closest("li")) {
      const t = e.textContent.replace(/\s+/g, " ").trim();
      if (t && t.length <= 50 && !/^\d/.test(t)) { teil = t.replace(/:\s*$/, ""); continue; }
    }
    if (tag === "P" && gesehen && !e.closest("li")) {
      let t = e.innerText.replace(/\s+/g, " ").trim();
      const m = t.match(/^(Zubereitung|Anrichten|Tipp)\s*:?\s*/i);
      if (m) t = t.slice(m[0].length);
      if (/^teilen sie|^share|datenverarbeitung|cookie|newsletter/i.test(t)) break;   // ab hier kein Rezept mehr
      if (t.length < 40 || /viel spaß|guten appetit|nachkochen wünscht/i.test(t)) continue;
      if (/^(sendung|quelle|stand|bildrechte|foto|rezept von)\s*:/i.test(t)) continue;   // Sendungs-/Quellenangaben sind keine Schritte
      const vorsatz = m && /anrichten|tipp/i.test(m[1]) ? m[1] : (teile > 1 && teil && teil !== titel && !/^(zubereitung|so geht|anleitung|zutaten)/i.test(teil) ? teil : "");
      schritte.push(vorsatz ? vorsatz + ": " + t : t);
    }
  }
  // Abschnittsnamen nur bei mehreren Zutatenlisten behalten (als „## …“; Einkaufsliste und Mengen überspringen sie)
  zutaten = teile > 1 ? zutaten.map((z) => z.startsWith("§") ? "## " + z.slice(1).replace(/:\s*$/, "") : z) : zutaten.filter((z) => !z.startsWith("§"));
  return {titel, zutaten, schritte};
}"""


# Schrittbilder direkt aus der Seite: zu jedem Schritt-Text das kleinste Element suchen, das ihn enthält, und darin
# (oder ein paar Ebenen darüber, solange kein anderer Schritt mit drinsteht) ein großes Bild nehmen.
SCHRITT_BILD_JS = r"""(schritte) => {
  const norm = (t) => (t || "").replace(/\s+/g, " ").trim().toLowerCase();
  const keys = schritte.map((s) => norm(s).slice(0, 40));
  const quelle = (img) => {
    // größte Fassung aus srcset (auch Lazy-Load-Attribute), sonst currentSrc/src – nicht das kleine Vorschaubild
    const ss = img.getAttribute("data-lazy-srcset") || img.getAttribute("data-srcset") || img.getAttribute("srcset") || "";
    const set = ss.split(/,\s+(?=\S)/).map((x) => { const [u, w] = x.trim().split(/\s+/); return { u, w: parseFloat(w) || 0 }; }).filter((x) => x.u && !x.u.startsWith("data:"));
    set.sort((a, b) => b.w - a.w);
    const ausSet = set.length ? set[0].u : null;
    const src = img.getAttribute("data-lazy-src") || img.getAttribute("data-src") || img.currentSrc || img.getAttribute("src") || "";
    const u = ausSet || (src && !src.startsWith("data:") ? src : null);
    try { return u ? new URL(u, location.href).href : null; } catch (e) { return null; }
  };
  const gross = (img) => {
    const src = (img.getAttribute("src") || "") + (img.getAttribute("data-src") || "");
    if (/\.svg|icon|logo|avatar|emoji|gravatar/i.test(src + " " + img.className)) return false;
    const w = Math.max(img.naturalWidth || 0, Number(img.getAttribute("width")) || 0, img.getBoundingClientRect().width);
    return w >= 200 || (!!(img.getAttribute("srcset") || img.getAttribute("data-srcset")) && w === 0);
  };
  const alle = [...document.querySelectorAll("li, div, section, p, article, figure")].filter((e) => !e.closest("nav,header,footer,aside,[class*=comment]"));
  const texte = alle.map((e) => (e.childElementCount > 60 ? "" : norm(e.textContent)));
  return keys.map((key, i) => {
    if (key.length < 15) return null;
    let el = null;
    alle.forEach((e, j) => { if (texte[j].includes(key) && (!el || el.contains(e))) el = e; });
    if (!el) return null;
    const andere = keys.filter((k, j) => j !== i && k.length >= 15);
    for (let c = el, tiefe = 0; c && tiefe < 4; c = c.parentElement, tiefe++) {
      const t = norm(c.textContent);
      if (andere.some((k) => t.includes(k))) break;          // da steht schon ein anderer Schritt drin
      const img = [...c.querySelectorAll("img")].find(gross);
      if (img) return quelle(img);
    }
    return null;
  });
}"""


def _norm(t):
    return re.sub(r"\s+", " ", (t or "")).strip().lower()


def schritt_bild_urls(schritte, ld_paare=None, dom_urls=None, hauptbild=None):
    """Bild-URLs je Schritt: zuerst aus den Rezept-Daten (über den Text zugeordnet), sonst aus der Seite.
    Ein Bild, das bei (fast) allen Schritten gleich ist oder das Rezeptbild selbst ist, zählt nicht."""
    ld = {_norm(t)[:40]: b for t, b in (ld_paare or []) if b}
    urls = []
    for i, s in enumerate(schritte):
        u = ld.get(_norm(s)[:40]) or ((dom_urls or [None] * len(schritte))[i] if dom_urls and i < len(dom_urls) else None)
        urls.append(u if u and u != hauptbild else None)
    gesetzt = [u for u in urls if u]
    if len(gesetzt) >= 3 and len(set(gesetzt)) == 1:
        return [None] * len(schritte)
    gesehen = set()                              # dasselbe Bild bei mehreren Schritten: nur beim ersten (linear, auch bei 1000 Schritten)
    for j, x in enumerate(urls):
        if x in gesehen:
            urls[j] = None
        elif x:
            gesehen.add(x)
    return urls


def _gross_url(u):
    """WordPress & Co.: „bild-225x150.jpg“ ist ein Vorschaubild – zuerst das Original „bild.jpg“ versuchen."""
    m = re.match(r"^(.*)-\d{2,4}x\d{2,4}(\.(?:jpe?g|png|webp))(\?.*)?$", u or "", re.I)
    return [m.group(1) + m.group(2), u] if m else [u]


def _schritt_bilder_laden(ctx, urls, referer):
    """Schrittbilder über den Netz-Schutz holen (jede Umleitung geprüft), zusammen höchstens 30 MB."""
    erg, summe = [], 0
    for u in urls[:20]:
        b = None
        for kandidat in (_gross_url(u) if u else []):
            if summe > 30 * 1024 * 1024:
                break
            try:
                inhalt, typ, _end = netz.holen(kandidat, {"Referer": referer}, timeout=20, max_bytes=8 * 1024 * 1024)
                if len(inhalt) > 1000 and "image" in (typ or "image"):
                    b = inhalt
                    summe += len(b)
                    break
            except Exception:  # noqa: BLE001
                continue
        erg.append(b)
    return erg + [None] * (len(urls) - len(erg))


def schritt_bilder_speichern(rid, bilder):
    """Liste (bytes|None) je Schritt -> Dateien <rid>_s<i>.jpg; Rückgabe: Liste mit Bildversion oder None (für die DB)."""
    from PIL import Image, ImageOps
    v = int(time.time()) % 100000
    erg = []
    for i, daten in enumerate(bilder or []):
        if not daten:
            erg.append(None)
            continue
        try:
            with _BILD_SPERRE:
                im = ImageOps.exif_transpose(bild_oeffnen(daten, 1600)).convert("RGB")
            if min(im.size) < 120:
                erg.append(None)
                continue
            im.thumbnail((1200, 1200))
            _speichern(im, "%d_s%d.jpg" % (rid, i), quality=84)
            erg.append(v)
        except Exception:  # noqa: BLE001 – kaputtes Bild: Schritt eben ohne
            erg.append(None)
    return erg


def gruppen_von_seite(url, zut):
    """Zwischenüberschriften der Zutaten von der Quelle in eine gespeicherte Liste einsetzen (zum Nachholen)."""
    import zutaten
    s = seite_laden(url, still=True, nur_seite=True)
    return zutaten.gruppen_einsetzen(zut, [_text(z) for z in (s["seite"].get("zutaten") or []) if _text(z)])


def schritt_bilder_von_seite(url, schritte, hauptbild_vorhanden=False):
    """Für ein schon gespeichertes Rezept die Schrittbilder von der Quelle holen (zum Nachholen). -> Liste bytes|None."""
    s = seite_laden(url, schritte=schritte, still=True)
    return s.get("schritt_bilder") or [None] * len(schritte)


_BROWSER_INFO = []


def _wache(route):
    """Jede Anfrage der Seite im Import-Browser: nur öffentliche Ziele. Umleitungen prüft die App selbst (Chromium folgt
    ihnen sonst ungeprüft), einfache http-Abrufe holt sie selbst an die geprüfte Adresse (kein DNS-Rebinding)."""
    req = route.request
    u = req.url
    if u.startswith(("data:", "blob:")):
        return route.continue_()
    try:
        if req.resource_type in ("media", "font") or netz.intern(u):
            return route.abort()
        if u.startswith("http:"):
            if req.method != "GET":
                return route.abort()
            kopf = {k: v for k, v in req.headers.items() if k.lower() in ("accept", "accept-language", "referer", "cookie", "user-agent")}
            status, kz, inhalt = netz.anfrage(u, kopf, timeout=30, max_bytes=20 * 1024 * 1024)
            ziel = next((b for a, b in kz if a.lower() == "location"), None)
            antwort = {"status": status, "body": inhalt,
                       "headers": {a: b for a, b in kz if a.lower() not in ("content-encoding", "transfer-encoding", "content-length")}}
        else:
            a = route.fetch(max_redirects=0, timeout=30000)        # https: das Zertifikat schützt vor umgebundenen Namen
            ziel = a.headers.get("location")
            antwort = {"response": a}
        if ziel and netz.intern(urllib.parse.urljoin(u, ziel)):
            return route.abort()
        return route.fulfill(**antwort)
    except Exception:  # noqa: BLE001 – im Zweifel nicht laden
        try:
            route.abort()
        except Exception:  # noqa: BLE001
            pass


def _klein(json_text):
    """Ergebnis aus der Seite (dort schon als JSON-Text, höchstens 3 MB) – große oder verschachtelte Gebilde kommen nicht durch."""
    try:
        return json.loads(json_text) if isinstance(json_text, str) else None
    except ValueError:
        return None


def _als_json(js, mit_argument=False):
    return ("(a) => { const s = JSON.stringify((%s)(a)); return s && s.length < 3000000 ? s : null; }" if mit_argument else
            "() => { const s = JSON.stringify((%s)()); return s && s.length < 3000000 ? s : null; }") % js


def _getrennt():
    """Im Container läuft die App als root – der Browser für fremde Seiten soll das nicht: eigener Prozess als pwuser."""
    if os.name != "posix" or os.environ.get("FOOODIE_BROWSER_DIREKT") or os.geteuid() != 0:
        return False
    try:
        import pwd
        pwd.getpwnam("pwuser")
        return True
    except (ImportError, KeyError):
        return False


def seite_laden(url, schritte=None, still=False, nur_seite=False):
    """Seite mit Chromium laden – im Container in einem eigenen Prozess ohne Root-Rechte (browser_lauf.py)."""
    if not _getrennt():
        return _seite_laden_direkt(url, schritte, still, nur_seite)
    import base64
    import json
    import subprocess
    import sys
    try:
        import i18n
        sprache = i18n.sprache()
    except Exception:  # noqa: BLE001
        sprache = None
    umgebung = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": "/home/pwuser", "LANG": "C.UTF-8",
                "PLAYWRIGHT_BROWSERS_PATH": os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "/ms-playwright")}
    with BROWSER:
        p = subprocess.Popen([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser_lauf.py")],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd="/tmp", env=umgebung,
                             user="pwuser", group="pwuser", extra_groups=[], text=True)
        aus, fehler_text = [], []

        def fortschritt():
            for z in p.stderr:
                if not z.startswith("#"):
                    fehler_text.append(z.rstrip())
                    del fehler_text[:-40]
                if z.startswith("#I sandbox=") and not _BROWSER_INFO:
                    _BROWSER_INFO.append(1)
                    print("Import browser runs without root rights (pwuser), Chromium sandbox: %s" % ("on" if z.strip().endswith("1") else "off"), flush=True)
                if z.startswith("##") and not still:
                    try:
                        pr, t = z[2:].split(" ", 1)
                        melde(int(pr), t.strip())
                    except ValueError:
                        pass

        def ergebnis():
            aus.append(p.stdout.read(80 * 1024 * 1024))
        fs = [threading.Thread(target=fortschritt, daemon=True), threading.Thread(target=ergebnis, daemon=True)]
        for f in fs:
            f.start()
        p.stdin.write(json.dumps({"url": url, "schritte": schritte, "still": still, "nur_seite": nur_seite, "sprache": sprache}))
        p.stdin.close()
        try:
            p.wait(timeout=300)
        except subprocess.TimeoutExpired:
            p.kill()
            raise RuntimeError(_("The page took too long (over 5 minutes)."))
        fs[1].join(10)
    try:
        a = json.loads((aus or [""])[0] or "{}")
    except ValueError:
        a = {}
    if "gesperrt" in a:
        raise Gesperrt(a["gesperrt"])
    if "ok" not in a:
        if fehler_text and not a.get("fehler"):
            print("Import browser:\n" + "\n".join(fehler_text), flush=True)
        raise RuntimeError(a.get("fehler") or _("The import browser crashed."))
    r = a["ok"]
    de = lambda x: base64.b64decode(x) if isinstance(x, str) else None  # noqa: E731
    if "bild" in r:
        r["bild"] = de(r["bild"])
    if r.get("schritt_bilder"):
        r["schritt_bilder"] = [de(x) for x in r["schritt_bilder"]]
    return r


def _seite_laden_direkt(url, schritte=None, still=False, nur_seite=False):
    """Mit Chromium laden (für Seiten, die ihr Rezept erst per JavaScript zeigen). Keine Tarnung:
    Seiten mit Bot-Schutz (z. B. REWE, EDEKA) sperren das – dann bleibt „Rezepttext einfügen“."""
    from playwright.sync_api import sync_playwright
    with BROWSER, sync_playwright() as pw:
        # The browser gets no credentials (HA token, AI key) – in case a page ever breaks out of it
        ohne = ("SUPERVISOR_TOKEN", "HASSIO_TOKEN", "GEMINI_KEY", "CLAUDE_KEY", "ESSEN_VORLIEBEN_KEY")
        kw = dict(args=["--disable-gpu", "--disable-quic", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"], env={k: v for k, v in os.environ.items() if k not in ohne})
        if os.name == "posix" and os.geteuid() != 0:
            import sys
            try:
                b = pw.chromium.launch(chromium_sandbox=True, **kw)        # ohne Root: mit Chromium-Sandbox, wenn der Kernel sie erlaubt
                print("#I sandbox=1", file=sys.stderr, flush=True)
            except Exception:  # noqa: BLE001
                b = pw.chromium.launch(**kw)
                print("#I sandbox=0", file=sys.stderr, flush=True)
        else:
            b = pw.chromium.launch(**kw)
        try:
            ctx = b.new_context(locale="de-DE", timezone_id="Europe/Berlin", viewport={"width": 1366, "height": 900},
                                service_workers="block")      # Service Worker liefen an der Prüfung vorbei
            # Die Seite (und ihr JavaScript) darf nichts im eigenen Netz erreichen: nicht die App selbst, nicht HA,
            # nicht den Supervisor, keine anderen Geräte – nur öffentliche Adressen
            ctx.route("**/*", _wache)
            ctx.route_web_socket(re.compile(r".*"), lambda ws: ws.close())      # WebSockets nie (gingen an der Prüfung vorbei)
            ctx.add_init_script("delete window.WebTransport; delete window.RTCPeerConnection; delete window.webkitRTCPeerConnection;")
            if netz.intern(url):
                raise RuntimeError(_('Addresses in the local network are not imported.'))
            p = ctx.new_page()
            if not still:
                melde(15, _('Loading page …'))
            try:
                antwort = p.goto(url, wait_until="domcontentloaded", timeout=45000)
            except Exception as e:  # noqa: BLE001 – z. B. net::ERR_NETWORK_CHANGED: einmal neu versuchen
                if "net::" not in str(e):
                    raise
                time.sleep(3)
                antwort = p.goto(url, wait_until="domcontentloaded", timeout=45000)
            try:
                p.wait_for_load_state("networkidle", timeout=12000)
            except Exception:  # noqa: BLE001 – manche Seiten laden ewig nach
                pass
            titel = p.title()
            text = p.inner_text("body")
            status = antwort.status if antwort else 0
            if status in (401, 402, 403, 429) or any(w in (titel + " " + text[:600]).lower() for w in SPERRE):
                raise Gesperrt(_('The site blocks automatic downloads (bot protection). Please open the recipe in your own browser, select all, copy and paste it under “Paste text”.'))
            if status >= 400:
                raise RuntimeError(_('Page not found (HTTP %d) – check the link.') % status)
            if not still:
                melde(40, _('Reading recipe …'))
            bloecke = p.eval_on_selector_all('script[type="application/ld+json"]',
                                             "e => e.slice(0, 50).map(x => (x.textContent || '').slice(0, 2000000))")
            og = p.eval_on_selector_all('meta[property="og:image"]', "e => e.map(x => x.content)")
            final = p.url
            r = aus_jsonld(bloecke)
            try:
                seite = _klein(p.evaluate(_als_json(HTML_REZEPT_JS)))
            except Exception:  # noqa: BLE001
                seite = None
            if nur_seite:
                return {"seite": seite or {}}
            bild_url = (r or {}).get("bild_url") or (og[0] if og else None)
            # Schrittbilder: zu den Schritten aus den Rezept-Daten bzw. der Seite (oder den gespeicherten beim Nachholen)
            basis = schritte or ((r or {}).get("schritte") if vollstaendig(r) else None) or (seite or {}).get("schritte") or []
            schritt_bilder = []
            if basis:
                ld_paare = list(zip((r or {}).get("schritte") or [], (r or {}).get("schritt_bild_urls") or []))
                dom = None
                if sum(1 for _x, b in ld_paare if b) < len(basis):
                    try:
                        p.evaluate("window.scrollTo(0, document.body.scrollHeight)")   # Bilder, die erst beim Scrollen laden
                        p.wait_for_timeout(1200)
                        dom = _klein(p.evaluate(_als_json(SCHRITT_BILD_JS, True), basis))
                    except Exception:  # noqa: BLE001
                        dom = None
                urls = schritt_bild_urls(basis, ld_paare, dom, bild_url)
                if any(urls):
                    if not still:
                        melde(46, _('Loading step pictures …'))
                    schritt_bilder = _schritt_bilder_laden(ctx, urls, final)
            if still:
                return {"schritt_bilder": schritt_bilder, "schritte_basis": basis}
            bild = None
            if bild_url:
                melde(48, _('Loading picture …'))
                try:
                    bild = netz.holen(bild_url, {"Referer": final}, timeout=20, max_bytes=15 * 1024 * 1024)[0]
                except Exception:  # noqa: BLE001
                    bild = None
            return {"rezept": r, "text": text, "titel": titel, "bild": bild, "url": final, "seite": seite,
                    "schritt_bilder": schritt_bilder, "schritte_basis": basis}
        finally:
            b.close()


_BILD_SPERRE = threading.BoundedSemaphore(2)


def bild_oeffnen(daten, groesse=2400):
    """Bild öffnen, ohne es in voller Größe im Speicher auszupacken (JPEG wird gleich verkleinert gelesen)."""
    from PIL import Image
    im = Image.open(io.BytesIO(daten) if isinstance(daten, (bytes, bytearray)) else daten)
    if im.width * im.height > 60_000_000:
        raise ValueError("image too large")
    im.draft("RGB", (groesse, groesse))
    return im


def bild_speichern(rid, daten):
    """Bild als JPEG (max. 1200 px) und Vorschaubild 480x360 speichern."""
    from PIL import ImageOps
    with _BILD_SPERRE:
        im = ImageOps.exif_transpose(bild_oeffnen(daten)).convert("RGB")
        im.thumbnail((1600, 1600))
        gross = im.copy()
        gross.thumbnail((1200, 1200))
        _speichern(gross, "%d.jpg" % rid, quality=85)
        _speichern(ImageOps.fit(im, (480, 360)), "%d_klein.jpg" % rid, quality=78)


def _aus_quelle(r, text, titel):
    """Strukturierte Daten ergänzen oder ersetzen durch KI aus dem Text."""
    if vollstaendig(r):
        return r, None
    if len(text or "") < 150:
        raise RuntimeError(_('No recipe found (too little text).'))
    k = aus_text_mit_ki(text, (r or {}).get("titel") or titel)
    alt = r or {}
    r = {"titel": alt.get("titel") or k["titel"], "zutaten": alt.get("zutaten") if len(alt.get("zutaten") or []) >= 2 else k["zutaten"],
         "schritte": alt.get("schritte") or k["schritte"], "portionen": alt.get("portionen") or k["portionen"],
         "minuten": alt.get("minuten")}
    if not vollstaendig(r):
        raise RuntimeError(_('No complete recipe found (ingredients or steps missing).'))
    return r, _('Ingredients/steps read from the text by the AI (%s) – please check briefly.') % k["ki"]


def importieren(url):
    """-> dict(titel, zutaten, schritte, portionen, minuten, quelle, bild(bytes|None), hinweis)."""
    melde(5, _('Starting browser …'))
    s = seite_laden(url)
    r, hinweis = s["rezept"], None
    h = s.get("seite") or {}
    if not vollstaendig(r) and h.get("zutaten") and h.get("schritte"):
        k = {"titel": (r or {}).get("titel") or h.get("titel") or s["titel"], "portionen": (r or {}).get("portionen"),
             "minuten": (r or {}).get("minuten"), "zutaten": [_text(z) for z in h["zutaten"] if _text(z)],
             "schritte": schritte_bereinigen([_text(x) for x in h["schritte"] if _text(x)])}
        if vollstaendig(k) and len(k["zutaten"]) >= 3:
            r, hinweis = k, _('Ingredients and steps read directly from the page – please check briefly.')
    r, hinweis2 = _aus_quelle(r, s["text"], s["titel"])
    hinweis = hinweis or hinweis2
    if h.get("zutaten"):      # Rezept-Daten kennen keine Zwischenüberschriften – aus der Seite übernehmen
        import zutaten
        r["zutaten"] = zutaten.gruppen_einsetzen(r["zutaten"], [_text(z) for z in h["zutaten"] if _text(z)])
    # Schrittbilder nur, wenn die Schritte die von der Seite sind (nicht von der KI umformuliert)
    r["schritt_bilder"] = s.get("schritt_bilder") if s.get("schritte_basis") == r.get("schritte") else None
    r["quelle"] = url
    r["bild"] = s["bild"]
    r["hinweis"] = hinweis
    return r


def bild_laden(url):
    """Rezeptbild von der Bild-Adresse holen (öffentliche Bilder-Server); klappt es nicht, eben ohne Bild.
    Über den Netz-Schutz: jede Umleitung wird geprüft, nichts im eigenen Netz."""
    try:
        daten = netz.holen(url, timeout=15, max_bytes=10 * 1024 * 1024)[0]
        return daten or None
    except Exception:  # noqa: BLE001
        return None


def aus_eingefuegtem(text, url=None):
    """Vom Benutzer eingefügter Rezepttext oder die Rezeptdaten (JSON-LD), die das Lesezeichen
    „Zu Fooodie“ im eigenen Browser kopiert hat (dann mit Seitenadresse und Bild)."""
    text = (text or "").strip()
    melde(20, _('Reading text …'))
    r = aus_jsonld([text]) if text.startswith(("{", "[")) else None
    if not url:
        m = re.match(r"^(https?://\S+)\s", text)
        url = (r or {}).get("url") or (m.group(1) if m else None)
    bild_url = (r or {}).get("bild_url")
    r, hinweis = _aus_quelle(r, text if not r else "", None)
    r["quelle"] = url
    if bild_url:
        melde(85, _('Loading picture …'))
    r["bild"] = bild_laden(bild_url) if bild_url else None
    if r.get("schritt_bild_urls") and any(r["schritt_bild_urls"]):          # Lesezeichen: Schrittbilder aus den Rezept-Daten
        urls = schritt_bild_urls(r["schritte"], list(zip(r["schritte"], r["schritt_bild_urls"])), None, bild_url)
        r["schritt_bilder"] = [bild_laden(u) if u else None for u in urls[:20]]
    r["hinweis"] = hinweis or (_('Taken over via the bookmarklet.') if bild_url or url else _('Taken over from pasted text.'))
    return r


BILD_PROMPT = 'The picture (or pictures) shows a page from a cookbook or a recipe.\nCopy the recipe. Answer ONLY with JSON:\n{"rezept_gefunden": true or false, "titel": "", "portionen": null, "zutaten": [], "schritte": []}\nRules: Only copy what can be read – invent or add nothing. If no recipe can be recognised,\n"rezept_gefunden": false. Ingredients with quantity and unit, one per entry. Steps in order, without numbers. Keep the language of the recipe.'


def aus_bildern_mit_ki(bild_pfade):
    """Zweiter Versuch: das Bildmodell liest das Foto selbst (wenn die Texterkennung zu wenig liefert)."""
    import lesen
    melde(70, _('Image model is reading the photo …'))
    erg, quelle = ki.frage_json(BILD_PROMPT, bilder=[lesen.jpeg_b64(p) for p in bild_pfade[:4]])
    if not erg.get("rezept_gefunden"):
        raise RuntimeError(_('No recipe recognised in the picture.'))
    r = {"titel": _text(erg.get("titel")), "zutaten": [_text(z) for z in erg.get("zutaten") or [] if _text(z)],
         "schritte": [_text(x) for x in erg.get("schritte") or [] if _text(x)], "portionen": _portionen(erg.get("portionen"))}
    if not vollstaendig(r):
        raise RuntimeError(_('The image model did not read a complete recipe.'))
    return r, quelle


def ocr_korrektur(z):
    """Typische Lesefehler der Texterkennung in Zutaten: „1,2 1 Brühe“ -> „1,2 l Brühe“, „2ELÖl“ -> „2 EL Öl“."""
    z = re.sub(r"^(\d+(?:[.,]\d+)?)\s+1\s+(?=[A-ZÄÖÜ])", r"\1 l ", z)
    z = re.sub(r"(\d)(EL|TL|kg|g|ml|l)(?=[A-ZÄÖÜ])", r"\1 \2 ", z)
    z = re.sub(r"\b(EL|TL)(?=[A-ZÄÖÜ])", r"\1 ", z)
    return re.sub(r"\s+", " ", z).strip()


def aus_dateien(pfade, url=None):
    """Wie _aus_dateien – danach bleiben keine Zwischendateien in /tmp liegen."""
    import shutil
    weg = []
    try:
        return _aus_dateien(pfade, url, weg)
    finally:
        for x in weg:
            if os.path.isdir(x):
                shutil.rmtree(x, ignore_errors=True)
            else:
                try:
                    os.remove(x)
                except OSError:
                    pass


def _aus_dateien(pfade, url, weg):
    """Fotos (Kochbuch) und/oder PDFs -> Rezept. Erst Texterkennung + KI, dann Bildmodell als zweiter Versuch."""
    import lesen
    texte, bilder, foto, pdffoto = [], [], None, None
    for i, p in enumerate(pfade):
        melde(5 + int(40 * i / max(1, len(pfade))), _('Text recognition %s …') % (_('page %d of %d') % (i + 1, len(pfade)) if len(pfade) > 1 else _('running')))
        if lesen.ist_pdf(p):
            t, seiten = lesen.pdf_text(p)
            weg.extend({os.path.dirname(x) for x in seiten})
            texte.append(t)
            bilder += seiten
            if not pdffoto:
                pdffoto = lesen.pdf_bild(p)
                if pdffoto:
                    weg.append(pdffoto)
        else:
            texte.append(lesen.ocr_bild(p))
            bilder.append(p)
            foto = foto or p
    text = "\n\n".join(texte)
    try:
        r, _x = _aus_quelle(None, text, None)
        hinweis = _('Read by text recognition – please check briefly.')
    except RuntimeError as e:
        if not bilder:
            raise RuntimeError(_('No recipe found in the PDF: %s') % e)
        r, quelle = aus_bildern_mit_ki(bilder)
        hinweis = (_('Text recognition was not enough – the image model (%s) read the photo. Please check carefully, reading errors are possible.') % quelle)
    r["zutaten"] = [ocr_korrektur(z) for z in r["zutaten"]]
    r["quelle"] = url
    r["hinweis"] = hinweis
    r["bild"] = None
    if foto or pdffoto:
        r["bild"] = open(foto or pdffoto, "rb").read()
    elif bilder:
        r["bild"] = open(bilder[0], "rb").read()
    return r
