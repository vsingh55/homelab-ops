# ADR-012: Hybrid Access Control (Cloudflare Access + Tailscale)

- **Status:** Accepted
- **Date:** September 2026 (Updated December 2026)

## Context
Self-hosting Keycloak consumes ~800 MiB–1.2 GiB RAM and adds database and lockout upkeep. Meanwhile, leaving private apps (Homepage, Paperless, n8n UI, Grafana) open to the internet exposes login forms directly to scanners.

## Decision
Split access control by client type:
1. **Browser UIs (`hub`, `telemetry`, `ocr`, `books`, `rss`, `links`, `health`, `hooks` root):** Protected by **Cloudflare Access SSO + MFA** managed in Terraform (`infrastructure/cloudflare/access.tf`). Consumes **0 MB RAM** on the Mini PC. Public routes remain `platform`, `docs`, and `status`, plus explicit `/webhook/*` bypass for `n8n` (enforcing secret checks inside workflows).
2. **Host & Cluster CLI (SSH, Proxmox `:8006`, K3s API):** Restricted strictly to **Tailscale** (`tag:infra`) with OCI Bastion and GCP IAP SSH as break-glass fallbacks.

Verified live from OCI Mumbai: **13/13** HTTP auth checks (`200` public, `302` Access SSO, `404` webhook bypass probe).

## Alternatives Considered
- **Keycloak:** Too heavy for a 16 GB Mini PC.
- **Authelia / Authentik:** Lighter than Keycloak, still adds forward-auth proxy upkeep on the host.

## Consequences
- **Good:** Zero local IdP RAM overhead and MFA enforced before unauthenticated packets touch the home tunnel.
- **Trade-offs & Limits:** Depends on Cloudflare Access availability; break-glass SSH stays independent via Tailscale and OCI Bastion.

## Related
[ADR-005](0005-tailscale-mesh-overlay.md), [ADR-006](0006-cloudflare-zero-trust-tunnels.md)
