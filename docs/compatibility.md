# Compatibility

- **Home Assistant:** 2024.1.0 or newer (uses config entries, `DataUpdateCoordinator`, `has_entity_name`, device/entity translation keys).
- **Python:** whatever your HA runs (3.12+ on current HA).
- **Requires:** a Puck account and a read-only API token (Puck dashboard → Settings → API tokens), plus outbound internet from HA to the Puck backend.
- **Connection class:** `cloud_polling`. No inbound ports; works behind NAT.
- **Install methods:** HACS custom repository, or manual copy of `custom_components/puck/`.

## Not supported (yet)
- Local-only operation (the agent has no local HTTP API today).
- Per-device availability entities are not auto-created; use device counts + events, or pair with the device's own HA entity (see examples).
