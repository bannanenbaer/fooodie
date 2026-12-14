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
import threading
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
# a script of its own – not one of the script domain's actions (script.reload would reload every script)
SCRIPT = re.compile(r"^script\.(?!(?:reload|turn_on|turn_off|toggle)$)[a-z0-9_]{1,200}$")
TODO = re.compile(r"^todo\.[a-z0-9_]{1,200}$")

_country: dict[str, Any] = {"ts": 0.0, "value": "", "ok": False}
_country_lock = threading.Lock()


def country():
    """The country set in Home Assistant (Settings → System → General), e.g. "DE"; "" when HA does not tell. Asked
    again after 5 minutes – after 30 seconds when HA did not answer (it may still be starting)."""
    with _country_lock:
        if time.time() - _country["ts"] > (300 if _country["ok"] else 30):
            found, ok = "", False
            with runtime.keep_going():
                if ha.available():
                    answer = ha.call("/config", timeout=10)
                    if isinstance(answer, dict):         # an answer of another kind counts as none
                        found, ok = str(answer.get("country") or "").upper(), True
            _country.update(ts=time.time(), value=found or (_country["value"] if not ok else ""), ok=ok)
        return _country["value"]


def offered():
    """Whether shopping at retailers is offered at all: in a country one of them serves (for now: Germany)."""
    return any(country() in r["countries"] for r in RETAILERS)


def name(r):
    """The name shown for a retailer; to-do list and script get a translated one."""
    return r["name"] or {"todo": _("To-do list in Home Assistant"), "script": _("Own script")}[r["kind"]]


def _services():
    answer = ha.call("/services", timeout=10)
    if not isinstance(answer, list):
        raise ValueError("services: no list")
    return {d.get("domain"): set(d.get("services") or {}) for d in answer
            if isinstance(d, dict) and isinstance(d.get("services") or {}, dict)}


def _entries(domain):
    """The integration's config entries in HA: [(entry_id, state)] – “loaded” means signed in and running."""
    entries = ha.call("/config/config_entries/entry?domain=%s" % domain, timeout=10)
    if not isinstance(entries, list):                   # an answer of another kind: as if it could not be read
        raise ValueError("config entries: no list")
    return [(str(e.get("entry_id") or ""), str(e.get("state") or "")) for e in entries if isinstance(e, dict)]


def _exists(entity_id):
    """The chosen list or script is there and usable (not “unavailable” after its integration went away)."""
    found = ha.state(entity_id)
    return isinstance(found, dict) and found.get("state") not in ("unavailable", "unknown")


def status(values):
    """Every retailer with its state for these settings: [{id, name, kind, enabled, state, install?}].
    state: "ok" (ready to fill the cart), "region" (not served in this country), "missing" (integration not
    installed), "signed_out" (installed, but the sign-in failed), "starting" (not running right now, Home Assistant
    tries again), "disabled" (the integration's entry is switched off), "not_set" (no list or script chosen, or it is
    gone), "unreachable" (Home Assistant did not answer)."""
    enabled = set(values.get("retailers") or [])
    here = country()
    try:
        services = _services() if ha.available() else None
    except ha.ERRORS:
        services = None
    out = []
    for r in RETAILERS:
        item = {"id": r["id"], "name": name(r), "kind": r["kind"], "enabled": r["id"] in enabled}
        if here not in r["countries"]:
            item["state"] = "region"
        elif services is None:
            item["state"] = "unreachable"
        elif r["kind"] == "integration":
            item["state"] = _integration_state(r, services)
            if item["state"] == "missing" and r.get("install"):
                item["install"] = r["install"]
        else:
            chosen = values.get("retailer_todo" if r["kind"] == "todo" else "retailer_script") or ""
            item["state"] = "ok" if chosen and _exists(chosen) else "not_set"
        out.append(item)
    return out


# the state of an integration's entry -> the state shown (anything else: not running, as after a failed start)
ENTRY_STATES = {"loaded": "ok", "setup_error": "signed_out", "setup_retry": "starting", "setup_in_progress": "starting",
                "not_loaded": "disabled"}


def _integration_state(r, services):
    """The integration's entries decide; its action only shows it runs (a switched-off entry registers no action)."""
    has_action = any(a in services.get(r["domain"], ()) for a in r["actions"])
    try:
        entries = _entries(r["domain"])
    except ha.ERRORS:                          # the entries could not be read: the action decides
        return "ok" if has_action else "missing"
    if not entries:
        return "missing"
    shown = [ENTRY_STATES.get(state, "starting") for _id, state in entries]
    found = next((x for x in ("ok", "starting", "signed_out", "disabled") if x in shown), "starting")
    return "starting" if found == "ok" and not has_action else found


def check_choice(value):
    """Setting “retailers”: only known retailers, each once, in the order of RETAILERS."""
    chosen = {str(x) for x in (value or [])}
    unknown = chosen - set(IDS)
    if unknown:
        raise ValueError(_("Unknown retailer: %s") % ", ".join(sorted(unknown)))
    return [i for i in IDS if i in chosen]


def check_todo(value):
    """Setting “retailer_todo”: a to-do list (todo.…); empty = none."""
    v = str(value or "").strip()
    if v and not TODO.match(v):
        raise ValueError(_("Only a to-do list (todo.…) can be chosen."))
    return v


def check_script(value):
    """Setting “retailer_script”: a script only (script.…) – never another action; empty = none."""
    v = str(value or "").strip()
    if v and not SCRIPT.match(v):
        raise ValueError(_("Only a script (script.…) can be chosen."))
    return v
