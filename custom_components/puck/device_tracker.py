"""Per-device presence for Puck, as Home Assistant device_tracker entities.

Each device Puck discovers on the network becomes a device_tracker that reports
home/away from Puck's presence state (active/absent). New devices are added as
they appear; entities for devices that later vanish from the snapshot become
unavailable rather than disappearing, so automations keep a stable reference.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.device_tracker import ScannerEntity, SourceType
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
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


class PuckDeviceTracker(CoordinatorEntity[PuckCoordinator], ScannerEntity):
    """A single network device tracked by Puck."""

    def __init__(self, coordinator: PuckCoordinator, entry_id: str, device_id: str) -> None:
        super().__init__(coordinator)
        self._device_id = device_id
        # Keyed on Puck's stable device id, not the MAC — MACs can be randomised
        # and rotate, whereas Puck keeps one row per device across rotations.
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
