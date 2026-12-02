"""Switch from Mealie: copy all recipes into Fooodie in one go.

Two ways, whichever is simpler for the user:
- The Mealie integration in Home Assistant is set up: nothing to enter (Fooodie asks HA). For pictures it needs the Mealie address.
- Otherwise: the Mealie address and an API token (Mealie → profile → API tokens). The token is used for this run only and
  never stored.
Copied: title, ingredients, steps, servings, time, source link, picture. Running it again skips recipes already copied.
Mealie itself is not changed.
"""
import json
import netz
import re
import threading
import time
import traceback
import urllib.parse
import urllib.request

import ha
import rezeptimport
import speicher as db
from i18n import _

stand = {"laeuft": False, "fertig": False, "gesamt": 0, "erledigt": 0, "neu": 0, "schon": 0, "fehler": [], "text": ""}
_lock = threading.Lock()


# ---------------------------------------------------------------- access: Mealie REST API or the HA integration
class _Rest:
    def __init__(self, url, token):
        self.url, self.token = url.rstrip("/"), token

    def _get(self, pfad, roh=False):
        req = urllib.request.Request(self.url + pfad, headers={"Authorization": "Bearer " + self.token, "Accept": "application/json"})
        with netz.oeffner_gleicher_host().open(req, timeout=30) as r:      # der Schlüssel geht nie an einen anderen Server
            daten = r.read(20 * 1024 * 1024)
        return daten if roh else json.loads(daten.decode("utf-8"))

    def liste(self):
        erg, seite = [], 1
        while True:
            d = self._get("/api/recipes?page=%d&perPage=100&orderBy=name" % seite)
            erg += [x["slug"] for x in d.get("items") or []]
            if seite >= min(100, int(d.get("total_pages") or d.get("totalPages") or 1)) or not d.get("items"):
                return erg
            seite += 1

    def rezept(self, slug):
        r = self._get("/api/recipes/" + urllib.parse.quote(slug))
        return {"name": r.get("name"), "id": r.get("id"), "quelle": r.get("orgURL") or r.get("org_url"),
                "zutaten": [_zutat(z) for z in r.get("recipeIngredient") or []],
                "schritte": [(s.get("text") or "").strip() for s in r.get("recipeInstructions") or []],
                "portionen": r.get("recipeServings") or rezeptimport._portionen(r.get("recipeYield")),
                "minuten": _minuten(r.get("totalTime"))}

    def bild(self, rid):
        return self._get("/api/media/recipes/%s/images/original.webp" % rid, roh=True)


class _HA:
    def __init__(self, eintrag, url):
        self.eintrag, self.url = eintrag, (url or "").rstrip("/")

    def _dienst(self, name, **daten):
        r = ha.dienst("mealie", name, dict(daten, config_entry_id=self.eintrag), antwort=True)
        return (r or {}).get("service_response") or {}

    def liste(self):
        return [x["slug"] for x in (self._dienst("get_recipes", result_limit=1000).get("recipes") or {}).get("items") or []]

    def rezept(self, slug):
        r = self._dienst("get_recipe", recipe_id=slug).get("recipe") or {}
        return {"name": r.get("name"), "id": r.get("recipe_id") or r.get("id"), "quelle": r.get("original_url"),
                "zutaten": [_zutat(z) for z in r.get("ingredients") or []],
                "schritte": [(s.get("text") or "").strip() for s in r.get("instructions") or []],
                "portionen": r.get("recipe_servings") or rezeptimport._portionen(r.get("recipe_yield")),
                "minuten": round(r["total_time_seconds"] / 60) if r.get("total_time_seconds") else _minuten(r.get("total_time"))}

    def bild(self, rid):
        if not self.url:
            return None
        with netz.oeffner_gleicher_host().open("%s/api/media/recipes/%s/images/original.webp" % (self.url, urllib.parse.quote(str(rid))),
                                               timeout=30) as r:
            return r.read(20 * 1024 * 1024)


