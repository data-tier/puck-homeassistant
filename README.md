# Puck Home Assistant integration

Bring your [Puck](https://puck-security.com) network monitoring into Home Assistant: **per-device presence**, internet health, latency, network score, device counts and agent availability as entities, plus events for new/departed devices, internet outages and anomalies.

> **Status:** 0.4.0, community integration. **Not** officially part of Home Assistant. Needs testing in your HA instance before relying on it.

## Two ways to connect
- **Cloud** (default): polls Puck's hosted backend with a scoped, read-only API token. Full feature set (presence, health, latency, score, events, anomalies). Works through NAT, nothing opened on your LAN.
- **Local**: polls the Puck agent's own **token-gated API on your LAN** directly, no cloud. Presence-focused (device trackers + device counts). Enable it per Puck in the dashboard (Settings → your Puck → **Local API**), which generates a token; the agent then serves `http://<puck-ip>:8080`. It's off by default and the token is required, so an unrecognised device on the LAN gets nothing.

## Install (HACS)
1. HACS → Integrations → ⋮ → **Custom repositories** → add `https://github.com/data-tier/puck-homeassistant` as type **Integration**.
2. Install **Puck**, then restart Home Assistant.
3. Settings → Devices & Services → **Add Integration** → **Puck**.
4. Choose **Cloud** or **Local**:
   - **Cloud:** API URL (default `https://puck-api.data-tier.com`) + an API token (Puck dashboard → Settings → API tokens).
   - **Local:** the Puck's local URL (e.g. `http://puck.local:8080` or `http://<puck-ip>:8080`) + the local API token shown in the dashboard once you enable the local API for that Puck.

Manual install: copy `custom_components/puck/` into your HA `config/custom_components/` and restart.

## Entities

**Per-device presence**: one `device_tracker` per device Puck discovers, reporting `home`/`not_home` from Puck's presence state. Use these in presence automations and assign them to people. Each exposes `ip_address`, `mac_address`, `hostname`, plus category/vendor/trusted/first-seen/last-seen attributes. New devices are added as they appear.

Grouped under a single **Puck** device:
- `binary_sensor.puck_internet_connectivity`: internet up/down.
- `binary_sensor.puck_puck_agent`: agent availability.
- `sensor.puck_internet_status`: online / degraded / offline.
- `sensor.puck_internet_latency` / `_gateway_latency` / `_dns_latency`: latency to the canary, gateway and DNS (ms).
- `sensor.puck_network_score`: overall network score (0–100).
- `sensor.puck_devices_total` / `_active` / `_unknown_devices` / `_trusted_devices`: device counts.

## Events (on the HA event bus)
- `puck_new_device`: an unfamiliar device appeared.
- `puck_device_gone`: a device left the network.
- `puck_internet_down`: internet went down.
- `puck_internet_recovered`: internet recovered.
- `puck_anomaly`: a device behaved against its learned pattern (Pro+; carries `anomaly`).

New/departed/internet events carry `event` with the Puck timeline entry; `puck_anomaly` carries `anomaly`. History isn't replayed on first start.

## Services (actions)
Target a device's `device_tracker` entity to act on it from automations (**Cloud mode only**, since the local API is read-only):
- `puck.block_device` / `puck.unblock_device`: block or unblock the device from the internet (needs a Pro plan and a Linux Puck).
- `puck.set_trusted` (field `trusted`): mark the device trusted or untrusted.
- `puck.acknowledge`: mark the device reviewed so it leaves the needs-review queue.

Example: auto-block any device that appears at night.
```yaml
automation:
  - alias: Block unknown overnight arrivals
    trigger:
      - platform: event
        event_type: puck_new_device
    condition:
      - condition: time
        after: "23:00:00"
        before: "06:00:00"
    action:
      - service: puck.block_device
        target:
          entity_id: "{{ 'device_tracker.' ~ trigger.event.data.event.payload.device.id }}"
```

## Example automations
See [`examples/automations.yaml`](examples/automations.yaml):
- Notify when an unfamiliar device is discovered.
- Notify when internet connectivity is lost.
- Notify when a selected device (e.g. a security camera) goes away, using its `device_tracker`.
- Show internet health on a dashboard (`examples/dashboard.yaml`).

## Honest limits
- **Presence ≠ guaranteed physical presence.** Discovery is subnet-bounded and reachability-dependent, and some devices randomise their MAC (so a device can appear/disappear). Don't use these entities for security-critical physical-presence decisions.
- Cloud-polling: values update at your configured interval (default 60s; backend rate-limits tokens).
- Only coarse metadata is read; no traffic contents exist to expose.

## Options
Configure the polling interval in the integration's options. Remove the integration to stop polling; revoke the token in the Puck dashboard to fully cut access.

## Compatibility & troubleshooting
See [`docs/compatibility.md`](docs/compatibility.md) and [`docs/troubleshooting.md`](docs/troubleshooting.md).

## Disclaimer
Community integration by Data Tier. Not yet submitted to or accepted by HACS default or Home Assistant core.
