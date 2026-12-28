# ADR-003: Public Ingress via Cloud VM and WireGuard Relay

- **Status:** Superseded by [ADR-006](0006-cloudflare-zero-trust-tunnels.md)
- **Date:** January 2026

## Context
The home ISP sits behind Carrier-Grade NAT (CGNAT), blocking inbound ports 80/443. External webhooks needed a stable HTTPS endpoint without exposing the home router.

## Decision (Historical)
Provisioned a GCP `e2-micro` VM in `us-east1` with a static public IPv4, Nginx + Certbot TLS, and a WireGuard tunnel (`10.100.0.0/24`) back to the home K3s node.

## Why It Was Replaced
1. Routing Indian users through `us-east1` added ~450–500 ms round-trip latency.
2. Static IPv4 + egress + VM upkeep carried avoidable monthly charges (~$7–$12/mo) and ongoing WireGuard/Certbot maintenance.
3. Cloudflare Zero Trust outbound tunnels ([ADR-006](0006-cloudflare-zero-trust-tunnels.md)) removed the public VM, static IPv4, and manual TLS renewal completely.

## Related
[ADR-006](0006-cloudflare-zero-trust-tunnels.md)
