# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Access to Home Assistant: through the Supervisor in the app (homeassistant_api: true), in-process in the integration.

The integration sets `bridge` to an object with call(path, data, timeout), versions(), users() and voice(triggers):
the same REST paths are then answered by Home Assistant itself, without a token and without the network."""
import contextlib
import sqlite3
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
        added: list[str] = []
        try:
            for text in new["items"]:
                if text.strip().casefold() not in present:
                    added.append(text)           # before the call: one that times out may have arrived all the same
                    call_service(EINKAUFSLISTE, "add_item", {"name": text, "added_by": "Fooodie"})
                written(text)
        except Exception:                # the list as before (the app keeps nothing of it either – shopping.deferred)
            _check_off_new(pending, added)
            raise
        return new
    r = call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
    pending = (r.get("service_response") or {}).get(entity, {}).get("items", [])
    import shopping
    old = dict(shopping.for_remembered())                      # do not lose the “for …” of entries that are already on it
    old.update({e["summary"]: e.get("description") for e in pending if e.get("description")})
    z = state(entity) or {}
    can_description = bool(int((z.get("attributes") or {}).get("supported_features") or 0) & 64)   # TodoListEntityFeature.SET_DESCRIPTION
    new = items([e["summary"] for e in pending])
    # the new entries go on first, in shop order, and only then the old ones come off (Copilot, Codex 2): a failure never
    # leaves less on the list than before. An old entry with the same text as a new one goes too – sorting needs the new
    # order. A failure half-way takes the new ones off again (the app keeps nothing of them either: shopping.deferred)
    on: list[str] = []
    t = None
    removing: list[str] = []
    try:
        for t in new["items"]:
            d = {"entity_id": entity, "item": t}
            desc = (new.get("descriptions") or {}).get(t) or old.get(t)
            if desc and can_description:
                d["description"] = desc          # “for Kassler mit Sauerkraut” – small below the entry (only if the list supports it)
            call_service("todo", "add_item", d)
            on.append(t)
            t = None
            written(on[-1])
        if pending:
            removing = _outdated(entity, pending, on)
            if removing:
                call_service("todo", "remove_item", {"entity_id": entity, "item": removing})
    except Exception:                    # whatever failed (a remote list's error too): the list as before, then report it
        # (not on KeyboardInterrupt/SystemExit: shutting down, the list may stay with more on it – never less)
        # the removal itself failed (a timeout may still be carried out later): the new entries stay (Copilot)
        _roll_back(entity, pending, [] if removing else on, removing, old, can_description)
        raise
    # for the printout the app remembers the mapping itself (the simple HA shopping list knows no description)
    with contextlib.suppress(sqlite3.Error):        # the list is written: a failing note of “for …” must not undo it
        shopping.for_remember({t: (new.get("descriptions") or {}).get(t) or old.get(t) for t in new["items"]
                               if (new.get("descriptions") or {}).get(t) or old.get(t)})
    time.sleep(2)
    return new


def _outdated(entity, pending, on):
    """The old entries to take off once the new ones are on: read again – a list that merges an added entry into one of
    the same name (Bring!, the Einkaufsliste) keeps the old one's uid, which must stay then. An old entry goes when its
    text is not in the new list; of one that is, only as many old ones stay as the new list wants and has no new copy
    of (an old duplicate goes). Not readable again: no new copy is counted – more on the list, never less."""
    from collections import Counter
    there = _open_entries(entity)
    before = {e["uid"] for e in pending}
    copies = Counter(e["summary"] for e in (there or []) if e["uid"] not in before)
    still = None if there is None else {e["uid"] for e in there}
    want = Counter(on)
    kept: Counter = Counter()
    off = []
    for e in pending:
        s = e["summary"]
        if still is not None and e["uid"] not in still:
            continue                 # ticked off or deleted by someone meanwhile: not this write's to remove (Copilot)
        if kept[s] < max(0, want[s] - copies[s]):
            kept[s] += 1
        else:
            off.append(e["uid"])
    return off


def _roll_back(entity, pending, on, removing, old, can_description):
    """After a write that failed half-way: the list as it was before – never less on it (Copilot on #202). Read again
    first; when Home Assistant does not answer, nothing more is done. Then, in this order:
    1. an old entry this write tried to take off (removing) and that is gone goes back, with its note – not one someone
       else ticked off or deleted meanwhile (it was not in removing);
    2. only once every one is back: as many entries of each text this write added (on) come off again – only those
       that were not on the list before. One whose add failed is left (it may have arrived, or be someone else's
       entry of the same text: rather once more on the list than one less).
    A failure on the way ends it there (best effort, never instead of the reported error): an old entry not put back
    keeps the new ones on the list."""
    from collections import Counter
    with contextlib.suppress(Exception):
        there = _open_entries(entity)
        if there is None:
            return
        still = {e["uid"] for e in there}
        for e in pending:
            if e["uid"] not in removing or e["uid"] in still:
                continue
            d = {"entity_id": entity, "item": e["summary"]}
            desc = e.get("description") or old.get(e["summary"])
            if desc and can_description:
                d["description"] = desc
            call_service("todo", "add_item", d)
        before = {e["uid"] for e in pending}
        ours = Counter(on)
        off = []
        for e in there:
            if e["uid"] not in before and ours[e["summary"]] > 0:
                ours[e["summary"]] -= 1
                off.append(e["uid"])
        if off:
            call_service("todo", "remove_item", {"entity_id": entity, "item": off})


def _check_off_new(pending, added):
    """Einkaufsliste after a write that failed half-way: check off the entries this write added (also the one whose
    add failed – it may have arrived) – only those whose name was on no open entry before (the integration merges an
    add into an entry of the same name: that one is someone's and stays), and only where exactly one open entry
    matches the text: two (someone added the same for another store meanwhile) are left alone. Read again first; each
    on its own, best effort."""
    with contextlib.suppress(Exception):
        names = {str(e.get("name") or "").strip().casefold() for e in pending}
        fresh = [i for i in external_items() if str(i.get("name") or "").strip().casefold() not in names]
        for text in dict.fromkeys(t.strip().casefold() for t in added):
            match = [i for i in fresh if text in (external_label(i).strip().casefold(), str(i.get("name") or "").strip().casefold())]
            if len(match) != 1:
                continue
            data = {"name": match[0]["name"]}
            if match[0].get("store"):
                data["store"] = match[0]["store"]
            with contextlib.suppress(Exception):
                call_service(EINKAUFSLISTE, "check_item", data)


def _open_entries(entity):
    """The open entries ({summary, uid}) of a To-do list as Home Assistant has them now, or None when it does not answer."""
    with contextlib.suppress(Exception):
        r = call_service("todo", "get_items", {"entity_id": entity, "status": "needs_action"}, answer=True)
        return [{"summary": x["summary"], "uid": x["uid"]}
                for x in (r.get("service_response") or {}).get(entity, {}).get("items", [])]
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
