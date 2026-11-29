"""Data coordinator for Puck: polls the backend and fires HA events."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import PuckApiClient, PuckAuthError, PuckConnectionError
from .const import (
    DOMAIN,
    EVENT_INTERNET_DOWN,
    EVENT_INTERNET_RECOVERED,
    EVENT_NEW_DEVICE,
)

_LOGGER = logging.getLogger(__name__)


class PuckCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls Puck and exposes a merged snapshot to entities."""

    def __init__(self, hass: HomeAssistant, api: PuckApiClient, scan_interval: int) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.api = api
        self._seen_event_ids: set[str] = set()
        self._primed = False

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            status = await self.api.async_status()
            health = await self.api.async_health()
            latency = await self.api.async_latency()
            pucks = await self.api.async_pucks()
            devices = await self.api.async_devices()
            timeline = await self.api.async_timeline()
        except PuckAuthError as err:
            # Surfaces a reauth flow in HA.
            raise UpdateFailed(f"auth failed: {err}") from err
        except PuckConnectionError as err:
            raise UpdateFailed(f"connection failed: {err}") from err

        puck_list = pucks if isinstance(pucks, list) else pucks.get("pucks", [])
        agent_online = any(bool(p.get("online")) for p in puck_list) if puck_list else False

        self._fire_events(timeline.get("events", []))

        return {
            "counts": status.get("devices", status),
            "health": health,
            "latency_samples": latency.get("samples", []),
            "score": None,  # populated lazily by the score sensor if desired
            "agent_online": agent_online,
            "pucks": puck_list,
            "devices": devices.get("devices", []),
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
            elif etype == "INTERNET_DOWN":
                self.hass.bus.async_fire(EVENT_INTERNET_DOWN, {"event": ev})
            elif etype == "INTERNET_RECOVERED":
                self.hass.bus.async_fire(EVENT_INTERNET_RECOVERED, {"event": ev})
        self._seen_event_ids = new_ids
        # Don't replay history on the first poll.
        self._primed = True
