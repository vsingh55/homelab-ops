# Case Study: Off-Cluster Observability, Alerting & Public Data Diode

- **Related ADRs:** [ADR-002](../adr/0002-dual-tier-storage.md), [ADR-011](../adr/0011-oci-observability-and-dr.md), [ADR-015](../adr/0015-retire-ops-center-vm.md)
- **Code paths:** `infrastructure/oci/observability/`, `infrastructure/oci/glance/`, `scripts/data-diode/`, `kubernetes/platform/monitoring-agent/`

![Off-Cluster Observability, Alerting & Public Data Diode](../diagrams/oci-observability-alerting.svg)

---

## Problem
If Prometheus, Alertmanager, Loki, and Grafana live inside the home cluster, they die at the exact moment home power or broadband fails — meaning zero alerts when you actually need them. They also ate ~1.5 GiB RAM on the 16 GB Mini PC.

## What Runs Now on OCI Mumbai (`ap-mumbai-1`)
- **`oci-core-a1` (`A1.Flex`, `2 OCPU / 12 GB`, `50 GB` boot + `50 GB` decoupled `oci-data-obs` ext4):**
  - Prometheus `v3.2.1` (`30d` TSDB, `5/5` targets scraped over Tailscale; `:9090` never public)
  - Alertmanager `v0.28.1` (`14` PromQL rules → 3 Discord channels: `#alerts-critical`, `#alerts-warning`, `#ops-info`)
  - Loki `3.4.2` (`14d` compressed logs; `SilentNodeLogs` > 30m)
  - Grafana `11.5.2` (`telemetry.vijaysingh.cloud`, gated by Cloudflare Access SSO)
  - Glance `v0.8.8` + fail-closed **Data Diode** (`60s` systemd timer, directory mount `./assets:/app/assets:ro` to avoid single-file bind-mount inode freeze) publishing `platform.vijaysingh.cloud`
- **`oci-uptime-kuma` (`E2.1.Micro`, DMZ, `50 GB`):** Public status checks (`status.vijaysingh.cloud`) + Alertmanager `Watchdog` heartbeat (`2m`).
- **`oci-witness` (`E2.1.Micro`, Core, `50 GB`):** Secondary synthetic probe & Tailscale witness.
- **OCI self-monitoring:** `oci-core-a1-cpu-high` (>85%) and `oci-core-a1-memory-high` (>90%) Cloud Monitoring alarms + OCI Bastion break-glass.
- **Home side:** Read-only `pve` exporters (`:9100`, `:9633`, `:9221` bound to Tailscale) + lean K3s agents (`prometheus-agent`, `kube-state-metrics`, `node-exporter`, `fluent-bit` dropping `/healthz` and `/ready`).

---

## Offsite Backups & Measured Drills
- **OCI Object Storage (`< 20 GB` free cap):** `homelab-cnpg-immutable` (`postgres-ha-v2`, **`130s`** drill), `homelab-backups` (staggered `restic` across `pve` `04:00`, `worker-02` `04:10`, `worker-01` `04:15`, `control-01` `04:20 IST`, **`21s`** drill), and `homelab-terraform-state` (on-prem/OCI).
- **GCP GCS (`us-east1`):** `homelab-vijay-tfstate` (versioned, nightly WIF drift) and `homelab-vijay-archive` (archived old Prometheus TSDB).

## Data Diode Security Model
`scripts/data-diode/export_summary.py` builds `summary.json` using an explicit field allow-list plus a deny-regex blocking internal IPs (`192.168.*`, `10.42.*`, `100.*`), `.ts.net`, `.svc.cluster.local`, and secret-like strings. It writes atomically via `os.replace()` inside a mounted directory so Docker always serves the newest inode (`7/7` unit tests passing).

## Honest Limits
- Relies on OCI Always-Free terms, regional A1 capacity, and avoiding 7-day idle reclamation on `E2.1.Micro` nodes.
- Single home site means there is no automatic warm failover site for home apps — OCI preserves visibility, status, docs, and backups.
