# Case Study: Zero-Trust Ingress Behind Home CGNAT

- **Related ADRs:** [ADR-003](../adr/0003-cloud-vm-wireguard-relay.md) (superseded), [ADR-006](../adr/0006-cloudflare-zero-trust-tunnels.md), [ADR-012](../adr/0012-hybrid-zero-trust-identity.md)
- **Code paths:** `kubernetes/platform/cloudflared/`, `kubernetes/platform/traefik/`, `infrastructure/cloudflare/access.tf`

![Zero-Trust Access Matrix & Network Boundaries](../diagrams/zero-trust-access-matrix.svg)

---

## Problem
The home ISP sits behind Carrier-Grade NAT (CGNAT, `100.64.0.0/10`), so router port-forwarding doesn't work. Earlier v2 used a GCP `e2-micro` VM in `us-east1` running Nginx + WireGuard, which routed Indian traffic across two continents (~450–500 ms round-trip) and incurred ongoing IPv4/egress costs.

## What Runs Now
1. **Outbound-only tunnels (`cloudflared`):** `2/2` replicas run inside K3s (`cloudflared` namespace) with `required` `podAntiAffinity` across `k3s-worker-01` and `k3s-worker-02` (`maxUnavailable: 1, maxSurge: 0`). The tunnel token is stored encrypted in `secrets.enc.yaml`. Zero home router ports are open.
2. **Internal proxy (Traefik):** `2/2` workers-only Traefik pods (`dashboard: false`, `persistence: false`) receive internal HTTP `:80` from `cloudflared` and route host headers to app services.
3. **OCI host-mode connector:** `oci-core-a1` runs its own `cloudflared` tunnel for `telemetry.vijaysingh.cloud` and `platform.vijaysingh.cloud` so observability and status stay online during home outages.
4. **Edge SSO (Cloudflare Access):** Managed in Terraform (`infrastructure/cloudflare/access.tf`), gating private UIs (`hub`, `telemetry`, `ocr`, `books`, `rss`, `links`, `health`, `hooks` root) with MFA using `0 MB` RAM on the Mini PC. `/webhook/*` and `/webhook-test/*` bypass SSO and rely on workflow secrets inside `n8n`.
5. **Security headers:** `platform.vijaysingh.cloud` enforces `HSTS`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, and `CSP` via a Cloudflare Transform Rule.
6. **Static docs off-cluster:** `docs.vijaysingh.cloud` builds and deploys to Cloudflare Pages via GitHub Actions.

---

## Measured Checks
- **13/13 live HTTP probes from OCI Mumbai (`45–171 ms` TTFB):**
  - `platform.vijaysingh.cloud`, `/assets/summary.json`, `docs.vijaysingh.cloud` → `200`
  - Private UIs (`telemetry`, `hub`, `ocr`, `books`, `rss`, `links`, `health`, `hooks` root) and `status` → `302`
  - `POST hooks.vijaysingh.cloud/webhook/auth-probe` → `404` (bypassed Access login and reached `n8n`)
- **Public OCI SSH `:22`:** Blocked externally on all `3/3` OCI VMs (NSG/Security List + UFW).

## Trade-Offs & Limits
- Traffic terminates TLS at Cloudflare and depends on Cloudflare's uptime and Terms of Service (video/audio streaming stays out of proxied tunnels).
- Pod-initiated outbound traffic exits via residential CGNAT; `NetworkPolicy` isolates internal cluster-to-LAN access.
