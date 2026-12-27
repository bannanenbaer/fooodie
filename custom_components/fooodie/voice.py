# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Voice assistant (Assist): Fooodie's sentences as sentence triggers of Home Assistant's conversation agent.

The app creates an automation that calls rest_command; the integration registers the same sentences directly with the
default agent (they become trigger intents of Assist). A recognised sentence is answered by the core in the worker pool;
who speaks comes from the conversation itself (the logged-in user, or nobody for a voice satellite = the household).
"""

from __future__ import annotations

import asyncio
import itertools
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback

if TYPE_CHECKING:
    from .runner import Fooodie

_LOGGER = logging.getLogger(__name__)
NO_ANSWER = "Fooodie is not answering right now."
BUSY = "Fooodie is busy – try again in a moment."
PER_SPEAKER = 3                  # sentences of one user or voice satellite answered or waiting at once
WAITING = 20                     # … of all together: a script never puts an endless queue before the others

_NUMBER = itertools.count()


class Voice:
    """Holds the registered sentence triggers; set() replaces them (or removes them with None)."""

    def __init__(self, hass: HomeAssistant, fooodie: Fooodie) -> None:
        self.hass = hass
        self.fooodie = fooodie
        self._unsubs: list[CALLBACK_TYPE] = []
        self._open: dict[str, int] = {}          # speaker -> sentences not done yet (counted in the event loop only)

    @callback
    def set(self, triggers: dict[str, list[str]] | None) -> None:
        for u in self._unsubs:
            u()
        self._unsubs.clear()
        if not triggers:
            return
        try:
            from homeassistant.components.conversation.agent_manager import get_agent_manager
            manager = get_agent_manager(self.hass)
        except (ImportError, KeyError):   # Assist (conversation) is not set up in this Home Assistant
            _LOGGER.warning("Fooodie voice assistant: Home Assistant's conversation agent is not available")
            return
        for intent, sentences in triggers.items():
            self._unsubs.append(manager.register_trigger(sentences=sentences, trigger_callback=self._callback(intent)))

    def _callback(self, intent: str) -> Any:
        async def answer(user_input: Any, result: Any) -> str:
            slots = {name: (e.value.strip() if isinstance(e.value, str) else e.value) for name, e in result.entities.items()}
            d = {"intent": intent, "day": slots.get("day") or "", "dish": slots.get("dish") or "",
                 "ingredient": slots.get("ingredient") or "", "language": user_input.language or "",
                 "device": user_input.satellite_id or user_input.device_id or ""}
            user_id = user_input.context.user_id if user_input.context else None
            speaker = "user:%s" % user_id if user_id else "device:%s" % d["device"]
            if self._open.get(speaker, 0) >= PER_SPEAKER or sum(self._open.values()) >= WAITING:
                return BUSY
            # a number of its own: the work can outlive what was asked, whose id() Python then gives to the next one
            fut = self.fooodie.job("voice:%d" % next(_NUMBER), self.fooodie.assist_answer, d, user_id,
                                   pool=self.fooodie.voice_pool)
            if fut is None:
                return NO_ANSWER
            self._open[speaker] = self._open.get(speaker, 0) + 1
            fut.add_done_callback(lambda _f: self._done(speaker))
            # shielded: the place is free when the work is done, not when the one who asked goes away
            return await asyncio.shield(fut) or NO_ANSWER
        return answer

    @callback
    def _done(self, speaker: str) -> None:
        self._open[speaker] -= 1
        if not self._open[speaker]:
            del self._open[speaker]
