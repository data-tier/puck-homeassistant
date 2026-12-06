"""Constants for the Puck integration."""

from __future__ import annotations

DOMAIN = "puck"

CONF_API_URL = "api_url"
CONF_API_TOKEN = "api_token"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_API_URL = "https://puck-api.data-tier.com"
# The backend rate-limits API tokens; 60s keeps well within limits.
DEFAULT_SCAN_INTERVAL = 60
MIN_SCAN_INTERVAL = 30

# Home Assistant event-bus events fired by the coordinator.
EVENT_NEW_DEVICE = "puck_new_device"
EVENT_DEVICE_GONE = "puck_device_gone"
EVENT_INTERNET_DOWN = "puck_internet_down"
EVENT_INTERNET_RECOVERED = "puck_internet_recovered"
EVENT_ANOMALY = "puck_anomaly"
