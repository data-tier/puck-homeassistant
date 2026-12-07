"""Config flow tests.

Requires `pytest-homeassistant-custom-component`. Run:
    pip install pytest-homeassistant-custom-component
    pytest
These are written for CI/local HA testing; they are not executed in the build
environment that produced this integration.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.puck.const import (
    CONF_API_TOKEN,
    CONF_API_URL,
    CONF_MODE,
    DOMAIN,
    MODE_CLOUD,
    MODE_LOCAL,
)


async def _pick(hass: HomeAssistant, next_step_id: str):
    """Start the flow and select a menu option."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == FlowResultType.MENU
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": next_step_id}
    )


async def test_cloud_flow_success(hass: HomeAssistant) -> None:
    result = await _pick(hass, "cloud")
    assert result["type"] == FlowResultType.FORM

    with patch(
        "custom_components.puck.config_flow.PuckApiClient.async_status",
        new=AsyncMock(return_value={"devices": {"total": 3}}),
    ), patch("custom_components.puck.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_URL: "https://puck-api.data-tier.com", CONF_API_TOKEN: "puck_test"},
        )

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_API_TOKEN] == "puck_test"
    assert result["data"][CONF_MODE] == MODE_CLOUD


async def test_local_flow_success(hass: HomeAssistant) -> None:
    result = await _pick(hass, "local")
    assert result["type"] == FlowResultType.FORM

    with patch(
        "custom_components.puck.config_flow.PuckApiClient.async_status",
        new=AsyncMock(return_value={"devices_total": 3, "devices_active": 2}),
    ), patch("custom_components.puck.async_setup_entry", return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_URL: "http://puck.local:8080", CONF_API_TOKEN: "local_test"},
        )

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_MODE] == MODE_LOCAL


async def test_cloud_flow_invalid_auth(hass: HomeAssistant) -> None:
    from custom_components.puck.api import PuckAuthError

    result = await _pick(hass, "cloud")
    with patch(
        "custom_components.puck.config_flow.PuckApiClient.async_status",
        new=AsyncMock(side_effect=PuckAuthError("nope")),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_URL: "https://puck-api.data-tier.com", CONF_API_TOKEN: "bad"},
        )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}
