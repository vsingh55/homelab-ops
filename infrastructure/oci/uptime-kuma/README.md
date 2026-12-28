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

## Dual-Path Media Reverse Proxy (`media` & `audio`)
- `media.vijaysingh.cloud` (Jellyfin) and `audio.vijaysingh.cloud` (Audiobookshelf) terminate TLS in `caddy` here using **DNS-only (grey-cloud)** `A` records pointing to this VM's public IPv4 — bypassing Cloudflare proxy (ToS §2.8) and Access SSO (breaks native mobile/TV apps).
- Caddy forwards over Tailscale to Traefik (`100.66.66.99:80`, `100.115.169.65:80`) with `flush_interval -1` and rotated JSON logs under `/opt/uptime-kuma/caddy_logs/`.
- **Fail2Ban (`fail2ban/jail.d/caddy-media.local`):** Guards public `:80`/`:443` via the `DOCKER-USER` iptables chain (since Docker bypasses UFW `INPUT`), banning repeated `401`/`403` auth failures (`caddy-media-auth`) and login `POST` floods (`caddy-login-flood`) while allow-listing loopback, Tailscale, LAN, and OCI VCN ranges.

## Notifications
- Alerts route to **Discord** (`#alerts-critical` / `#ops-info`).
- Monitors include public HTTPS endpoints (`platform`, `docs`, `hub`, `ocr`, `hooks`, `books`, `rss`, `links`, `health`, `telemetry`), `summary.json` freshness, and the `2m` OCI Alertmanager `Watchdog` push heartbeat.
