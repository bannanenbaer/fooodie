# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Access to Home Assistant through the Supervisor (only in the HA app, homeassistant_api: true)."""
import json
import os
import time
import urllib.request

URL = os.environ.get("HA_URL", "http://supervisor/core/api")


def _token():
    return os.environ.get("SUPERVISOR_TOKEN", "")


def available():
    return bool(_token())


def _call(path, data=None, timeout=30):
    req = urllib.request.Request(URL + path, json.dumps(data).encode() if data is not None else None,
                                 {"Authorization": "Bearer " + _token(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read().decode()
    return json.loads(b) if b else None


def call_service(domain, service, data=None, answer=False):
    return _call("/services/%s/%s%s" % (domain, service, "?return_response" if answer else ""), data or {})


def state(entity_id):
    try:
        return _call("/states/" + entity_id)
    except Exception:  # noqa: BLE001
        return None


def shopping_list_new(entity, items):
    """Replace the open items of the HA to-do list with `liste(open_texts)` (completed items stay)."""
    r = call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
    pending = (r.get("service_response") or {}).get(entity, {}).get("items", [])
    import shopping
    old = dict(shopping.for_remembered())                      # do not lose the “for …” of entries that are already on it
    old.update({e["summary"]: e.get("description") for e in pending if e.get("description")})
    z = state(entity) or {}
    can_description = bool(int((z.get("attributes") or {}).get("supported_features") or 0) & 64)   # TodoListEntityFeature.SET_DESCRIPTION
    new = items([e["summary"] for e in pending])
    try:
        if pending:
            call_service("todo", "remove_item", {"entity_id": entity, "item": [e["uid"] for e in pending]})
        for t in new["items"]:
            d = {"entity_id": entity, "item": t}
            desc = (new.get("descriptions") or {}).get(t) or old.get(t)
            if desc and can_description:
                d["description"] = desc          # “for Kassler mit Sauerkraut” – small below the entry (only if the list supports it)
            call_service("todo", "add_item", d)
        # for the printout the app remembers the mapping itself (the simple HA shopping list knows no description)
        shopping.for_remember({t: (new.get("descriptions") or {}).get(t) or old.get(t) for t in new["items"]
                             if (new.get("descriptions") or {}).get(t) or old.get(t)})
        time.sleep(2)
    finally:
        pass
    return new


def shopping_tick_off(entity, ingredient, name=None):
    """Tick off the first open entry that matches the ingredient. -> ticked text or None."""
    import ingredients
    r = call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
    pending = (r.get("service_response") or {}).get(entity, {}).get("items", [])
    for e in pending:
        parts = ingredients.split(e["summary"])
        if any(t["name"] == ingredient for t in parts) or (name and e["summary"].lower() in name.lower()):
            call_service("todo", "update_item", {"entity_id": entity, "item": e["uid"], "status": "completed"})
            return e["summary"]
    return None
