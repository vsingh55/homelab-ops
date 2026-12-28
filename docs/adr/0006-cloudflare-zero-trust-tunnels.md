# ADR-006: Public Ingress via Cloudflare Zero Trust Tunnels

- **Status:** Accepted — Supersedes [ADR-003](0003-cloud-vm-wireguard-relay.md)
- **Date:** September 2026 (Updated December 2026)

## Context
The old GCP `us-east1` WireGuard relay ([ADR-003](0003-cloud-vm-wireguard-relay.md)) added ~500 ms latency and ongoing cloud IPv4/egress bills. Replacing it with outbound-only tunnels eliminates open home ports and manual TLS management.

## Decision
Run **Cloudflare Zero Trust Tunnels (`cloudflared`)**:
- Inside K3s (`cloudflared` namespace): **`2/2` replicas** with `required` `podAntiAffinity` across `k3s-worker-01` and `k3s-worker-02` (`maxUnavailable: 1, maxSurge: 0`), token stored as SOPS-encrypted `secrets.enc.yaml`, forwarding HTTP `:80` to **Traefik (`2/2` HA)** on both workers.
- On OCI (`oci-core-a1`): host-mode `cloudflared` connector exposing `telemetry.vijaysingh.cloud` and `platform.vijaysingh.cloud` even when home power or ISP drops.
- Static documentation (`docs.vijaysingh.cloud`) moved off K3s onto **Cloudflare Pages**.

## Measured Behavior
- Public HTTPS round-trip TTFB measured from OCI Mumbai: **`45–171 ms`** across `platform`, `docs`, `status`, and Access-gated app routes (not sub-15 ms end-to-end).
- `platform.vijaysingh.cloud` sets `HSTS`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, and `CSP` via a Cloudflare Transform Rule.

## Alternatives Considered
- **WireGuard relay on OCI Mumbai:** Lower latency than `us-east1`, but still requires maintaining Nginx, Certbot, and keepalives.

## Consequences
- **Good:** Zero open home router ports, no public VM ingress bills, and high availability across both K3s worker nodes.
- **Trade-offs & Limits:** Traffic terminates TLS at Cloudflare and depends on Cloudflare's uptime and Terms of Service (video/audio media streaming stays out of proxied tunnels). Pod-initiated outbound egress still exits via home CGNAT (single-VPS egress relay was intentionally skipped to avoid an outbound SPOF; `NetworkPolicy` isolates internal traffic).

## Related
[ADR-003](0003-cloud-vm-wireguard-relay.md), [ADR-012](0012-hybrid-zero-trust-identity.md)
