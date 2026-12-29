# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Fooodie as a Home Assistant integration (HACS): meal plan with family voting, recipes, cooking mode, shopping list.

A thin adapter around the shared Fooodie core (bundled in core/ from the app's code by tools/integration_build.py):
- the API as a view at /api/fooodie/… (logged-in Home Assistant users), see views.py
- the sidebar panel and the dashboard card – the app's own panel.html and card.js, served from www/
- Home Assistant in-process for the core (services, states, users), see bridge.py; voice assistant in voice.py
- data in /config/fooodie; background jobs on timers in a small worker pool, see runner.py

Setup stays light: it imports the core in the executor and registers view, panel and card. The database migrations
and clean-up run afterwards in the background.
"""

from __future__ import annotations

from datetime import timedelta
import logging
import time

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.loader import async_get_integration

from .const import DOMAIN, PANEL_ICON, PANEL_PATH, STATIC_URL, TITLE
from .detect import check_app
from .runner import Fooodie
from .views import FooodieApiView
from .voice import Voice

_LOGGER = logging.getLogger(__name__)
_REGISTERED = "fooodie_http_registered"       # views and static paths cannot be removed again: register once per run


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    start = time.perf_counter()
    version = str((await async_get_integration(hass, DOMAIN)).version or "")
    fooodie = Fooodie(hass, version)
    fooodie.voice = Voice(hass, fooodie)  # wired here, used by the bridge
    await fooodie.async_load()
    hass.data[DOMAIN] = fooodie
    entry.runtime_data = fooodie
    if not hass.data.get(_REGISTERED):
        hass.data[_REGISTERED] = True
        hass.http.register_view(FooodieApiView())
        await hass.http.async_register_static_paths([StaticPathConfig(STATIC_URL, fooodie.www, cache_headers=False)])
    frontend.async_register_built_in_panel(
        hass, "iframe", sidebar_title=TITLE, sidebar_icon=PANEL_ICON, frontend_url_path=PANEL_PATH,
        config={"url": "%s/panel.html?integration=1&v=%s" % (STATIC_URL, version)}, require_admin=False, update=True)
    frontend.add_extra_js_url(hass, _card_url(version))        # the dashboard card, without adding a resource by hand
    entry.async_create_background_task(hass, fooodie.async_prepare(), "fooodie: migrations and jobs")
    check_app(hass)
    entry.async_on_unload(async_track_time_interval(hass, _check_app(hass), timedelta(minutes=30), name="fooodie app check"))
    entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, fooodie.async_quiet))
    fooodie.timings["setup_ms"] = round((time.perf_counter() - start) * 1000, 1)
    _LOGGER.debug("Fooodie set up in %.1f ms (core import %.1f ms)", fooodie.timings["setup_ms"], fooodie.timings["load_ms"])
    return True


def _card_url(version: str) -> str:
    return "%s/card.js?v=%s" % (STATIC_URL, version)


def _check_app(hass: HomeAssistant):
    @callback
    def run(_now: object = None) -> None:
        check_app(hass)
    return run


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    fooodie: Fooodie = entry.runtime_data
    frontend.async_remove_panel(hass, PANEL_PATH)
    frontend.remove_extra_js_url(hass, _card_url(fooodie.version))
    await fooodie.async_stop()
    hass.data.pop(DOMAIN, None)
    return True
