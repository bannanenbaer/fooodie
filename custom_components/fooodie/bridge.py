# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The core's way into Home Assistant, in-process.

In the app the core talks to Home Assistant over the Supervisor's REST API (core/ha.py). Inside Home Assistant the same
paths are answered here – without a token and without the network. The core always runs in worker threads; every call
below hands its work to the event loop and waits for the answer there. It must never be called from the event loop
itself (that would wait for itself) – the core is only ever run through the executor or the worker pool.
"""

from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import Callable, Coroutine
from typing import Any

from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant, ServiceResponse, State, callback


class Stopped:
    """ha.bridge of the core once the integration stops (Gemini 3.2): a job that outlived the shutdown gets the error
    the core handles (BridgeError is in ha.ERRORS) – not an AttributeError on None, nor a call outside Home Assistant.
    ha.available() is False with it: nothing is asked any more, and no failure counts as a used-up AI quota."""
    stopped = True

    def call(self, path: str, data: Any = None, timeout: float = 30) -> Any:
        raise BridgeError("Fooodie is stopping")

    def service_until(self, domain: str, service: str, data: dict[str, Any], until: float) -> None:
        raise BridgeError("Fooodie is stopping")

    def versions(self) -> dict[str, str]:
        return {}

    def users(self) -> list[dict[str, Any]]:
        # “not known”, never an empty list: the core would remember for a minute that nobody is an admin – the
        # integration loaded again uses the same modules
        raise BridgeError("Fooodie is stopping")

    def voice(self, triggers: dict | None) -> None:
        return None


class BridgeError(Exception):
    """A path the integration does not answer."""


def _state(s: State) -> dict[str, Any]:
    return {"entity_id": s.entity_id, "state": s.state, "attributes": dict(s.attributes),
            "last_changed": s.last_changed.isoformat(), "last_updated": s.last_updated.isoformat()}


class Bridge:
    """ha.bridge of the core: call(path, data, timeout), versions(), users(), voice(triggers)."""
    stopped = False

    def __init__(self, hass: HomeAssistant, version: str, voice: Callable[[dict | None], None]) -> None:
        self.hass = hass
        self.version = version
        self._voice = voice

    def _wait(self, coro: Coroutine[Any, Any, Any], timeout: float) -> Any:
        if getattr(self.hass, "loop_thread_id", None) == threading.get_ident():
            coro.close()
            raise RuntimeError("Fooodie bridge called from the event loop")
        return asyncio.run_coroutine_threadsafe(coro, self.hass.loop).result(timeout)

    def call(self, path: str, data: Any = None, timeout: float = 30) -> Any:
        """The REST paths the core uses: /services[/domain/service[?return_response]], /states[/entity], /config,
        /config/config_entries/entry?domain=…."""
        hass = self.hass
        p, _sep, query = path.partition("?")
        parts = [x for x in p.split("/") if x]
        if parts[:1] == ["services"] and len(parts) == 3:
            domain, service = parts[1], parts[2]
            answer = "return_response" in query

            async def run() -> Any:
                r: ServiceResponse = await hass.services.async_call(domain, service, dict(data or {}), blocking=True,
                                                                    return_response=answer)
                return {"changed_states": [], "service_response": r} if answer else []
            return self._wait(run(), max(timeout, 30))
        if parts == ["events", "fooodie_cooking_step"]:
            async def fire() -> dict[str, str]:
                hass.bus.async_fire(parts[1], dict(data or {}))
                return {"message": "Event fired"}
            return self._wait(fire(), timeout)
        if parts == ["services"]:
            async def services() -> list[dict[str, Any]]:
                return [{"domain": d, "services": {s: {} for s in v}} for d, v in hass.services.async_services().items()]
            return self._wait(services(), timeout)
        if parts == ["config", "config_entries", "entry"]:   # an integration's entries (shopping at retailers)
            domain = dict(x.partition("=")[::2] for x in query.split("&") if x).get("domain", "")

            async def entries() -> list[dict[str, Any]]:
                return [{"entry_id": e.entry_id, "domain": e.domain, "state": e.state.value}
                        for e in hass.config_entries.async_entries(domain)]
            return self._wait(entries(), timeout)
        if parts == ["config"]:
            async def config() -> dict[str, Any]:
                return hass.config.as_dict()
            return self._wait(config(), timeout)
        if parts == ["states"]:
            async def states() -> list[dict[str, Any]]:
                return [_state(s) for s in hass.states.async_all()]
            return self._wait(states(), timeout)
        if parts[:1] == ["states"] and len(parts) == 2:
            entity_id = parts[1]
            if data is not None:          # the core's own sensor (planning round on the TV)
                async def write() -> dict[str, Any] | None:
                    hass.states.async_set(entity_id, data.get("state"), data.get("attributes") or {})
                    s = hass.states.get(entity_id)
                    return _state(s) if s else None
                return self._wait(write(), timeout)

            async def read() -> dict[str, Any] | None:
                s = hass.states.get(entity_id)
                return _state(s) if s else None
            return self._wait(read(), timeout)
        raise BridgeError("Not available in the Fooodie integration: %s" % p)

    def service_until(self, domain: str, service: str, data: dict[str, Any], until: float) -> None:
        """A service that is withdrawn at this time.monotonic() (TimeoutError), unless on its way to the device."""
        async def run() -> None:
            # asked in the event loop: it may have been busy, or the caller held up on the way – then it is not begun
            left = until - time.monotonic()
            if left <= 0:
                raise TimeoutError
            async with asyncio.timeout(left):
                await self.hass.services.async_call(domain, service, dict(data), blocking=True)
        self._wait(run(), max(0.0, until - time.monotonic()) + 1)

    def versions(self) -> dict[str, str]:
        return {"version": self.version, "ha_version": HA_VERSION}

    def users(self) -> list[dict[str, Any]]:
        """Home Assistant users as config/auth/list gives them (the core decides who is a real person, who an admin)."""
        async def run() -> list[dict[str, Any]]:
            return [{"id": u.id, "name": u.name, "is_owner": u.is_owner, "is_admin": u.is_admin, "is_active": u.is_active,
                     "system_generated": u.system_generated, "group_ids": [g.id for g in u.groups]}
                    for u in await self.hass.auth.async_get_users()]
        return self._wait(run(), 30)

    def voice(self, triggers: dict | None) -> None:
        """Register the voice assistant's sentence triggers ({intent: [sentences]}) – or remove them (None)."""
        @callback
        def run() -> None:
            self._voice(triggers)
        self.hass.loop.call_soon_threadsafe(run)