def _zutat(z):
    """Mealie ingredient -> one line of text ('200 g flour')."""
    t = (z.get("originalText") or z.get("original_text") or z.get("display") or "").strip()
    if not t:
        teile = [str(z.get("quantity") or "").strip(), ((z.get("unit") or {}).get("name") or "") if isinstance(z.get("unit"), dict) else "",
                 ((z.get("food") or {}).get("name") or "") if isinstance(z.get("food"), dict) else "", z.get("note") or ""]
        t = " ".join(x for x in teile if x and x != "0")
    t = t or (z.get("title") and "## " + z["title"]) or ""
    return re.sub(r"\b(\d+)\.0\b", r"\1", t)


def _minuten(x):
    """Mealie stores times as free text ('1 hour 30 minutes', '45 min', 'PT45M')."""
    if not x:
        return None
    m = rezeptimport._minuten(x) if str(x).startswith("P") else None
    if m:
        return m
    s = str(x).lower()[:80]
    h = re.search(r"(\d+)\s*(h|hour|std|stunde)", s)
    mi = re.search(r"(\d+)\s*(m|min)", s)
    gesamt = (int(h.group(1)) * 60 if h else 0) + (int(mi.group(1)) if mi else 0)
    return gesamt or None


def ha_integration():
    """Config entry id of the Mealie integration in HA, or None."""
    if not ha.verfuegbar():
        return None
    try:
        for e in ha._ruf("/config/config_entries/entry") or []:
            if e.get("domain") == "mealie" and e.get("state") == "loaded":
                return e["entry_id"]
    except Exception:  # noqa: BLE001
        return None
    return None


def zugang(url, token):
    url = (url or "").strip()
    if url and not re.match(r"^https?://", url):
        raise ValueError(_("Mealie address must start with http:// or https://."))
    if token:
        if not url:
            raise ValueError(_("Please enter the Mealie address."))
        return _Rest(url, token.strip())
    eintrag = ha_integration()
    if eintrag:
        return _HA(eintrag, url)
    raise ValueError(_("No Mealie integration found in Home Assistant – please enter the Mealie address and an API token."))


# ---------------------------------------------------------------- the run
def starten(url, token, wer):
    with _lock:
        if stand["laeuft"]:
            raise ValueError(_("The import from Mealie is already running."))
        z = zugang(url, token)
        stand.update(laeuft=True, fertig=False, gesamt=0, erledigt=0, neu=0, schon=0, fehler=[], text=_("Reading the recipe list …"))
    threading.Thread(target=_ablauf, args=(z, wer), daemon=True).start()
    return dict(stand)


def _ablauf(z, wer):
    try:
        slugs = z.liste()
        stand.update(gesamt=len(slugs), text=_("Copying recipes …"))
        for slug in slugs:
            try:
                if db.eins("SELECT 1 FROM rezepte WHERE mealie_slug=?", slug):
                    stand["schon"] += 1
                    continue
                r = z.rezept(slug)
                zutaten = [t for t in r["zutaten"] if t]
                schritte = [s for s in r["schritte"] if s]
                quelle = (r.get("quelle") or "").strip() or None
                hinweis = None if zutaten and schritte else _("From Mealie without ingredients or steps – please check.")
                rid = db.rezept_speichern({"titel": r.get("name") or slug, "quelle": quelle, "zutaten": zutaten, "schritte": schritte,
                                           "portionen": r.get("portionen"), "minuten": r.get("minuten"), "herkunft": "mealie",
                                           "mealie_slug": slug, "status": "ok", "hinweis": hinweis, "bild": 0})
                if r.get("id"):
                    try:
                        b = z.bild(r["id"])
                        if b:
                            rezeptimport.bild_speichern(rid, b)
                            db.tu("UPDATE rezepte SET bild=1 WHERE id=?", rid)
                    except Exception:  # noqa: BLE001 – without a picture is fine
                        pass
                stand["neu"] += 1
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                stand["fehler"].append("%s: %s" % (slug, str(e)[:120]))
            finally:
                stand["erledigt"] += 1
        stand["text"] = _("Done: %d new, %d already there.") % (stand["neu"], stand["schon"])
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        stand["text"] = _("Mealie could not be read: %s") % str(e)[:200]
    finally:
        stand.update(laeuft=False, fertig=True)
        try:
            import auswahl
            auswahl.anstossen()           # classify the new recipes (main dish, effort, cost)
        except Exception:  # noqa: BLE001
            pass
