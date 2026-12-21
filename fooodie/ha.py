# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Access to Home Assistant: through the Supervisor in the app (homeassistant_api: true), in-process in the integration.

The integration sets `bridge` to an object with call(path, data, timeout), versions(), users() and voice(triggers):
the same REST paths are then answered by Home Assistant itself, without a token and without the network."""
import contextlib
import http.client
import json
import re
import time
import urllib.request
import runtime

URL = runtime.get("HA_URL", "http://supervisor/core/api")
bridge = None
# What a call to Home Assistant can raise: network and HTTP errors, an answer that is no JSON. The integration adds
# Home Assistant's own errors when it sets the bridge.
ERRORS = (OSError, ValueError, http.client.HTTPException)


def token():
    return runtime.get("SUPERVISOR_TOKEN", "")


def available():
    return bridge is not None or bool(token())


def call(path, data=None, timeout=30):
    if bridge is not None:
        return bridge.call(path, data, timeout)
    req = urllib.request.Request(URL + path, json.dumps(data).encode() if data is not None else None,
                                 {"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read().decode()
    return json.loads(b) if b else None


def call_service(domain, service, data=None, answer=False):
    return call("/services/%s/%s%s" % (domain, service, "?return_response" if answer else ""), data or {})


def fire_event(event_type, data=None):
    """Publish an internal Home Assistant event (for example a voice cooking step)."""
    return call("/events/" + event_type, data or {})


EINKAUFSLISTE = "einkaufsliste"


def external_items():
    """Open entries exposed by the optional Einkaufsliste integration."""
    result = call_service(EINKAUFSLISTE, "get_items", {"status": "open"}, answer=True) or {}
    response = result.get("service_response") or result
    return response.get("items", [])


def external_label(item):
    quantity = str(item.get("quantity") or "").strip()
    name = str(item.get("name") or "").strip()
    return (quantity + " " + name).strip()


def add_shopping_item(entity, name):
    """Add a barcode/manual entry to either supported shopping list."""
    if entity == EINKAUFSLISTE:
        return call_service(EINKAUFSLISTE, "add_item", {"name": name, "added_by": "Fooodie"})
    return call_service("todo", "add_item", {"entity_id": entity, "item": name})


_versions: dict[str, str] = {}


def _version(text):
    """Only a plain version number (digits, letters, dots, dashes) – nothing else leaves the app in a bug report."""
    return text if isinstance(text, str) and re.fullmatch(r"[0-9A-Za-z.+-]{1,24}", text) else ""


def versions():
    """Fooodie and Home Assistant version for the “Report a bug” form – read once from the Supervisor, empty outside HA."""
    if bridge is not None:
        return {k: _version(v) for k, v in bridge.versions().items()}
    if available() and not _versions.get("version"):
        try:
            req = urllib.request.Request("http://supervisor/addons/self/info", headers={"Authorization": "Bearer " + token()})
            with urllib.request.urlopen(req, timeout=10) as r:
                _versions["version"] = _version((json.loads(r.read()).get("data") or {}).get("version"))
        except ERRORS:
            pass
    if available() and not _versions.get("ha_version"):      # each one on its own: one failing does not block the other
        try:
            _versions["ha_version"] = _version((call("/config", timeout=10) or {}).get("version"))
        except ERRORS:
            pass
    return {"version": _versions.get("version") or "", "ha_version": _versions.get("ha_version") or ""}


def host_addresses():
    """IPv4 addresses of the Home Assistant host (Supervisor network info) – for finding printers. Empty outside the app."""
    if bridge is not None or not available():
        return []
    import printer

    def call():
        req = urllib.request.Request("http://supervisor/network/info", headers={"Authorization": "Bearer " + token()})
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    return printer.supervisor_addresses(call)


def state(entity_id):
    try:
        return call("/states/" + entity_id)
    except ERRORS:
        return None


def shopping_list_new(entity, items, written=lambda text: None):
    """Replace HA to-do entries or add missing ingredients to the shared Einkaufsliste. written(text): called for each
    entry of the new list once it is on the list."""
    if entity == EINKAUFSLISTE:
        pending = external_items()
        new = items([external_label(item) for item in pending if external_label(item)])
        # Keep entries created outside Fooodie intact. The external service API mutates by name, not stable IDs.
        present = {value for item in pending for value in (str(item.get("name") or "").strip().casefold(),
                                                            external_label(item).casefold()) if value}
        for text in new["items"]:
            if text.strip().casefold() not in present:
                call_service(EINKAUFSLISTE, "add_item", {"name": text, "added_by": "Fooodie"})
            written(text)
        return new
    r = call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
    pending = (r.get("service_response") or {}).get(entity, {}).get("items", [])
    import shopping
    old = dict(shopping.for_remembered())                      # do not lose the “for …” of entries that are already on it
    old.update({e["summary"]: e.get("description") for e in pending if e.get("description")})
    z = state(entity) or {}
    can_description = bool(int((z.get("attributes") or {}).get("supported_features") or 0) & 64)   # TodoListEntityFeature.SET_DESCRIPTION
    new = items([e["summary"] for e in pending])
    # the list is replaced as a whole (removed, then written in shop order); a write failing half-way puts back what was
    # removed and is not on it again – entries of someone else included (written: what is on it already)
    if pending:
        call_service("todo", "remove_item", {"entity_id": entity, "item": [e["uid"] for e in pending]})
    on: list[str] = []
    t = None
    try:
        for t in new["items"]:
            d = {"entity_id": entity, "item": t}
            desc = (new.get("descriptions") or {}).get(t) or old.get(t)
            if desc and can_description:
                d["description"] = desc          # “for Kassler mit Sauerkraut” – small below the entry (only if the list supports it)
            call_service("todo", "add_item", d)
            on.append(t)
            written(t)
    except Exception as e:               # whatever failed (a remote list's error too): put back, then report it
        # after a timeout the entry may have arrived all the same
        _restore(entity, pending, on, t if isinstance(e, TimeoutError) else None, new["items"], old, can_description)
        raise
    # for the printout the app remembers the mapping itself (the simple HA shopping list knows no description)
    shopping.for_remember({t: (new.get("descriptions") or {}).get(t) or old.get(t) for t in new["items"]
                         if (new.get("descriptions") or {}).get(t) or old.get(t)})
    time.sleep(2)
    return new


def _restore(entity, pending, on, tried, wanted, old, can_description):
    """After a write that failed half-way: the removed entries back on the list, as they were – those meant to stay
    (an entry or ingredient of the new list; a renamed one stays away) that are not on it now. What is on it now is read
    again from Home Assistant (an entry that timed out may have arrived all the same – Codex 2); only if that cannot be
    read, the entries written and the one that timed out (tried) count. Not put back: one whose ingredients are all on
    the list already (“Milch: 2 l” there, “Milch: 1 l” put back would count twice). Best effort: the first restore that
    fails ends it (Home Assistant not answering), the rest is lost as before."""
    import ingredients

    def names(text):
        return {x["name"] for x in ingredients.split(text)}
    with contextlib.suppress(Exception):        # never instead of the error that is reported
        there = _open_items(entity)
        if there is None:
            there = on + ([tried] if tried else [])
        present = {x.strip().casefold() for x in there}
        covered = set().union(*(names(x) for x in there))
        meant = set().union(*(names(x) for x in wanted))
        for e in pending:
            text, n = e["summary"], names(e["summary"])
            if text.strip().casefold() in present or not (text in wanted or n & meant) or (n and n <= covered):
                continue
            d = {"entity_id": entity, "item": text}
            desc = e.get("description") or old.get(text)
            if desc and can_description:
                d["description"] = desc
            call_service("todo", "add_item", d)


def _open_items(entity):
    """The open entries of a To-do list as Home Assistant has them now, or None when it does not answer."""
    with contextlib.suppress(Exception):
        r = call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
        return [x["summary"] for x in (r.get("service_response") or {}).get(entity, {}).get("items", [])]
    return None


def _name_matches(entry, name):
    """Does a list entry stand for the scanned product? Whole words only, so "Ei" does not tick off "Weizenmehl";
    a word of four letters or more may end a compound ("Milch" -> "Vollmilch")."""
    entry, name = (entry or "").strip().casefold(), (name or "").casefold()
    if not entry or not name:
        return False
    if re.search(r"\W", entry):          # several words or "Coca-Cola": the whole entry, not one token
        return re.search(r"(?<!\w)" + re.escape(entry) + r"(?!\w)", name) is not None
    return any(w == entry or (len(entry) >= 4 and w.endswith(entry)) for w in re.findall(r"\w+", name))


def shopping_rename(entity, old, new):
    """Only for the Einkaufsliste integration: its entries are changed by name, so a renamed entry is ticked off
    and the new name added (the HA to-do lists are rewritten as a whole by shopping_list_new). The new entry comes
    first: if adding fails, the old one stays open."""
    if old == new:
        return
    found = next((item for item in external_items()
                  if external_label(item) == old or str(item.get("name") or "").strip() == old), None)
    call_service(EINKAUFSLISTE, "add_item", {"name": new, "added_by": "Fooodie"})
    # the same name (“1 l Milch” -> “Milch”) and nothing else that tells them apart: the Einkaufsliste merges the new entry
    # into the old one (same name, note, for whom and store) – ticking off by name would close the renamed entry, so the
    # old one stays (it now is the new one). With a note, a person or a store it adds a second entry: the old one closes.
    if found is None:
        return
    merged = (str(found["name"]).strip().casefold() == new.strip().casefold()
              and not any(found.get(k) for k in ("note", "for_whom", "store")))
    if not merged:
        data = {"name": found["name"]}
        if found.get("store"):
            data["store"] = found["store"]
        call_service(EINKAUFSLISTE, "check_item", data)


def shopping_tick_off(entity, ingredient, name=None):
    """Tick off the first open entry that matches the ingredient. -> ticked text or None."""
    import ingredients
    if entity == EINKAUFSLISTE:
        for item in external_items():
            label = external_label(item)
            parts = ingredients.split(label)
            if any(t["name"] == ingredient for t in parts) or _name_matches(label, name):
                data = {"name": item["name"]}
                if item.get("store"):
                    data["store"] = item["store"]
                call_service(EINKAUFSLISTE, "check_item", data)
                return label
        return None
    r = call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
    pending = (r.get("service_response") or {}).get(entity, {}).get("items", [])
    for e in pending:
        parts = ingredients.split(e["summary"])
        if any(t["name"] == ingredient for t in parts) or _name_matches(e["summary"], name):
            call_service("todo", "update_item", {"entity_id": entity, "item": e["uid"], "status": "completed"})
            return e["summary"]
    return None
