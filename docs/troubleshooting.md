# Troubleshooting

### "Invalid or revoked API token"
The token was mistyped, expired or revoked. Create a fresh token in the Puck dashboard (Settings → API tokens) and reconfigure the integration.

### "Could not reach the Puck backend"
- Check the API URL (default `https://puck-api.data-tier.com`).
- Confirm Home Assistant has outbound internet access.
- Check the Puck status page / that your backend is reachable.

### Entities show "unavailable" or no value
- The agent may be offline or hasn't reported yet — check `binary_sensor.puck_puck_agent` and your Puck dashboard.
- First poll can take up to your scan interval.

### Events (`puck_new_device`, etc.) not firing
- History is **not** replayed on first start — events fire only for new activity after setup.
- Confirm the automation's `event_type` matches exactly.

### Too many requests / rate limited
- Increase the polling interval in the integration options (minimum 30s; default 60s). The backend rate-limits API tokens.

### Remove / revoke
- Remove the integration to stop polling. To fully cut access, **revoke the API token** in the Puck dashboard.

### Enable debug logging
```yaml
logger:
  default: info
  logs:
    custom_components.puck: debug
```
