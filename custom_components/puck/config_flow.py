"""Config + options flow for Puck."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import PuckApiClient, PuckAuthError, PuckConnectionError
from .const import (
    CONF_API_TOKEN,
    CONF_API_URL,
    CONF_MODE,
    CONF_SCAN_INTERVAL,
    DEFAULT_API_URL,
    DEFAULT_LOCAL_URL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
    MODE_CLOUD,
    MODE_LOCAL,
)

CLOUD_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_URL, default=DEFAULT_API_URL): str,
        vol.Required(CONF_API_TOKEN): str,
    }
)

LOCAL_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_URL, default=DEFAULT_LOCAL_URL): str,
        vol.Required(CONF_API_TOKEN): str,
    }
)


class PuckConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial setup."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        # Choose how to connect: the hosted cloud backend, or the Puck's own
        # token-gated local API on the LAN (presence-focused, no cloud).
        return self.async_show_menu(step_id="user", menu_options=["cloud", "local"])

    async def async_step_cloud(self, user_input: dict[str, Any] | None = None):
        return await self._connect_step("cloud", CLOUD_SCHEMA, MODE_CLOUD, local=False, user_input=user_input)

    async def async_step_local(self, user_input: dict[str, Any] | None = None):
        return await self._connect_step("local", LOCAL_SCHEMA, MODE_LOCAL, local=True, user_input=user_input)

    async def _connect_step(self, step_id, schema, mode, local, user_input):
        errors: dict[str, str] = {}
        if user_input is not None:
            session = async_get_clientsession(self.hass)
            api = PuckApiClient(session, user_input[CONF_API_URL], user_input[CONF_API_TOKEN], local=local)
            try:
                await api.async_status()  # connection + token test
            except PuckAuthError:
                errors["base"] = "invalid_auth"
            except PuckConnectionError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(f"{mode}:{user_input[CONF_API_URL]}")
                self._abort_if_unique_id_configured()
                data = {**user_input, CONF_MODE: mode}
                title = "Puck (local)" if local else "Puck"
                return self.async_create_entry(title=title, data=data)

        return self.async_show_form(step_id=step_id, data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return PuckOptionsFlow(config_entry)


class PuckOptionsFlow(OptionsFlow):
    """Polling interval."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self.config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        schema = vol.Schema(
            {
                vol.Required(CONF_SCAN_INTERVAL, default=current): vol.All(
                    int, vol.Range(min=MIN_SCAN_INTERVAL, max=3600)
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
