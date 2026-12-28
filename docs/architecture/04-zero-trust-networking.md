# 04. Networking, Access Control & Zero-Trust Boundaries

The home ISP sits behind Carrier-Grade NAT (CGNAT, RFC 6598 `100.64.0.0/10`), so traditional router port-forwarding does not work — and exposing home ports directly isn't desirable anyway. Networking is split cleanly between public web ingress, private mesh administration, and cloud firewalls.

![Zero-Trust Access Matrix & Network Boundaries](../diagrams/zero-trust-access-matrix.svg)

---

## Verified Access Posture

- **Home router inbound ports open:** `0`.
- **Public OCI SSH `:22` open:** `0 / 3` hosts (blocked at both OCI NSG/Security List and host UFW; verified externally on `oci-core-a1`, `oci-uptime-kuma`, and `oci-witness`).
- **Live HTTP auth matrix (probed from OCI Mumbai, `45–171 ms` TTFB):** **`13 / 13`** passed:
  - Public `200`: `platform.vijaysingh.cloud`, `/assets/summary.json`, `docs.vijaysingh.cloud`
  - Access SSO `302`: `status` (where configured) and private UIs (`telemetry`, `hub`, `ocr`, `books`, `rss`, `links`, `health`, `hooks` root)
  - Webhook bypass probe: `POST hooks.vijaysingh.cloud/webhook/auth-probe` → `404` (reached `n8n` directly instead of Access login; workflow secrets enforce auth inside `n8n`)
- **Response headers on `platform.vijaysingh.cloud`:** `HSTS`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, and `CSP` via Cloudflare Transform Rule.

---

## Plane 1: Public Ingress (`cloudflared` + Cloudflare Access)

- **Inside K3s:** `cloudflared` runs `2/2` across `k3s-worker-01` and `k3s-worker-02` with outbound-only QUIC connections (TCP HTTP/2 fallback), forwarding to Traefik (`2/2`) on internal `:80`.
- **On OCI (`oci-core-a1`):** Host-mode `cloudflared` exposes `telemetry.vijaysingh.cloud` and `platform.vijaysingh.cloud` so observability and status stay reachable if the home cluster goes down.
- **Static Docs:** `docs.vijaysingh.cloud` is served directly from Cloudflare Pages.
- **Access SSO:** Terraform (`infrastructure/cloudflare/access.tf`) enforces MFA login at the edge using `0 MB` RAM on the Mini PC.

---

## Plane 2: Admin Mesh & Break-Glass

- **Tailscale (`tag:infra`, key expiry disabled):** Connects laptop, `pve`, all 3 K3s VMs, and all 3 OCI VMs directly over encrypted WireGuard.
- **OCI ports `:9090` (Prometheus), `:9093` (Alertmanager), `:3100` (Loki):** Bound strictly to Tailscale / Docker bridge — never opened publicly.
- **Proxmox exporters (`:9100`, `:9633`, `:9221`):** Bound strictly to Tailscale on `pve`.
- **Break-glass:** OCI Bastion (`homelab-breakglass-bastion`) for OCI hosts, GCP IAP SSH for the IPv6-only `e2-micro` (`us-east1`), and offline 2FA recovery codes.
- **CI Drift Checks:** GitHub Actions authenticates to GCP via keyless Workload Identity Federation (WIF) — zero static service-account JSON keys.

---

## Egress Trade-Off (Honest Note)

Pod-initiated outbound traffic (RSS fetches, container pulls, webhook calls) exits directly through residential CGNAT rather than routing through a single cloud VPS exit node. A single-VPS egress proxy was skipped intentionally ([ADR-006](../adr/0006-cloudflare-zero-trust-tunnels.md)) to avoid creating a single outbound point of failure and adding double-hop latency. Internal lateral-movement risk is controlled using Kubernetes `NetworkPolicy` rules (e.g., `n8n` reaches only CNPG and DNS).
