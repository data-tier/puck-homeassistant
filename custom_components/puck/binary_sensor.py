"""Puck binary sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import PuckEntity


@dataclass(frozen=True, kw_only=True)
class PuckBinaryDescription(BinarySensorEntityDescription):
    is_on_fn: Callable[[dict[str, Any]], bool | None]


def _internet_on(data: dict[str, Any]) -> bool | None:
    health = data.get("health") or {}
    status = health.get("internet_status") or health.get("status")
    if status is None:
        return None
    return status == "online"


BINARY_SENSORS: tuple[PuckBinaryDescription, ...] = (
    PuckBinaryDescription(
        key="internet_connectivity",
        translation_key="internet_connectivity",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        is_on_fn=_internet_on,
    ),
    PuckBinaryDescription(
        key="agent_available",
        translation_key="agent_available",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        is_on_fn=lambda d: bool(d.get("agent_online")),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        PuckBinarySensor(coordinator, entry.entry_id, desc) for desc in BINARY_SENSORS
    )


class PuckBinarySensor(PuckEntity, BinarySensorEntity):
    entity_description: PuckBinaryDescription

    def __init__(self, coordinator, entry_id: str, description: PuckBinaryDescription) -> None:
        super().__init__(coordinator, entry_id, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        return self.entity_description.is_on_fn(self.coordinator.data or {})
