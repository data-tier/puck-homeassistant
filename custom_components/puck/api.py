"""Thin async client for the Puck backend API.

Uses a scoped Puck API token (created in the Puck dashboard under Settings,
API tokens). Reads pull only coarse metadata, never traffic contents. Write
actions (block, trust, acknowledge) are explicit and cloud-only.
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

    async def _request(self, method: str, path: str, json: Any = None) -> Any:
        url = f"{self._base}{path}"
        try:
            async with self._session.request(
                method,
                url,
                headers={"Authorization": f"Bearer {self._token}"},
                json=json,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status in (401, 403):
                    raise PuckAuthError(f"unauthorised ({resp.status})")
                if resp.status >= 400:
                    raise PuckApiError(f"{path} returned {resp.status}")
                if resp.status == 204 or resp.content_length == 0:
                    return None
                try:
                    return await resp.json()
                except (aiohttp.ContentTypeError, ValueError):
                    return None
        except aiohttp.ClientError as err:
            raise PuckConnectionError(str(err)) from err

    async def _get(self, path: str) -> Any:
        return await self._request("GET", path)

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

    # --- Write actions (cloud mode only; the local agent API is read-only) ---

    async def async_block_device(self, device_id: str) -> None:
        await self._request("POST", f"/v1/devices/{device_id}/block")

    async def async_unblock_device(self, device_id: str) -> None:
        await self._request("DELETE", f"/v1/devices/{device_id}/block")

    async def async_set_trusted(self, device_id: str, trusted: bool) -> None:
        await self._request("PATCH", f"/v1/devices/{device_id}", {"trusted": trusted})

    async def async_set_reviewed(self, device_id: str, reviewed: bool) -> None:
        await self._request("PATCH", f"/v1/devices/{device_id}", {"reviewed": reviewed})

    async def async_anomalies(self) -> Any:
        """Anomalous events (Pro+). May 403 on lower plans; callers treat that
        as 'no anomalies' rather than an error."""
        return await self._get("/v1/anomalies?range=24h")
