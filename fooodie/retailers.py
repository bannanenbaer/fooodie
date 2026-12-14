# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Shopping at retailers: Fooodie puts the shopping list into a retailer's cart – through Home Assistant only.

Fooodie calls nothing but the cart action of an installed Home Assistant integration (for example picnic.add_product),
todo.add_item on a to-do list, or the one script an admin chose. It holds no retailer code, no unofficial API and no
retailer credentials, and it never orders, pays or books a delivery slot – even where an integration could. Buying
always stays with the person, in the retailer's app. For now the feature is offered in Germany only (the country set
in Home Assistant).

Adding a retailer is one entry in RETAILERS. For later (architecture only, nothing of it is built): a retailer that
offers an OFFICIAL customer API key could become a kind of its own – only the retailer's official key, with cart
rights only (no ordering or paying), entered by an admin only, stored like the other secrets (settings type
"secret", never sent to the card or the browser). As long as no retailer offers such a key there is no such kind and
no field for it.
"""
import re
import time
from typing import Any
import ha
import runtime
from i18n import _

# kind "integration": an installed HA integration with a cart action (actions: the first one it offers is used);
# "todo": a to-do list in HA (e.g. Bring!); "script": a script an admin chose, called with the item list.
# install: how to get the integration – only for official HA integrations (Home Assistant's own “add integration”).
RETAILERS: list[dict[str, Any]] = [
    {"id": "picnic", "name": "Picnic", "kind": "integration", "domain": "picnic", "actions": ("add_product",),
     "countries": ("DE",), "install": "/_my_redirect/config_flow_start?domain=picnic"},
    # no HA integration for these in Germany yet: offered as soon as one with a cart action is installed
    {"id": "knuspr", "name": "Knuspr", "kind": "integration", "domain": "knuspr", "actions": ("add_to_cart", "add_product"),
     "countries": ("DE",)},
    {"id": "rewe", "name": "REWE", "kind": "integration", "domain": "rewe", "actions": ("add_to_cart", "add_product"),
     "countries": ("DE",)},
    {"id": "flink", "name": "Flink", "kind": "integration", "domain": "flink", "actions": ("add_to_cart", "add_product"),
     "countries": ("DE",)},
    {"id": "todo", "name": "", "kind": "todo", "countries": ("DE",)},
    {"id": "script", "name": "", "kind": "script", "countries": ("DE",)},
]
IDS = [r["id"] for r in RETAILERS]
SCRIPT = re.compile(r"^script\.[a-z0-9_]{1,200}$")

_country: dict[str, Any] = {"ts": 0.0, "value": ""}


def country():
    """The country set in Home Assistant (Settings → System → General), e.g. "DE"; "" when HA does not tell."""
    if time.time() - _country["ts"] > 300:
        _country["value"] = ""
        with runtime.keep_going():
            _country["value"] = str((ha.call("/config", timeout=10) or {}).get("country") or "").upper() if ha.available() else ""
        _country["ts"] = time.time()
    return _country["value"]


def offered():
    """Whether shopping at retailers is offered at all: in a country one of them serves (for now: Germany)."""
    return any(country() in r["countries"] for r in RETAILERS)


def name(r):
    """The name shown for a retailer; to-do list and script get a translated one."""
    return r["name"] or {"todo": _("To-do list in Home Assistant"), "script": _("Own script")}[r["kind"]]


def _services():
    return {d.get("domain"): set((d.get("services") or {}).keys()) for d in ha.call("/services", timeout=10) or []}


def _entries(domain):
    """The integration's config entries in HA: [(entry_id, state)] – “loaded” means signed in and running."""
    entries = ha.call("/config/config_entries/entry?domain=%s" % domain, timeout=10) or []
    return [(str(e.get("entry_id") or ""), str(e.get("state") or "")) for e in entries if isinstance(e, dict)]


def _states():
    return {z.get("entity_id") for z in ha.call("/states", timeout=10) or []}


def status(values):
    """Every retailer with its state for these settings: [{id, name, kind, enabled, state, install?}].
    state: "ok" (ready to fill the cart), "region" (not served in this country), "missing" (integration not
    installed), "signed_out" (installed, but not signed in or not running), "not_set" (no list or script chosen),
    "unreachable" (Home Assistant did not answer)."""
    enabled = set(values.get("retailers") or [])
    here = country()
    try:
        services = _services() if ha.available() else {}
        states = _states() if ha.available() else set()
        reachable = ha.available()
    except ha.ERRORS:
        services, states, reachable = {}, set(), False
    out = []
    for r in RETAILERS:
        item = {"id": r["id"], "name": name(r), "kind": r["kind"], "enabled": r["id"] in enabled}
        if here not in r["countries"]:
            item["state"] = "region"
        elif not reachable:
            item["state"] = "unreachable"
        elif r["kind"] == "integration":
            item["state"] = _integration_state(r, services)
            if item["state"] == "missing" and r.get("install"):
                item["install"] = r["install"]
        elif r["kind"] == "todo":
            item["state"] = "ok" if values.get("retailer_todo") in states else "not_set"
        else:
            item["state"] = "ok" if values.get("retailer_script") in states else "not_set"
        out.append(item)
    return out


def _integration_state(r, services):
    if not any(a in services.get(r["domain"], ()) for a in r["actions"]):
        return "missing"
    try:
        entries = _entries(r["domain"])
    except ha.ERRORS:                          # the entries could not be read: the action is there, try it
        return "ok"
    if not entries:
        return "missing"
    return "ok" if any(state == "loaded" for _id, state in entries) else "signed_out"


def check_choice(value):
    """Setting “retailers”: only known retailers, each once, in the order of RETAILERS."""
    chosen = {str(x) for x in (value or [])}
    unknown = chosen - set(IDS)
    if unknown:
        raise ValueError(_("Unknown retailer: %s") % ", ".join(sorted(unknown)))
    return [i for i in IDS if i in chosen]


def check_script(value):
    """Setting “retailer_script”: a script only (script.…) – never another action; empty = none."""
    v = str(value or "").strip()
    if v and not SCRIPT.match(v):
        raise ValueError(_("Only a script (script.…) can be chosen."))
    return v
