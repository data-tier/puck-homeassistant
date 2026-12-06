"""Puck sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_MODE, DOMAIN, MODE_LOCAL
from .entity import PuckEntity

# Sensors that need cloud-only data (health, latency, score, richer counts).
# In local mode the agent serves only presence + total/active counts.
CLOUD_ONLY_SENSORS = frozenset(
    {
        "devices_unknown",
        "devices_trusted",
        "internet_status",
        "latency_canary",
        "latency_gateway",
        "latency_dns",
        "network_score",
    }
)


@dataclass(frozen=True, kw_only=True)
class PuckSensorDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any]


def _counts(data: dict[str, Any]) -> dict[str, Any]:
    return data.get("counts") or {}


def _latest_latency(data: dict[str, Any]) -> dict[str, Any] | None:
    samples = data.get("latency_samples") or []
    return samples[-1] if samples else None


SENSORS: tuple[PuckSensorDescription, ...] = (
    PuckSensorDescription(
        key="devices_total",
        translation_key="devices_total",
        icon="mdi:lan",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: _counts(d).get("total"),
    ),
    PuckSensorDescription(
        key="devices_active",
        translation_key="devices_active",
        icon="mdi:lan-connect",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: _counts(d).get("active"),
    ),
    PuckSensorDescription(
        key="devices_unknown",
        translation_key="devices_unknown",
        icon="mdi:help-network",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: _counts(d).get("unknown"),
    ),
    PuckSensorDescription(
        key="internet_status",
        translation_key="internet_status",
        icon="mdi:web",
        value_fn=lambda d: (d.get("health") or {}).get("internet_status")
        or (d.get("health") or {}).get("status"),
    ),
    PuckSensorDescription(
        key="latency_canary",
        translation_key="latency_canary",
        icon="mdi:timer-outline",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: (_latest_latency(d) or {}).get("canary_ms"),
    ),
    PuckSensorDescription(
        key="latency_gateway",
        translation_key="latency_gateway",
        icon="mdi:router-network",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: (_latest_latency(d) or {}).get("gateway_ms"),
    ),
    PuckSensorDescription(
        key="latency_dns",
        translation_key="latency_dns",
        icon="mdi:dns",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: (_latest_latency(d) or {}).get("dns_ms"),
    ),
    PuckSensorDescription(
        key="devices_trusted",
        translation_key="devices_trusted",
        icon="mdi:shield-check",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: _counts(d).get("trusted"),
    ),
    PuckSensorDescription(
        key="network_score",
        translation_key="network_score",
        icon="mdi:gauge",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="points",
        value_fn=lambda d: d.get("score"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    local = entry.data.get(CONF_MODE) == MODE_LOCAL
    descs = [d for d in SENSORS if not (local and d.key in CLOUD_ONLY_SENSORS)]
    async_add_entities(
        PuckSensor(coordinator, entry.entry_id, desc) for desc in descs
    )


class PuckSensor(PuckEntity, SensorEntity):
    entity_description: PuckSensorDescription

    def __init__(self, coordinator, entry_id: str, description: PuckSensorDescription) -> None:
        super().__init__(coordinator, entry_id, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data or {})
