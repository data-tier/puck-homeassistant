"""Per-device presence for Puck, as Home Assistant device_tracker entities.

Each device Puck discovers on the network becomes a device_tracker that reports
home/away from Puck's presence state (active/absent). New devices are added as
they appear; entities for devices that later vanish from the snapshot become
unavailable rather than disappearing, so automations keep a stable reference.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.device_tracker import ScannerEntity, SourceType
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv, entity_platform
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import PuckApiError
from .const import CONF_MODE, DOMAIN, MODE_LOCAL
from .coordinator import PuckCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: PuckCoordinator = hass.data[DOMAIN][entry.entry_id]
    known: set[str] = set()

    @callback
    def _sync_devices() -> None:
        """Add trackers for devices we haven't seen before."""
        data = coordinator.data or {}
        new_entities: list[PuckDeviceTracker] = []
        for dev in data.get("devices", []):
            device_id = dev.get("id")
            if not device_id or device_id in known:
                continue
            known.add(device_id)
            new_entities.append(PuckDeviceTracker(coordinator, entry.entry_id, device_id))
        if new_entities:
            async_add_entities(new_entities)

    entry.async_on_unload(coordinator.async_add_listener(_sync_devices))
    _sync_devices()

    # Automation actions. These hit the cloud backend (block/trust/acknowledge),
    # which the read-only local agent API can't do, so register them cloud-only.
    if entry.data.get(CONF_MODE) != MODE_LOCAL:
        platform = entity_platform.async_get_current_platform()
        platform.async_register_entity_service("block_device", {}, "async_block")
        platform.async_register_entity_service("unblock_device", {}, "async_unblock")
        platform.async_register_entity_service(
            "set_trusted", {vol.Required("trusted"): cv.boolean}, "async_set_trusted"
        )
        platform.async_register_entity_service("acknowledge", {}, "async_acknowledge")


class PuckDeviceTracker(CoordinatorEntity[PuckCoordinator], ScannerEntity):
    """A single network device tracked by Puck."""

    def __init__(self, coordinator: PuckCoordinator, entry_id: str, device_id: str) -> None:
        super().__init__(coordinator)
        self._device_id = device_id
        # Keyed on Puck's stable device id, not the MAC (MACs can be randomised
        # and rotate), whereas Puck keeps one row per device across rotations.
        self._attr_unique_id = f"{entry_id}_device_{device_id}"

    def _device(self) -> dict[str, Any]:
        for dev in (self.coordinator.data or {}).get("devices", []):
            if dev.get("id") == self._device_id:
                return dev
        return {}

    @property
    def name(self) -> str | None:
        dev = self._device()
        hostnames = dev.get("hostnames") or []
        return (
            dev.get("display_name")
            or (hostnames[0] if hostnames else None)
            or dev.get("current_mac")
            or "Unknown device"
        )

    @property
    def source_type(self) -> SourceType:
        return SourceType.ROUTER

    @property
    def is_connected(self) -> bool:
        return self._device().get("state") == "active"

    @property
    def ip_address(self) -> str | None:
        return self._device().get("current_ip") or None

    @property
    def mac_address(self) -> str | None:
        return self._device().get("current_mac") or None

    @property
    def hostname(self) -> str | None:
        hostnames = self._device().get("hostnames") or []
        return hostnames[0] if hostnames else None

    @property
    def icon(self) -> str:
        return "mdi:lan-connect" if self.is_connected else "mdi:lan-disconnect"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        dev = self._device()
        return {
            "category": dev.get("category"),
            "vendor": dev.get("vendor"),
            "trusted": dev.get("trusted"),
            "randomized_mac": dev.get("is_randomized"),
            "first_seen": dev.get("first_seen_at"),
            "last_seen": dev.get("last_seen_at"),
        }

    @property
    def available(self) -> bool:
        # Unavailable if the device has dropped out of the snapshot entirely.
        return super().available and bool(self._device())

    # --- Automation actions (cloud mode) ---

    async def async_block(self) -> None:
        await self._run(self.coordinator.api.async_block_device(self._device_id))

    async def async_unblock(self) -> None:
        await self._run(self.coordinator.api.async_unblock_device(self._device_id))

    async def async_set_trusted(self, trusted: bool) -> None:
        await self._run(self.coordinator.api.async_set_trusted(self._device_id, trusted))

    async def async_acknowledge(self) -> None:
        await self._run(self.coordinator.api.async_set_reviewed(self._device_id, True))

    async def _run(self, coro) -> None:
        """Run a write action, surface failures to the user, then refresh."""
        try:
            await coro
        except PuckApiError as err:
            raise HomeAssistantError(f"Puck action failed: {err}") from err
        await self.coordinator.async_request_refresh()
