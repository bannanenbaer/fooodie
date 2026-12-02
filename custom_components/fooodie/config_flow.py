# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Config flow: one confirmation step. Everything else is set up inside Fooodie (Settings, guided first start)."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN, TITLE
from .detect import app_running


class FooodieConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add Fooodie (only once – manifest: single_config_entry)."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title=TITLE, data={})
        app = app_running(self.hass)
        return self.async_show_form(step_id="user", description_placeholders={
            "app": app or "", "folder": self.hass.config.path("fooodie")},
            errors={"base": "app_running"} if app else None)
