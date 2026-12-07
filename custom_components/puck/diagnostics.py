"""Diagnostics for the Puck integration (token and device addresses redacted)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_API_TOKEN, DOMAIN

# Redact the token and anything that identifies a specific device/address, so a
# shared diagnostics file does not leak the network map or credentials.
TO_REDACT = {
    CONF_API_TOKEN,
    "current_ip",
    "current_mac",
    "ipv6_addrs",
    "mac",
    "ip",
    "hostnames",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    return {
        "entry": {
            "data": async_redact_data(entry.data, TO_REDACT),
            "options": dict(entry.options),
        },
        "local_mode": coordinator.local,
        "data": async_redact_data(coordinator.data or {}, TO_REDACT),
    }
