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
import math
import re
import threading
import time
from typing import Any
import db
import ha
import ingredients
import runtime
from i18n import _

# kind "integration": an installed HA integration with a cart action (actions: the first one it offers is used);
# "todo": a to-do list in HA (e.g. Bring!); "script": a script an admin chose, called with the item list.
# install: how to get the integration – only for official HA integrations (Home Assistant's own “add integration”).
RETAILERS: list[dict[str, Any]] = [
    {"id": "picnic", "name": "Picnic", "kind": "integration", "domain": "picnic", "actions": ("add_product",),
     "countries": ("DE",), "install": "/_my_redirect/config_flow_start?domain=picnic", "needs_entry": True},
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


def _services(ask=None):
    answer = ask("/services") if ask else ha.call("/services", timeout=10)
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


def status(values, ask=None, only_enabled=False):
    """Every retailer (only_enabled: those switched on, the others are not looked up) with its state for these settings:
    [{id, name, kind, enabled, state, install?}]. ask: reads a path of Home Assistant (the settings form keeps its answers).
    state: "ok" (ready to fill the cart), "region" (not served in this country), "missing" (integration not
    installed), "signed_out" (installed, but the sign-in failed), "starting" (not running right now, Home Assistant
    tries again), "disabled" (the integration's entry is switched off), "not_set" (no list or script chosen, or it is
    gone), "unreachable" (Home Assistant did not answer)."""
    enabled = set(values.get("retailers") or [])
    wanted = [r for r in RETAILERS if r["id"] in enabled or not only_enabled]
    if not wanted:
        return []
    here = country()
    try:
        services = _services(ask) if ha.available() else None
    except ha.ERRORS:
        services = None
    out = []
    for r in wanted:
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
        return "ok" if has_action else "unreachable"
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


def check_destination(todo, shopping_list):
    """The to-do destination and the shopping list as they will be after a save: never the same list – its lines would
    come back onto it and go again at every press."""
    if todo and todo == (shopping_list or "").strip():
        raise ValueError(_own_list_message())


def own_list():
    return (runtime.get("FOOODIE_LIST") or "").strip()


def _own_list_message():
    return _("The shopping list itself cannot be the destination – choose another list.")


def check_script(value):
    """Setting “retailer_script”: a script only (script.…) – never another action; empty = none."""
    v = str(value or "").strip()
    if v and not SCRIPT.match(v):
        raise ValueError(_("Only a script (script.…) can be chosen."))
    return v


# ---- putting the shopping list into the cart

MAX_ITEMS = 100                              # one press; a longer list is sent in parts
DEADLINE = 120                               # seconds for one press: what is left is reported, not sent
LOCK_WAIT = 5                                # seconds a second press waits for a send that runs
# units that are packages a retailer sells as such: their number is the number to put in the cart. Not “Stück”: pieces
# are not packs (Picnic's “Bananen” is a pack of 5 – “2 Bananen” as 2 would put 10 into the cart)
PACKAGES = {"Dose", "Packung", "Päckchen", "Glas", "Becher", "Bund", "Flasche", "Beutel", "Tüte", "Netz", "Kopf",
            "Stange", "Schale", "Tafel", "Rolle", "Paket", "Kiste", "Würfel"}
# packs the ingredient parser keeps no unit for (it reads them as part of the name): “2 Flaschen Wasser”, “2 heads lettuce”
_PACK_WORDS = ("flaschen?|tafeln?|netze?|pakete?|kisten?|schalen?|k[oö]pfe?|"                         # de
               "bottles?|bars?|nets?|packets?|crates?|trays?|punnets?|heads?|"                      # en
               "botellas?|tabletas?|mallas?|paquetes?|cajas?|bandejas?|"                            # es
               "bouteilles?|tablettes?|paquets?|caisses?|barquettes?|"  # fr (not “filets”: fillets of meat or fish)
               "bottiglie|bottiglia|tavolette|tavoletta|reti|rete|pacchi|pacco|casse|cassa|vaschette|vaschetta|cespi|cespo|"  # it
               "flessen|fles|repen|reep|netten|net|pakketten|pakket|kratten|krat|bakjes|bakje|kroppen|krop")  # nl
# the amount in front in any form the parser reads (“2”, “2-3”, “1,5”, “1 ½”); the parser gives its value
_PACKED = re.compile(r"^\d[\d.,/½¼¾ –-]{0,10}?\s*(?:" + _PACK_WORDS + r")\.? (?:(?:of|de|di|van) |d['’])?(\S.*)$", re.I)
_send_lock = threading.Lock()
_tried: dict[str, dict[str, float]] = {}        # marker -> {line that was not found: when it was tried}
_ticked: dict[str, float] = {}                  # line seen ticked off -> when that look at the list began
_send_read = {"ts": 0.0}                        # when the running send had read the list


class Error(Exception):
    """A send that cannot run (not offered, retailer off or not ready) – the message is for the person."""


def package(text):
    """A shopping-list line -> (what to search for, how many to put in the cart, whether to check the amount).
    “2 Dosen Tomaten” -> (“Tomaten”, 2, False) and “Toastbrot 3x” -> (“Toastbrot”, 3, False): packs, counted as such;
    “3 Eier”, “500 g Mehl”, “1,5 l Milch” -> (“Eier”, 1, True): pieces, weights and volumes are no packs – the retailer
    picks the pack size, so one goes into the cart and the amount needs a look; “1 Gurke” -> (“Gurke”, 1, False)."""
    text = str(text or "").strip()
    times = re.search(r"\s(\d{1,3})\s*[x×]$", text)            # “Toastbrot 3x”
    if times:
        text = text[:times.start()].strip()
    parts = ingredients.split(text)
    if len(parts) > 1:                                          # “Salz und Pfeffer”: one line, searched as it is
        return text[:120], 1, True
    found = (parts or [{}])[0]
    # bounded, one space each (regex run time, as in ingredients.py)
    packed = None if times or not found.get("amount") else _PACKED.match(" ".join(text[:400].split()))
    if packed:                                                  # “2 Flaschen Wasser”: packs, counted as such
        return packed.group(1).strip()[:120], max(1, min(math.ceil(found["amount"]), 99)), False
    count = int(times.group(1)) if times else found.get("amount")
    word = found.get("mz") if (count or 0) > 1 and found.get("mz") else found.get("display")
    what = str(found.get("frozen") or word or text).strip()[:120] or text[:120]
    unit = found.get("unit")
    if times:
        return what, max(1, min(count, 99)), False
    if count is None:
        return what, 1, False
    if unit in PACKAGES:
        return what, max(1, min(math.ceil(count), 99)), False
    return what, 1, not (unit in (None, "Stück") and count <= 1)       # one piece is one product


def marker(retailer_id, values):
    """Under which name the sent lines are remembered: the retailer – with its list or script, so a new destination
    starts empty (a line in the old list is not in the new one)."""
    if retailer_id == "todo":
        return "todo:" + str(values.get("retailer_todo") or "")
    if retailer_id == "script":
        return "script:" + str(values.get("retailer_script") or "")
    return retailer_id


def line_key(text: str) -> str:
    """A line of the shopping list as it is recognised again: its text, case and spaces ignored."""
    return " ".join(text.split()).casefold()


def ticked(line: str, looked: float) -> None:
    """A line (line_key) seen ticked off by a look at the list that began at looked: added later it is a new purchase.
    Marks set since then belong to a line sent after that."""
    _ticked[line] = looked
    db.run("DELETE FROM retailer_sent WHERE (item=? OR substr(item, 1, ?)=?) AND ts<=?",
           line, len(line) + 1, line + "\n", looked)


def _in_turn(key: str, lines: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """What was tried longest ago or never comes first: 100 lines that were not found do not hold up line 101."""
    open_now = {k for k, _text in lines}
    tried = _tried[key] = {k: ts for k, ts in _tried.get(key, {}).items() if k in open_now}
    return sorted(lines, key=lambda line: tried.get(line[0], 0))


def sent_items(key):
    """The keys of the shopping-list entries already put into this cart (see marker)."""
    return {r["item"] for r in db.rows("SELECT item FROM retailer_sent WHERE retailer=?", key)}


def _timed_out(e):
    """Whether Home Assistant took too long – the item may still have landed in the cart."""
    return isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError)


def send(retailer_id, read_entries, again=False):
    """Put the shopping list into the cart of this retailer – only through its Home Assistant action, only the cart.
    read_entries() -> [(key, text)]: the open lines with their key (api.open_shopping_entries), read inside the lock
    (the newest list). Entries sent before are left out unless again; one that is no longer on the list at a press, or
    was seen ticked off meanwhile (ticked), is new when it comes back. Lines not found before come last.
    -> {retailer, items:[{text, what, amount, check, state}], left_out, more}; state: "found" (in the cart),
    "not_found" (the retailer had no such product), "sent" (handed to the list or script, which decides),
    "unclear" (Home Assistant took too long: check the cart), "not_sent" (the time for one press ran out).
    One send at a time: a second press while one runs waits for it."""
    values = {"retailers": _value("retailers"), "retailer_todo": _value("retailer_todo"), "retailer_script": _value("retailer_script")}
    r = next((x for x in RETAILERS if x["id"] == retailer_id), None)
    if r is None or not offered():
        raise Error(_("Shopping at retailers is not available here."))
    state = next(x for x in status(values) if x["id"] == retailer_id)
    if not state["enabled"]:
        raise Error(_("%s is switched off in the settings.") % name(r))
    if state["state"] != "ok":
        raise Error(_("%s is not ready – see Settings → Shopping.") % name(r))
    target, key = _target(r, values), marker(retailer_id, values)
    # a second press waits a moment, not for the whole send: it holds one of Home Assistant's shared threads
    if not _send_lock.acquire(timeout=LOCK_WAIT):
        raise Error(_("The shopping list is being sent already – try again in a moment."))
    try:
        try:
            entries = list({str(k): str(v).strip() for k, v in read_entries() if str(v).strip()}.items())
        except ha.ERRORS:
            raise Error(_("The shopping list in Home Assistant could not be read.")) from None
        _ticked.clear()
        _send_read["ts"] = time.time()
        if again:                                         # send everything once more: start over (in parts, as usual)
            db.run("DELETE FROM retailer_sent WHERE retailer=?", key)
            _tried.pop(key, None)
        known = sent_items(key)
        for gone in known - {k for k, _v in entries}:     # no longer on the list: forgotten
            db.run("DELETE FROM retailer_sent WHERE item=? AND retailer=?", gone, key)
        before = known
        todo = _in_turn(key, [(k, v) for k, v in entries if k not in before])
        out = _send_lines(r, target, todo[:MAX_ITEMS], key)
        return {"retailer": name(r), "items": out, "left_out": len(entries) - len(todo), "more": max(0, len(todo) - MAX_ITEMS)}
    finally:
        _send_lock.release()


def _value(key):
    import settings
    return settings.value(key)


def _target(r, values):
    """What one press calls, found once: (domain, action, fixed data). Only the retailer's cart action with the
    signed-in entry, the chosen to-do list, or the admin's stored script."""
    if r["kind"] == "todo":
        if values["retailer_todo"] == own_list():   # the shopping list was chosen as the list later on
            raise Error(_own_list_message())
        return "todo", "add_item", {"entity_id": values["retailer_todo"]}
    if r["kind"] == "script":                    # called as itself: Home Assistant answers when the script has run
        return "script", values["retailer_script"].split(".", 1)[1], {}
    try:
        action = next((a for a in r["actions"] if a in _services().get(r["domain"], ())), None)
    except ha.ERRORS:
        action = None
    try:
        entry = next((i for i, s in _entries(r["domain"]) if s == "loaded"), None)
    except ha.ERRORS:                             # unknown: fine for an integration that does not need it
        entry = None
    if not action or (r.get("needs_entry") and not entry):
        raise Error(_("%s is not ready – see Settings → Shopping.") % name(r))
    return r["domain"], action, {"config_entry_id": entry} if entry else {}


def _send_lines(r, target, lines, key):
    domain, action, fixed = target
    end = time.monotonic() + DEADLINE
    if r["kind"] == "script":                     # the script gets the whole list at once
        items = [dict(zip(("what", "amount", "check"), package(text), strict=True), text=text) for _k, text in lines]
        if not items:
            return []
        shown = _call(domain, action, {**fixed, "items": items}, "sent")
        for k, _text in lines:
            _remember(k, key, shown)
        return [{**x, "state": shown} for x in items]
    out = []
    for k, text in lines:
        what, amount, check = package(text)
        item = {"text": text, "what": what, "amount": amount, "check": check}
        if time.monotonic() > end:                   # the press took long enough: the rest next time
            item["state"] = "not_sent"
        elif r["kind"] == "todo":                      # the list (e.g. Bring!) takes the line as it is
            item["state"] = _call(domain, action, {**fixed, "item": text}, "sent")
        else:
            item["state"] = _call(domain, action, {**fixed, "product_name": what, "amount": amount}, "found")
        _remember(k, key, item["state"])
        out.append(item)
    return out


def _call(domain, action, data, success):
    try:
        ha.call_service(domain, action, data)
        return success
    # too slow: maybe in the cart; refused: the retailer had nothing. Any exception: in Home Assistant the retailer's
    # integration raises its own (Picnic: PicnicServiceException, a plain Exception) for a product it cannot find
    except Exception as e:
        return "unclear" if _timed_out(e) else "not_found"


def _remember(entry, key, shown):
    """In the cart (or maybe): not sent again by the next press. Not found: tried again, after the others."""
    if shown in ("found", "sent", "unclear"):
        with db.transaction():                    # a look at the list ends before or after this, never in between
            # ticked off while this ran: a new line of it is a new purchase
            if _ticked.get(entry.split("\n")[0], 0) <= _send_read["ts"]:
                db.run("INSERT OR REPLACE INTO retailer_sent VALUES (?,?,?)", entry, key, _send_read["ts"])
    elif shown == "not_found":
        _tried.setdefault(key, {})[entry] = time.monotonic()
