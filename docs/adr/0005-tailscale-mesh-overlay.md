# ADR-005: Out-of-Band Admin Access via Tailscale Mesh

- **Status:** Accepted (Updated by [ADR-015](0015-retire-ops-center-vm.md) and v4.0)
- **Date:** January 2026 (Updated December 2026)

## Context
Opening SSH (`:22`) or Proxmox (`:8006`) on the residential router is insecure and impossible behind CGNAT. Remote administration from a laptop needs encrypted, identity-backed access.

## Decision
Use **Tailscale** (WireGuard overlay with SSO/MFA) for all host and cluster administration:
- Every host (`pve`, `k3s-control-01`, `k3s-worker-01`, `k3s-worker-02`, `oci-core-a1`, `oci-uptime-kuma`, `oci-witness`) joins directly under `tag:infra` with key expiry disabled so nodes do not silently drop off after 180 days.
- Public SSH `:22` is closed on all three OCI VMs at both OCI NSG/Security List and UFW layers.
- OCI Bastion serves as an independent break-glass SSH path if Tailscale breaks on cloud hosts.

## Alternatives Considered
- **Self-hosted WireGuard server:** Blocked by CGNAT without a public bounce host.
- **Cloudflare Browser SSH for daily CLI:** Helpful as backup, less ergonomic than direct SSH/Ansible/kubectl.

## Consequences
- **Good:** Zero exposed management ports and direct laptop-to-node access without a jump host.
- **Trade-offs & Limits:** Depends on Tailscale's control plane for key coordination (established WireGuard links keep working briefly during outages).

## Related
[ADR-012](0012-hybrid-zero-trust-identity.md), [ADR-015](0015-retire-ops-center-vm.md)
