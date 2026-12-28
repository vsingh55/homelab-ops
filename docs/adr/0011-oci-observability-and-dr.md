# ADR-011: Off-Cluster Observability and DR on OCI Mumbai

- **Status:** Accepted (Updated in v4.0 — full off-cluster stack)
- **Date:** September 2026 (Updated December 2026)

## Context
Running Prometheus, Grafana, Alertmanager, and Loki inside the home cluster means alerts die precisely when home power or broadband drops. Keeping all backups inside the Mini PC also fails the 3-2-1 rule.

## Decision
Separate observer from observed using **OCI Mumbai (`ap-mumbai-1`) Always-Free** resources (Terraform in `infrastructure/oci/`):
- **`oci-core-a1` (`A1.Flex`, `2 OCPU / 12 GB`, `50 GB` boot + `50 GB` decoupled `oci-data-obs` ext4):** Prometheus `v3.2.1` (`30d`), Alertmanager `v0.28.1` (`14` rules → 3 Discord channels), Loki `3.4.2` (`14d`), Grafana `11.5.2` (`telemetry.vijaysingh.cloud`), Glance `v0.8.8` + fail-closed Data Diode (`platform.vijaysingh.cloud`), and host-mode `cloudflared`.
- **`oci-uptime-kuma` (`E2.1.Micro`, DMZ, `50 GB`):** Public status checks (`status.vijaysingh.cloud`) + Alertmanager `Watchdog` (`2m`).
- **`oci-witness` (`E2.1.Micro`, Core, `50 GB`):** Secondary synthetic probe & Tailscale witness.
- **Total Block Storage:** `4 × 50 GB = 200 / 200 GB` Always-Free quota; OCI Bastion + Cloud Monitoring CPU/RAM alarms; public `:22` blocked on all three VMs.
- **Object Storage (`< 20 GB` free cap):** `homelab-cnpg-immutable` (CNPG WAL + base), `homelab-backups` (AES-256 `restic` from `pve` + 3 K3s nodes), and `homelab-terraform-state` (on-prem/OCI). *(GCP Terraform state & archived old Prom TSDB live on GCP GCS `homelab-vijay-tfstate` & `homelab-vijay-archive`.)*

## Consequences
- **Good:** Alerts, dashboards, logs, and status stay online during home outages; moving monitoring off K3s freed **~1.5 GiB RAM** on the Mini PC.
- **Trade-offs & Limits:** Depends on OCI Always-Free terms, regional A1 capacity, and the 7-day idle reclamation policy on low-CPU Micro VMs.

## Related
[ADR-002](0002-dual-tier-storage.md), [ADR-010](0010-cloudnativepg-ha.md), [ADR-015](0015-retire-ops-center-vm.md)
