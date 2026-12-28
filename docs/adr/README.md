# Architecture Decision Records (ADRs)

Short, factual records of the main architectural choices in this repo — why each choice was made, what alternatives were skipped, and what trade-offs remain. Superseded or updated decisions stay on record rather than being silently deleted.

| ADR | Title | Status |
| :--- | :--- | :--- |
| [ADR-001](0001-proxmox-virtualization.md) | Bare-Metal Virtualization with Proxmox VE | Accepted (Updated v4.0) |
| [ADR-002](0002-dual-tier-storage.md) | Dual-Tier Storage Layout (NVMe Flash vs SATA HDD) | Accepted (Updated v4.0) |
| [ADR-003](0003-cloud-vm-wireguard-relay.md) | Public Ingress via Cloud VM and WireGuard Relay | Superseded by ADR-006 |
| [ADR-004](0004-in-memory-vault-hydration.md) | Encrypted Terraform Variables via Vault / Taskfile Wrapper | Accepted (Updated v4.0) |
| [ADR-005](0005-tailscale-mesh-overlay.md) | Out-of-Band Admin Access via Tailscale Mesh | Accepted (Updated v4.0) |
| [ADR-006](0006-cloudflare-zero-trust-tunnels.md) | Public Ingress via Cloudflare Zero Trust Tunnels | Accepted |
| [ADR-007](0007-flux-cd-gitops.md) | Pull-Based GitOps with Flux CD v2 | Accepted |
| [ADR-008](0008-sops-dual-key-secrets.md) | Dual-Key SOPS Secrets (`age` + GCP Cloud KMS) | Accepted |
| [ADR-009](0009-automation-engine-hardening.md) | Hardening the Automation Engine (`n8n`) | Accepted |
| [ADR-010](0010-cloudnativepg-ha.md) | Stateful PostgreSQL HA with CloudNativePG | Accepted (Updated v4.0) |
| [ADR-011](0011-oci-observability-and-dr.md) | Off-Cluster Observability and DR on OCI Mumbai | Accepted (Updated v4.0) |
| [ADR-012](0012-hybrid-zero-trust-identity.md) | Hybrid Access Control (Cloudflare Access + Tailscale) | Accepted |
| [ADR-013](0013-document-and-media-storage-tiering.md) | Document & Media Storage Placement | Accepted (Updated v4.0) |
| [ADR-014](0014-progressive-delivery-scoping.md) | Skip Canary Controllers (Flagger) for Small Workloads | Accepted |
| [ADR-015](0015-retire-ops-center-vm.md) | Retire `ops-center` VM (Local MinIO & Jump Host) | Accepted (Completed) |
| [ADR-016](0016-academy-lab-purge.md) | Purge Academy / Lab Zone Post-Certification | Accepted (Completed) |

---

## Known Limits Worth Calling Out Up Front

- **Single physical home host:** All three K3s VMs share one Intel Core i5 Mini PC. Power, broadband, or motherboard failure stops home workloads (observability, status, and docs stay up on OCI/Cloudflare).
- **Aging SATA HDD:** `/dev/sda` tracks `56` pending / `7` uncorrectable sectors, so it holds only regenerable `vzdump` cache; all live PVCs live on healthy NVMe (`18%` wear, `0` errors).
- **Not literally zero-cost:** Cloud compute/storage stay inside free tiers, but GCP Cloud KMS costs **`~$0.06/month`**, plus the domain renewal, home electricity (~15W idle), and owned hardware.
- **External dependencies:** Relies on Cloudflare, OCI, GCP, GitHub, and Tailscale.
- **Upcoming CNPG change:** Native `barmanObjectStore` is deprecated before CNPG `1.32.0` (currently chart `0.29.2` / operator `1.30.2`).
