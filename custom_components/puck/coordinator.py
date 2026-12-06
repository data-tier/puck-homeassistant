"""Data coordinator for Puck: polls the backend and fires HA events."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PuckApiClient, PuckApiError, PuckAuthError, PuckConnectionError
from .const import (
    DOMAIN,
    EVENT_ANOMALY,
    EVENT_DEVICE_GONE,
    EVENT_INTERNET_DOWN,
    EVENT_INTERNET_RECOVERED,
    EVENT_NEW_DEVICE,
)

_LOGGER = logging.getLogger(__name__)


class PuckCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls Puck and exposes a merged snapshot to entities."""

    def __init__(
        self, hass: HomeAssistant, api: PuckApiClient, scan_interval: int, local: bool = False
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.api = api
        self.local = local
        self._seen_event_ids: set[str] = set()
        self._primed = False
        self._seen_anomaly_ids: set[str] = set()
        self._anomaly_primed = False

    async def _async_update_data(self) -> dict[str, Any]:
        if self.local:
            return await self._update_local()
        try:
            status = await self.api.async_status()
            health = await self.api.async_health()
            latency = await self.api.async_latency()
            pucks = await self.api.async_pucks()
            devices = await self.api.async_devices()
            timeline = await self.api.async_timeline()
            score = await self.api.async_score()
        except PuckAuthError as err:
            # Surfaces a reauth flow in HA.
            raise UpdateFailed(f"auth failed: {err}") from err
        except PuckConnectionError as err:
            raise UpdateFailed(f"connection failed: {err}") from err

        # Anomalies are a Pro+ feature; on lower plans the endpoint 403s, which
        # is not an error — just means there's nothing to report.
        try:
            anomalies = await self.api.async_anomalies()
        except PuckApiError:
            anomalies = []
        if not isinstance(anomalies, list):
            anomalies = anomalies.get("anomalies", []) if isinstance(anomalies, dict) else []

        puck_list = pucks if isinstance(pucks, list) else pucks.get("pucks", [])
        agent_online = any(bool(p.get("online")) for p in puck_list) if puck_list else False

        self._fire_events(timeline.get("events", []))
        self._fire_anomalies(anomalies)

        return {
            "counts": status.get("devices", status),
            "health": health,
            "latency_samples": latency.get("samples", []),
            "score": (score or {}).get("score") if isinstance(score, dict) else None,
            "agent_online": agent_online,
            "pucks": puck_list,
            "devices": devices.get("devices", []),
            "anomalies": anomalies,
        }

    async def _update_local(self) -> dict[str, Any]:
        """Local mode: the agent's LAN API serves only presence + status, so we
        poll just those and leave the cloud-only fields empty. No timeline, so
        no event/anomaly firing."""
        try:
            status = await self.api.async_status()
            devices = await self.api.async_devices()
        except PuckAuthError as err:
            raise UpdateFailed(f"auth failed: {err}") from err
        except PuckConnectionError as err:
            raise UpdateFailed(f"connection failed: {err}") from err

        return {
            "counts": {
                "total": status.get("devices_total"),
                "active": status.get("devices_active"),
            },
            "health": {},
            "latency_samples": [],
            "score": None,
            "agent_online": True,  # reaching the local API means the agent is up
            "pucks": [],
            "devices": devices.get("devices", []),
            "anomalies": [],
        }

    def _fire_events(self, events: list[dict[str, Any]]) -> None:
        """Fire HA events for timeline entries not seen before."""
        new_ids: set[str] = set()
        for ev in events:
            ev_id = ev.get("id")
            if not ev_id:
                continue
            new_ids.add(ev_id)
            if not self._primed or ev_id in self._seen_event_ids:
                continue
            etype = ev.get("type")
            if etype == "DEVICE_NEW":
                self.hass.bus.async_fire(EVENT_NEW_DEVICE, {"event": ev})
            elif etype == "DEVICE_GONE":
                self.hass.bus.async_fire(EVENT_DEVICE_GONE, {"event": ev})
            elif etype == "INTERNET_DOWN":
                self.hass.bus.async_fire(EVENT_INTERNET_DOWN, {"event": ev})
            elif etype == "INTERNET_RECOVERED":
                self.hass.bus.async_fire(EVENT_INTERNET_RECOVERED, {"event": ev})
        self._seen_event_ids = new_ids
        # Don't replay history on the first poll.
        self._primed = True

    def _fire_anomalies(self, anomalies: list[dict[str, Any]]) -> None:
        """Fire a puck_anomaly event for each newly flagged anomaly."""
        new_ids: set[str] = set()
        for a in anomalies:
            a_id = a.get("event_id") or a.get("id")
            if not a_id:
                continue
            new_ids.add(a_id)
            if not self._anomaly_primed or a_id in self._seen_anomaly_ids:
                continue
            self.hass.bus.async_fire(EVENT_ANOMALY, {"anomaly": a})
        self._seen_anomaly_ids = new_ids
        self._anomaly_primed = True
