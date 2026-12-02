"""Zugriff auf Home Assistant über den Supervisor (nur in der HA-App, homeassistant_api: true)."""
import json
import os
import time
import urllib.request

URL = os.environ.get("HA_URL", "http://supervisor/core/api")


def _token():
    return os.environ.get("SUPERVISOR_TOKEN", "")


def verfuegbar():
    return bool(_token())


def _ruf(pfad, daten=None, timeout=30):
    req = urllib.request.Request(URL + pfad, json.dumps(daten).encode() if daten is not None else None,
                                 {"Authorization": "Bearer " + _token(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read().decode()
    return json.loads(b) if b else None


def dienst(domain, service, daten=None, antwort=False):
    return _ruf("/services/%s/%s%s" % (domain, service, "?return_response" if antwort else ""), daten or {})


def zustand(entity_id):
    try:
        return _ruf("/states/" + entity_id)
    except Exception:  # noqa: BLE001
        return None


def einkaufsliste_neu(entity, liste):
    """Replace the open items of the HA to-do list with `liste(open_texts)` (completed items stay)."""
    r = dienst("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, antwort=True)
    offen = (r.get("service_response") or {}).get(entity, {}).get("items", [])
    import einkauf
    alt = dict(einkauf.fuer_gemerkt())                      # „für …“ der Einträge, die schon drauf sind, nicht verlieren
    alt.update({e["summary"]: e.get("description") for e in offen if e.get("description")})
    z = zustand(entity) or {}
    kann_beschreibung = bool(int((z.get("attributes") or {}).get("supported_features") or 0) & 64)   # TodoListEntityFeature.SET_DESCRIPTION
    neu = liste([e["summary"] for e in offen])
    try:
        if offen:
            dienst("todo", "remove_item", {"entity_id": entity, "item": [e["uid"] for e in offen]})
        for t in neu["liste"]:
            d = {"entity_id": entity, "item": t}
            beschr = (neu.get("beschreibungen") or {}).get(t) or alt.get(t)
            if beschr and kann_beschreibung:
                d["description"] = beschr          # „für Kassler mit Sauerkraut“ – klein unter dem Eintrag (nur wenn die Liste das kann)
            dienst("todo", "add_item", d)
        # Für den Ausdruck merkt sich die App die Zuordnung selbst (die einfache HA-Einkaufsliste kann keine Beschreibung)
        einkauf.fuer_merken({t: (neu.get("beschreibungen") or {}).get(t) or alt.get(t) for t in neu["liste"]
                             if (neu.get("beschreibungen") or {}).get(t) or alt.get(t)})
        time.sleep(2)
    finally:
        pass
    return neu


def einkauf_abhaken(entity, zutat, name=None):
    """Ersten offenen Eintrag, der zur Zutat passt, abhaken. -> abgehakter Text oder None."""
    import zutaten
    r = dienst("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, antwort=True)
    offen = (r.get("service_response") or {}).get(entity, {}).get("items", [])
    for e in offen:
        teile = zutaten.zerlege(e["summary"])
        if any(t["name"] == zutat for t in teile) or (name and e["summary"].lower() in name.lower()):
            dienst("todo", "update_item", {"entity_id": entity, "item": e["uid"], "status": "completed"})
            return e["summary"]
    return None
