# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Voice assistant (Assist): Fooodie's sentences as sentence triggers of Home Assistant's conversation agent.

The app creates an automation that calls rest_command; the integration registers the same sentences directly with the
default agent (they become trigger intents of Assist). A recognised sentence is answered by the core in the worker pool;
who speaks comes from the conversation itself (the logged-in user, or nobody for a voice satellite = the household).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback

if TYPE_CHECKING:
    from .runner import Fooodie

_LOGGER = logging.getLogger(__name__)
NO_ANSWER = "Fooodie is not answering right now."


class Voice:
    """Holds the registered sentence triggers; set() replaces them (or removes them with None)."""

    def __init__(self, hass: HomeAssistant, fooodie: Fooodie) -> None:
        self.hass = hass
        self.fooodie = fooodie
        self._unsubs: list[CALLBACK_TYPE] = []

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
            fut = self.fooodie.job("voice:%s" % id(user_input), self.fooodie.assist_answer, d, user_id,
                                   pool=self.fooodie.voice_pool)
            text = await fut if fut is not None else None
            return text or NO_ANSWER
        return answer
