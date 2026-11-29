# Puck — Home Assistant integration

Bring your [Puck](https://puck.data-tier.com) network monitoring into Home Assistant: internet health, latency, device counts and agent availability as entities, plus events for new devices and internet outages.

> **Status:** 0.1.0, community integration. **Not** officially part of Home Assistant. Needs testing in your HA instance before relying on it.

## Architecture (and why)
Puck exposes a REST API on its hosted backend. This integration is a **cloud-polling** client authenticated with a **scoped, read-only Puck API token** — the least-privileged design that works reliably without opening anything on your LAN.

Alternatives considered:
- **Local agent integration** — the agent currently has no local HTTP API for HA to poll, so this isn't available today.
- **Cloud API (chosen)** — minimal privileges (a revocable token you create), no inbound connections, works through NAT.
- **Local-first with optional cloud** — a future option if the agent gains a local API.

## Install (HACS)
1. HACS → Integrations → ⋮ → **Custom repositories** → add `https://github.com/data-tier/puck-homeassistant` as type **Integration**.
2. Install **Puck**, then restart Home Assistant.
3. Settings → Devices & Services → **Add Integration** → **Puck**.
4. Enter the **API URL** (default `https://puck-api.data-tier.com`) and an **API token** (create it in the Puck dashboard → Settings → API tokens).

Manual install: copy `custom_components/puck/` into your HA `config/custom_components/` and restart.

## Entities
Grouped under a single **Puck** device:
- `binary_sensor.puck_internet_connectivity` — internet up/down.
- `binary_sensor.puck_puck_agent` — agent availability.
- `sensor.puck_internet_status` — online / degraded / offline.
- `sensor.puck_internet_latency` — latency to the external canary (ms).
- `sensor.puck_devices_total` / `_active` / `sensor.puck_unknown_devices` — device counts.

## Events (on the HA event bus)
- `puck_new_device` — an unfamiliar device appeared.
- `puck_internet_down` — internet went down.
- `puck_internet_recovered` — internet recovered.

Each carries `event` with the Puck timeline entry. History isn't replayed on first start.

## Example automations
See [`examples/automations.yaml`](examples/automations.yaml):
- Notify when an unfamiliar device is discovered.
- Notify when internet connectivity is lost.
- Notify when a selected security camera is unavailable (via its device-count/presence; see docs).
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
