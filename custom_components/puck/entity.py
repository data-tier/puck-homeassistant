"""Shared base entity for Puck."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PuckCoordinator


class PuckEntity(CoordinatorEntity[PuckCoordinator]):
    """Base entity grouping everything under one Puck device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PuckCoordinator, entry_id: str, key: str) -> None:
        super().__init__(coordinator)
        # Stable unique id across restarts (entry + fixed key).
        self._attr_unique_id = f"{entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Puck",
            manufacturer="Data Tier",
            model="Network monitor",
            configuration_url="https://puck.data-tier.com",
        )
