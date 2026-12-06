# Puck — Home Assistant integration

Bring your [Puck](https://puck-security.com) network monitoring into Home Assistant: **per-device presence**, internet health, latency, network score, device counts and agent availability as entities, plus events for new/departed devices, internet outages and anomalies.

> **Status:** 0.2.0, community integration. **Not** officially part of Home Assistant. Needs testing in your HA instance before relying on it.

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

**Per-device presence** — one `device_tracker` per device Puck discovers, reporting `home`/`not_home` from Puck's presence state. Use these in presence automations and assign them to people. Each exposes `ip_address`, `mac_address`, `hostname`, plus category/vendor/trusted/first-seen/last-seen attributes. New devices are added as they appear.

Grouped under a single **Puck** device:
- `binary_sensor.puck_internet_connectivity` — internet up/down.
- `binary_sensor.puck_puck_agent` — agent availability.
- `sensor.puck_internet_status` — online / degraded / offline.
- `sensor.puck_internet_latency` / `_gateway_latency` / `_dns_latency` — latency to the canary, gateway and DNS (ms).
- `sensor.puck_network_score` — overall network score (0–100).
- `sensor.puck_devices_total` / `_active` / `_unknown_devices` / `_trusted_devices` — device counts.

## Events (on the HA event bus)
- `puck_new_device` — an unfamiliar device appeared.
- `puck_device_gone` — a device left the network.
- `puck_internet_down` — internet went down.
- `puck_internet_recovered` — internet recovered.
- `puck_anomaly` — a device behaved against its learned pattern (Pro+; carries `anomaly`).

New/departed/internet events carry `event` with the Puck timeline entry; `puck_anomaly` carries `anomaly`. History isn't replayed on first start.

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
