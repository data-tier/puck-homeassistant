"""Thin async client for the Puck backend API.

Uses a scoped Puck API token (created in the Puck dashboard → Settings → API
tokens). Reads only — it never changes device state. Only coarse metadata is
requested; no traffic contents exist to expose.
"""

from __future__ import annotations

from typing import Any

import aiohttp


class PuckApiError(Exception):
    """Base error."""


class PuckAuthError(PuckApiError):
    """Invalid or revoked token."""


class PuckConnectionError(PuckApiError):
    """Could not reach the backend."""


class PuckApiClient:
    """Minimal client over the Puck REST API."""

    def __init__(
        self, session: aiohttp.ClientSession, api_url: str, token: str, local: bool = False
    ) -> None:
        self._session = session
        self._base = api_url.rstrip("/")
        self._token = token
        # Local mode talks to the agent's token-gated LAN API (/api/*), which
        # serves only device presence + status; cloud mode uses the backend (/v1/*).
        self._local = local

    async def _get(self, path: str) -> Any:
        url = f"{self._base}{path}"
        try:
            async with self._session.get(
                url,
                headers={"Authorization": f"Bearer {self._token}"},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status in (401, 403):
                    raise PuckAuthError(f"unauthorised ({resp.status})")
                if resp.status >= 400:
                    raise PuckApiError(f"{path} returned {resp.status}")
                return await resp.json()
        except aiohttp.ClientError as err:
            raise PuckConnectionError(str(err)) from err

    async def async_status(self) -> dict[str, Any]:
        """Status (also used to validate the connection + token)."""
        return await self._get("/api/status" if self._local else "/v1/status")

    async def async_health(self) -> dict[str, Any]:
        return await self._get("/v1/health")

    async def async_latency(self) -> dict[str, Any]:
        return await self._get("/v1/stats/latency?range=24h")

    async def async_score(self) -> dict[str, Any]:
        return await self._get("/v1/stats/score")

    async def async_pucks(self) -> Any:
        return await self._get("/v1/pucks")

    async def async_devices(self) -> dict[str, Any]:
        return await self._get("/api/devices" if self._local else "/v1/devices")

    async def async_timeline(self) -> dict[str, Any]:
        return await self._get("/v1/timeline")

    async def async_anomalies(self) -> Any:
        """Anomalous events (Pro+). May 403 on lower plans; callers treat that
        as 'no anomalies' rather than an error."""
        return await self._get("/v1/anomalies?range=24h")
