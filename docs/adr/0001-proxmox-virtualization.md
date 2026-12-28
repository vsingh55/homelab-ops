# ADR-001: Bare-Metal Virtualization with Proxmox VE

- **Status:** Accepted (Updated in v4.0 for 3-VM K3s layout)
- **Date:** December 2025 (Updated December 2026)

## Context
The home lab runs on a single Intel Core i5 Mini PC (4 cores / 8 threads, `15,869 MiB` usable DDR4 RAM). Running workloads directly on bare-metal Ubuntu makes snapshots, kernel isolation, and rebuilds harder.

## Decision
Use **Proxmox VE** (currently `9.1.1`, Debian 13, kernel `6.17.2-1-pve`) as the Type-1 hypervisor with strict memory fencing (`/etc/sysctl.d/99-pve-fencing.conf`) and `zstd --threads=1` backups.

- **Dec 2025 (v1–v2):** Split into `ops-center` (VM 900), `k3s-prod` (VM 500), and an Academy lab zone.
- **Sept 2026 (v3.0):** Retired `ops-center` ([ADR-015](0015-retire-ops-center-vm.md)) and the Academy zone ([ADR-016](0016-academy-lab-purge.md)), leaving one `k3s-prod` VM.
- **Dec 2026 (v4.0):** Replaced single VM 500 with three Ubuntu 24.04 VMs managed via `bpg/proxmox` (verified ACME TLS): `k3s-control-01` (`3,072 MiB`), `k3s-worker-01` (`4,864 MiB`), and `k3s-worker-02` (`4,864 MiB`) — `12,800 MiB` total, leaving `3,069 MiB` for Proxmox host + QEMU overhead.

## Alternatives Considered
- **Bare-metal Ubuntu + Docker Compose:** Lower RAM overhead, but no VM-level snapshots or multi-node K3s testing.
- **VMware ESXi:** Licensing changes and weaker consumer Mini PC NIC support.

## Consequences
- **Good:** Clean VM snapshots (`vzdump`), API-driven Terraform management, and separate control-plane vs worker failure boundaries inside one host.
- **Trade-offs & Limits:** Virtualization uses ~3 GiB of host memory, and all three VMs still share **one physical Mini PC** — a motherboard or power outage takes down every local VM at once.

## Related
[ADR-002](0002-dual-tier-storage.md), [ADR-005](0005-tailscale-mesh-overlay.md), [ADR-015](0015-retire-ops-center-vm.md), [ADR-016](0016-academy-lab-purge.md)
