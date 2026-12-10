# SPDX-FileCopyrightText: 2026 bannanenbaer <https://github.com/bannanenbaer/fooodie>
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""The Fooodie API as a Home Assistant view: /api/fooodie/<path> – the same paths as the app's /api/<path>.

Who is asking is the logged-in Home Assistant user (requires_auth): the panel and dashboard cards of a person, or a
script with that person's long-lived access token. Administrators are Home Assistant administrators. Device keys and
nonces of the app are not needed here. Bodies are read with a size limit and parsed outside the event loop when large;
pictures are read by the core without following links.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from aiohttp import web

from homeassistant.components.http import KEY_HASS, KEY_HASS_USER, HomeAssistantView

from .const import API_URL, DOMAIN, MAX_BODY, MAX_UPLOAD, PARSE_IN_EXECUTOR, UPLOAD_PATH

_LARGE: set[str] = set()               # HA users with a large upload in memory right now
MAX_LARGE = 3                          # large uploads at the same time; one per user, so one user cannot block the others
READ_TIME = 120                         # seconds for the whole body – a stalled client must not hold the lock for ever


def _error(message: str, status: int) -> web.Response:
    return web.Response(body=json.dumps({"error": message}).encode(), status=status, content_type="application/json",
                        charset="utf-8")


async def _read(request: web.Request, limit: int) -> bytes | None:
    """The body in chunks (never more than limit + one chunk in memory) -> bytes, or None if it is too large."""
    parts, n = [], 0
    async for chunk in request.content.iter_chunked(256 * 1024):
        n += len(chunk)
        if n > limit:
            return None
        parts.append(chunk)
    return b"".join(parts)


def _done(task: asyncio.Task, user_id: str) -> None:
    """A large upload is processed (or failed): free its slot; an error of an abandoned request is retrieved, not lost."""
    _LARGE.discard(user_id)
    if not task.cancelled():
        task.exception()


class FooodieApiView(HomeAssistantView):
    """GET/POST /api/fooodie/… for logged-in Home Assistant users."""

    url = API_URL + "/{path:.*}"
    extra_urls = [API_URL]
    name = "api:fooodie"
    requires_auth = True

    async def get(self, request: web.Request, path: str = "") -> web.StreamResponse:
        return await self._go(request, "GET", path)

    async def post(self, request: web.Request, path: str = "") -> web.StreamResponse:
        return await self._go(request, "POST", path)

    async def _go(self, request: web.Request, method: str, path: str) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        fooodie = hass.data.get(DOMAIN)
        if fooodie is None:
            return _error("Fooodie is not set up.", 503)
        p = "/" + path.strip("/")
        limit, large, user_id = MAX_BODY, False, ""
        if method == "POST":
            limit = MAX_UPLOAD if UPLOAD_PATH.match(p) else MAX_BODY
            if (request.content_length or 0) > limit:
                return _error("Request too large.", 413)
            # large by the declared size, not by the path: a small URL import never waits for a photo upload
            large = limit > MAX_BODY and (request.content_length is None or request.content_length > MAX_BODY)
            user_id = getattr(request.get(KEY_HASS_USER), "id", None) or ""
            if large:
                if user_id in _LARGE or len(_LARGE) >= MAX_LARGE:
                    return _error("A large upload is already running – please try again in a moment.", 503)
                _LARGE.add(user_id)
        if not large:
            return await self._answer(request, fooodie, method, p, limit)
        # The slot stays taken until the core is done with the upload, not only until it is read – also when the client
        # goes away: the work runs as its own task, shielded from the request's cancellation, and frees the slot at its end.
        task = hass.async_create_background_task(self._answer(request, fooodie, method, p, limit), "fooodie large upload")
        task.add_done_callback(lambda t: _done(t, user_id))
        return await asyncio.shield(task)

    async def _answer(self, request: web.Request, fooodie: Any, method: str, p: str, limit: int) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        data: Any = {}
        if method == "POST":
            try:
                raw = await asyncio.wait_for(_read(request, limit), READ_TIME)
            except asyncio.TimeoutError:
                return _error("The upload took too long.", 408)
            if raw is None:
                return _error("Request too large.", 413)
            if raw:
                try:
                    data = (await hass.async_add_executor_job(json.loads, raw)) if len(raw) > PARSE_IN_EXECUTOR else json.loads(raw)
                    if isinstance(data, str):            # rest_command sometimes sends JSON as text
                        data = json.loads(data or "{}")
                except ValueError:
                    return _error("Not valid JSON.", 400)
            if not isinstance(data, dict):
                return _error("JSON object expected.", 400)
        q = dict(request.query.items())
        language = request.headers.get("X-Language") or q.get("lang") or (request.headers.get("Accept-Language") or "")[:2]
        code, body, kind = await fooodie.async_api(request[KEY_HASS_USER], method, p, q, data, language)
        if kind == "image":          # bytes, read by the core without following links
            return web.Response(body=body, content_type="image/jpeg", headers={"Cache-Control": "max-age=86400"})
        if kind == "file":
            return web.FileResponse(body, headers={"Cache-Control": "no-cache"})
        return web.Response(body=body, status=code, content_type="application/json", charset="utf-8",
                            headers={"Cache-Control": "no-cache"})
