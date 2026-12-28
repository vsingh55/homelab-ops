# Out-of-Band Uptime Kuma (OCI Mumbai)

Standalone Docker Compose stack on `oci-uptime-kuma` (`E2.1.Micro`, DMZ subnet, `ap-mumbai-1`). It runs outside the home Mini PC so external HTTP checks and Alertmanager `Watchdog` heartbeats keep working during home power or ISP outages.

## Exposure & Security
- Port `:3001` is **not** exposed publicly — traffic reaches Uptime Kuma only through Cloudflare (`status.vijaysingh.cloud`).
- Public SSH `:22` is closed at both OCI NSG/Security List and UFW; administration uses Tailscale (`tag:infra`) or OCI Bastion.

## Deployment

```bash
ssh ubuntu@<OCI_KUMA_TAILSCALE_IP>
cd /opt/uptime-kuma   # or copied stack directory
docker compose up -d
```

## Notifications
- Alerts route to **Discord** (`#alerts-critical` / `#ops-info`).
- Monitors include public HTTPS endpoints (`platform`, `docs`, `hub`, `ocr`, `hooks`, `books`, `rss`, `links`, `health`, `telemetry`), `summary.json` freshness, and the `2m` OCI Alertmanager `Watchdog` push heartbeat.
