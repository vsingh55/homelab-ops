# Homelab-Ops

A self-hosted hybrid-cloud homelab built with production habits.

It runs a 3-VM K3s cluster on a single Intel Core i5 Mini PC at home (Proxmox VE 9), paired with off-cluster monitoring, backups, and a public status page on Oracle Cloud Mumbai (`ap-mumbai-1`), plus Cloudflare Zero Trust at the edge and GCP Cloud KMS / WIF for backup key recovery and nightly drift checks. Everything active is declared in this repo and reconciled via Terraform, Ansible, Flux CD v2, and SHA-pinned GitHub Actions.

---

## Live Links

- **Public status & live telemetry portal (Glance + Data Diode):** https://platform.vijaysingh.cloud
- **Engineering handbook (Cloudflare Pages):** https://docs.vijaysingh.cloud
- **Uptime Kuma status page:** https://status.vijaysingh.cloud
- **Private apps (gated by Cloudflare Access SSO + MFA):** `hub` (Homepage), `telemetry` (Grafana), `ocr` (Paperless-ngx), `books` (Kavita), `rss` (Miniflux), `links` (Linkding), `health` (Ryot), and `hooks` (n8n UI; `/webhook/*` bypasses SSO)

---

## How It Fits Together

![Homelab-Ops Hybrid-Cloud Architecture](docs/diagrams/homelab-architecture.svg)

### Active Data & Control Flows

![Four active traffic and control flows](docs/diagrams/homelab-traffic-flow.svg)

1. **Public HTTPS ingress:** Requests hit Cloudflare (WAF, HSTS, CSP, Access SSO) and travel down outbound-only QUIC tunnels to `cloudflared` (`2/2`) and Traefik (`2/2`) on the two K3s workers. Zero home router ports are open.
2. **GitOps delivery:** Changes go through pull requests gated by the `protect-main` Ruleset (`Gitleaks v3.0.0`, `kubeconform`, `terraform fmt/validate`, `promtool`, `yamllint`, and `generate-repo-docs.py --check`). Flux CD v2 polls `main` every `1m` and applies `flux-system` → `platform` → `apps` every `10m`.
3. **Off-cluster observability:** Lightweight agents on Proxmox and K3s push metrics and filtered logs over Tailscale to Prometheus, Alertmanager, Loki, and Grafana on OCI Mumbai (`oci-core-a1`). Moving monitoring off the Mini PC freed ~1.5 GiB RAM and keeps alerts alive during home power or ISP outages.
4. **3-2-1 backups & PITR:** Local `vzdump` runs at `03:00 IST` (`zstd:1`, `keep-last=3`). CloudNativePG streams WAL + daily `03:00 IST` base backups (`serverName: postgres-ha-v2`) to versioned OCI Object Storage (`homelab-cnpg-immutable`). Staggered `restic` jobs (`04:00`–`04:20 IST`) encrypt configs and live PVCs to `homelab-backups`.

---

## Measured Numbers & Honest Caveats

I try to list only numbers that were actually measured, along with the real limits of running a home lab:

| Area | Measured Value / Fact |
| :--- | :--- |
| **CNPG database restore drill** | **`130s`** (`scripts/dr-drill-cnpg.sh`, isolated `dr-drill-cnpg` restore of `postgres-ha-v2-verified`) |
| **Restic offsite file drill** | **`21s`** (`scripts/dr-drill-restic.sh`, 5% read check + SHA-256 parity) |
| **Public HTTPS TTFB from OCI Mumbai** | **`45–171 ms`** across `platform`, `docs`, `status`, and Access-gated routes |
| **Auth matrix verification** | **`13 / 13`** routes checked (`200` public, `302` Access SSO, `404` webhook bypass probe) |
| **Dual-key SOPS recovery** | **`8 / 8`** `*.enc.yaml` files tested with `SOPS_AGE_KEY_FILE=/dev/null` (GCP Cloud KMS only) |
| **Public SSH on OCI VMs** | **`0 / 3`** hosts reachable on `:22` publicly (blocked at both OCI NSG/SL and UFW; Tailscale only) |
| **Running cost** | Cloud compute/storage stay inside free tiers; **GCP Cloud KMS costs `~$0.06/month`**, plus domain renewal, home electricity (~15W idle), and owned hardware |

**Known limits:**
- **Single physical home host:** All three K3s VMs share one Mini PC. Home power, residential ISP (best-effort uptime), or motherboard failure stops every home workload — OCI observability, Uptime Kuma, Glance, and Cloudflare Pages docs stay up.
- **Aging SATA HDD:** `/dev/sda` (`TOSHIBA MQ01ABD100`) reports `56` pending and `7` uncorrectable sectors (`0` reallocated). Under a zero new-hardware budget, it holds only regenerable `vzdump` cache; every live PVC sits on healthy NVMe (`18%` wear, `47°C`, `0` media errors).
- **External dependencies:** Depends on Cloudflare, Oracle Cloud, Google Cloud, GitHub, and Tailscale.
- **Direct home egress:** Pod-initiated outbound traffic exits via residential CGNAT (a single-VPS egress proxy was skipped to avoid an outbound single point of failure; `NetworkPolicy` isolates internal traffic).
- **Upcoming CNPG change:** Native `barmanObjectStore` is deprecated upstream before CNPG `1.32.0` (currently chart `0.29.2` / operator `1.30.2`).

