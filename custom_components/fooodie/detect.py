# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Is the Fooodie app running on this Home Assistant as well? Both at once would plan, remind and fill the shopping
list twice (two databases). The integration warns – in the config flow and as a repair issue – but does not refuse."""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir

from .const import APP_SLUG, DOMAIN, ISSUE_APP_RUNNING

_LOGGER = logging.getLogger(__name__)


@callback
def app_running(hass: HomeAssistant) -> str | None:
    """Slug of a started Fooodie app (Supervisor installations only), else None. Reads what the hassio integration
    already keeps in memory – no request."""
    if "hassio" not in hass.config.components:
        return None
    try:
        from homeassistant.components.hassio import get_addons_info  # noqa: PLC0415 – only with a Supervisor

        infos = get_addons_info(hass) or {}
    except Exception:  # noqa: BLE001 – Supervisor data not ready yet: checked again later
        return None
    return next((slug for slug, info in sorted(infos.items())
                 if APP_SLUG.search(slug) and (info or {}).get("state") == "started"), None)


@callback
def check_app(hass: HomeAssistant) -> str | None:
    """Create or clear the repair issue."""
    slug = app_running(hass)
    if slug:
        _LOGGER.warning("The Fooodie app (%s) is running on this Home Assistant as well – use only one of the two", slug)
        ir.async_create_issue(hass, DOMAIN, ISSUE_APP_RUNNING, is_fixable=False, is_persistent=False,
                              severity=ir.IssueSeverity.WARNING, translation_key=ISSUE_APP_RUNNING,
                              translation_placeholders={"app": slug},
                              learn_more_url="https://github.com/bannanenbaer/fooodie#app-or-integration")
    else:
        ir.async_delete_issue(hass, DOMAIN, ISSUE_APP_RUNNING)
    return slug