---

## Hardware & 3-VM Cluster Layout

![Proxmox VE 9 3-VM K3s topology](docs/diagrams/k3s-3vm-topology.svg)

Usable RAM on `pve` (Proxmox VE `9.1.1`): **`15,869 MiB`** (`12,800 MiB` assigned to the three Ubuntu 24.04 VMs + `3,069 MiB` for Proxmox host OS and QEMU overhead).

- **`k3s-control-01` (VM 501):** `2 vCPU`, `3,072 MiB`, `20 GB` thin NVMe, embedded SQLite (no etcd overhead), `CriticalAddonsOnly=true:NoSchedule`.
- **`k3s-worker-01` (VM 502):** `2 vCPU`, `4,864 MiB`, `30 GB` thin NVMe — `cloudflared #1`, `traefik #1`, `postgres-ha` peer, `homepage`, `miniflux`, `linkding`, `ryot`, lean monitoring agents.
- **`k3s-worker-02` (VM 503):** `2 vCPU`, `4,864 MiB`, `30 GB` thin NVMe — `cloudflared #2`, `traefik #2`, `postgres-ha` peer, `n8n`, `paperless-ngx` + Redis, `bookorbit` (Kavita).

---

## Repository Map

```text
homelab-ops/
├── kubernetes/       # Flux bootstrap, platform operators, and app manifests
├── infrastructure/   # Terraform roots (on-prem, oci, gcp, cloudflare) + Glance & OCI observability
├── configuration/    # Ansible playbooks and roles (patching, bootstrap, Traefik)
├── scripts/          # Data Diode exporter + unit tests, DR drill scripts, auto-doc generator
├── docs/             # Handbook: architecture, case studies, 16 ADRs, runbooks, 7 SVGs, archive
├── .github/          # SHA-pinned node24 CI workflows, Renovate config, drift check
└── mkdocs.yml        # Docs site config (deployed to Cloudflare Pages)
```

---

## Application Fleet (Auto-Generated)

Generated directly from `kubernetes/apps/` and `kubernetes/platform/` by `python3 scripts/generate-repo-docs.py`:

<!-- BEGIN_AUTO:APP_FLEET -->
| Component | Namespace | Pinned Image | Public Hostname | StorageClass |
| :--- | :--- | :--- | :--- | :--- |
| `apps/audiobookshelf` | `media` | `ghcr.io/advplyr/audiobookshelf:3.0.1@sha256:75bb72d40f0b…` | `audio.vijaysingh.cloud` | `local-path` |
| `apps/bookorbit` | `media` | `docker.io/jvmilazz0/kavita:0.9.1@sha256:31181a32f0dd…` | `books.vijaysingh.cloud` | `local-path` |
| `apps/jellyfin` | `media` | `docker.io/jellyfin/jellyfin:12.4@sha256:fea863d0cd9e…` | `media.vijaysingh.cloud` | `local-path`, `static-nfs` |
| `apps/linkding` | `productivity` | `docker.io/sissbruecker/linkding:1.47.0@sha256:e35cb50e0581…` | `links.vijaysingh.cloud` | `local-path` |
| `apps/miniflux` | `productivity` | `docker.io/miniflux/miniflux:2.3.7@sha256:7dee4a95e5b8…` | `rss.vijaysingh.cloud` | — |
| `apps/n8n` | `automation` | `docker.io/n8nio/n8n:2.41.6@sha256:87e0bab2c931…` | `hooks.vijaysingh.cloud` | `local-path` |
| `apps/paperless` | `documents` | `docker.io/library/redis:7.4.11-alpine@sha256:858f009f9709…`<br>`ghcr.io/paperless-ngx/paperless-ngx:3.5.1@sha256:8508853b8a0f…` | `ocr.vijaysingh.cloud` | `local-path` |
| `apps/ryot` | `health` | `ghcr.io/ignisda/ryot:v10.7.1@sha256:9c3fd6f34fe3…` | `health.vijaysingh.cloud` | `local-path` |
| `platform/cloudflared` | `cloudflared` | `docker.io/cloudflare/cloudflared:2026.12.2@sha256:1984c699f486…` | — | — |
| `platform/flux-notifications` | `cnpg-system`, `flux-system` | *(Helm/CRD)* | — | — |
| `platform/homepage` | `platform` | `ghcr.io/gethomepage/homepage:v2.9.1@sha256:62d91aa40aaa…` | `hub.vijaysingh.cloud` | — |
| `platform/kwatch` | `kwatch` | `ghcr.io/abahmed/kwatch:v0.10.5@sha256:99db6a2cd103…` | — | — |
| `platform/monitoring-agent` | `monitoring-agent` | `cr.fluentbit.io/fluent/fluent-bit:3.2.8`<br>`prom/node-exporter:v1.9.0` | — | — |
| `platform/postgres-operator` | `database`, `flux-system` | *(Helm/CRD)* | — | — |
<!-- END_AUTO:APP_FLEET -->

---

## Documentation

- **Architecture:** [01 Overview](docs/architecture/01-system-overview.md) · [02 Hardware & Proxmox](docs/architecture/02-hardware-and-virtualization.md) · [03 K3s Cluster](docs/architecture/03-kubernetes-k3s-cluster.md) · [04 Networking & Access](docs/architecture/04-zero-trust-networking.md) · [05 Storage & Backups](docs/architecture/05-dual-tier-storage.md)
- **Case Studies:** [01 Zero-Trust Ingress](docs/projects/01-zero-trust-ingress.md) · [02 GitOps & SOPS](docs/projects/02-gitops-and-sops.md) · [03 CloudNativePG HA](docs/projects/03-cloudnativepg-ha.md) · [04 Off-Cluster Observability & DR](docs/projects/04-multicloud-observability-dr.md) · [05 Automated OS Patching & Renovate](docs/projects/05-autonomous-sysadmin-patching.md)
- **ADRs:** [16 individual Architecture Decision Records](docs/adr/README.md) (`0001`–`0016`)
- **History:** Older v1/v2 post-mortems and v3 execution notes live under [`docs/archive/`](docs/archive/README.md).

### Runbooks & DR Scenarios (Auto-Generated)

<!-- BEGIN_AUTO:RUNBOOK_INDEX -->
| Document | Path |
| :--- | :--- |
| Runbook: Backup & Disaster Recovery Operations | [`docs/runbooks/01-backup-and-disaster-recovery.md`](docs/runbooks/01-backup-and-disaster-recovery.md) |
| Runbook: Day-2 Cluster Operations | [`docs/runbooks/02-cluster-operations.md`](docs/runbooks/02-cluster-operations.md) |
| Runbook: Incident Response & Triage | [`docs/runbooks/03-incident-response-and-triage.md`](docs/runbooks/03-incident-response-and-triage.md) |
| 3-VM Multi-Node K3s Cutover Notes (Completed Reference) | [`docs/runbooks/04-phase-6-multinode-cutover.md`](docs/runbooks/04-phase-6-multinode-cutover.md) |
| DR Scenario 01: CloudNativePG PITR / Backup Recovery | [`docs/runbooks/dr-scenarios/01-cnpg-pitr-recovery.md`](docs/runbooks/dr-scenarios/01-cnpg-pitr-recovery.md) |
| DR Scenario 02: Offsite File & Config Recovery (`restic` → OCI) | [`docs/runbooks/dr-scenarios/02-restic-file-recovery.md`](docs/runbooks/dr-scenarios/02-restic-file-recovery.md) |
| DR Scenario 03: Home Power / ISP Outage Triage | [`docs/runbooks/dr-scenarios/03-home-power-isp-outage.md`](docs/runbooks/dr-scenarios/03-home-power-isp-outage.md) |
| DR Scenario 04: Proxmox Host / NVMe Rebuild from Scratch | [`docs/runbooks/dr-scenarios/04-proxmox-nvme-rebuild.md`](docs/runbooks/dr-scenarios/04-proxmox-nvme-rebuild.md) |
| Incident Post-Mortem Template | [`docs/incidents/TEMPLATE.md`](docs/incidents/TEMPLATE.md) |
<!-- END_AUTO:RUNBOOK_INDEX -->

---

## Common Commands

```bash
# Edit an encrypted Kubernetes Secret (dual-key: age + GCP Cloud KMS)
sops kubernetes/apps/n8n/secrets.enc.yaml

# Force Flux reconciliation after merging to main
flux reconcile kustomization platform --with-source
flux reconcile kustomization apps --with-source

# Regenerate all 7 vector diagrams and auto-doc tables
python3 docs/diagrams/build_diagrams.py --sync-glance
python3 scripts/generate-repo-docs.py --check

# Run Data Diode unit tests
python3 -m unittest scripts/data-diode/test_data_diode.py
```

---

## Maintainer

**Vijay Kumar Singh** — DevOps & Platform Engineer  
[Portfolio](https://vijaysingh.cloud) · [GitHub](https://github.com/vsingh55) · [Public Status Portal](https://platform.vijaysingh.cloud) · [Docs](https://docs.vijaysingh.cloud) · [License](LICENSE)
