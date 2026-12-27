# Homelab-Ops: Sovereign Cloud Infrastructure & GitOps Platform

<p align="center">
 <img src="https://img.shields.io/badge/Platform-Proxmox%20VE%209%20%7C%20K3s%20Kubernetes-orange?style=for-the-badge&logo=proxmox" alt="Platform" />
 <img src="https://img.shields.io/badge/GitOps-Flux%20CD%20v2-blue?style=for-the-badge&logo=flux" alt="GitOps" />
 <img src="https://img.shields.io/badge/Edge%20Ingress-Cloudflare%20Zero%20Trust-F38020?style=for-the-badge&logo=cloudflare" alt="Cloudflare" />
 <img src="https://img.shields.io/badge/Secrets-SOPS%20%2B%20Age%20%2B%20GCP%20KMS-green?style=for-the-badge&logo=gnupg" alt="SOPS" />
 <img src="https://img.shields.io/badge/Database-CloudNativePG%20HA-336791?style=for-the-badge&logo=postgresql" alt="PostgreSQL" />
 <img src="https://img.shields.io/badge/Cloud%20Support-OCI%20%26%20GCP%20Hybrid-C74634?style=for-the-badge&logo=oracle" alt="Cloud Support" />
 <img src="https://img.shields.io/badge/IaC-Terraform%20%2B%20Ansible-7B42BC?style=for-the-badge&logo=terraform" alt="Terraform" />
 <img src="https://img.shields.io/badge/FinOps-Cost--Optimized%20Footprint-success?style=for-the-badge" alt="FinOps" />
 <img src="https://img.shields.io/badge/Edge%20Latency-%3C15ms-brightgreen?style=for-the-badge" alt="Latency" />
 <img src="https://img.shields.io/badge/License-MIT-lightgrey?style=for-the-badge" alt="License" />
</p>

---

## Executive Overview: The Project at a Glance

**Homelab-Ops** is a production-grade, self-healing **Sovereign Cloud Platform** engineered on physical bare-metal hardware in Mumbai, India, integrated with supporting cloud infrastructure in **Oracle Cloud Infrastructure (OCI)** and **Google Cloud Platform (GCP)**.

This platform simulates enterprise-scale infrastructure engineering while operating under strict real-world constraints:

1. **Carrier-Grade NAT (CGNAT) Traversal:** Securely accepting external webhooks and public user traffic without exposing home router ports or relying on static IPv4 leasing.
2. **Deterministic GitOps Continuous Delivery:** Managing platform operators and applications declaratively with **Flux CD v2** and **Mozilla SOPS**, eliminating configuration drift and keeping secrets versioned safely in Git.
3. **Dual-Tier Hardware Economics:** Overcoming disk I/O bottlenecks on a single Mini PC by partitioning high-IOPS NVMe flash for database engines and durable SATA mechanical disks for multi-terabyte media and document archives.
4. **Hybrid Multi-Cloud Resilience:** Supplementing the on-premise sovereign cluster with cloud infrastructure across **Oracle Cloud Infrastructure (OCI)** and **Google Cloud Platform (GCP)** for out-of-band availability monitoring, remote state locking, and secondary cloud compute.

---

## Architecture & System Design

### 1. Live Architecture Topology (Generated as Code)
*Sovereign Proxmox VE 9 + K3s + Off-Cluster OCI Mumbai Observability + GCP Cloud KMS/WIF + Cloudflare Zero Trust:*

![Homelab Architecture](docs/diagrams/homelab-architecture.svg)

---

### 2. Animated Active Data & Control Flows
*4 active production flows (Public HTTPS/Zero-Trust, GitOps+SOPS, Off-Cluster Telemetry/Alerting, 3-2-1 Backups & CNPG PITR):*

![Homelab Traffic Flow](docs/diagrams/homelab-traffic-flow.svg)

---

---


## The Engineering Story: From Bare Metal to Sovereign GitOps

### Act I: The Bare-Metal Foundation
Every robust platform begins with physical constraints. The on-premise foundation is an ultra-efficient Intel Core i5 Mini PC with 16GB DDR4 RAM, a 256GB NVMe SSD, and a 1TB SATA mechanical drive. 

To convert this single machine into an enterprise platform, **Proxmox VE 9** (upgraded from 8) runs as the Type-1 hypervisor. By budgeting host resources strictly (`99-pve-fencing.conf`, `zstd: 1`) for the Debian kernel, memory caching, and backup snapshot compression, Kubernetes workloads run with strong memory headroom while safeguarding the physical host against out-of-memory (OOM) kernel panics.

### Act II: Conquering the Network (Zero Trust Ingress)
Residential internet connections rarely provide static public IP addresses and are almost universally bound behind **Carrier-Grade NAT (CGNAT)**, making traditional port-forwarding impossible or insecure.

- **The Evolution:** Early iterations explored cloud gateway relays. While functional, routing cross-continental traffic introduced latency hops and incurred ongoing NAT maintenance.
- **The Production Standard:** The platform upgraded to **Cloudflare Zero Trust Anycast Tunnels (`cloudflared`)**. Operating as an in-cluster deployment, `cloudflared` initiates outbound-only QUIC connections to Cloudflare's nearest edge data centers (Mumbai, Delhi, Chennai). Public webhooks and traffic terminate at the edge in **<15ms**, protected by Cloudflare WAF and DDoS mitigation, with **zero open inbound ports on the home firewall**.

### Act III: GitOps Continuous Delivery & In-Git Secrets
Operating infrastructure through manual `kubectl apply` commands or ad-hoc scripts leads to configuration drift and operational opacity.

The modern platform runs on pure **GitOps Continuous Delivery** powered by **Flux CD v2**:

- The cluster continuously synchronizes its desired state from this Git repository.
- Workload reconciliation is deterministically ordered: platform foundations (storage classes, operators, ingress daemons) must report healthy before application workloads are scheduled (`apps` depends on `platform`).
- Sensitive tokens and database passwords are encrypted declaratively using **Mozilla SOPS + Age**. Because secrets remain encrypted in Git, they can be safely reviewed in pull requests, while the in-cluster Flux decryptor hydrates them into memory without leaving plaintext traces on physical disks.
- **Zero-Trust Ephemeral CI/CD Automation:** Continuous integration workflows (such as automated documentation deployments) leverage **Zero-Trust Network Access (ZTNA)** via Tailscale. Instead of exposing Kubernetes API server ports to the public internet or maintaining static VPN credentials, cloud GitHub Actions runners authenticate dynamically using scoped OAuth clients (`tag:ci`), join an ephemeral WireGuard mesh, execute rolling updates, and self-terminate immediately upon job completion—ensuring zero permanent attack surfaces.

### Act IV: Storage Economics & Stateful High Availability
Single-node virtualization often stumbles when high-IOPS database queries compete with heavy background disk writes:

- **Storage Tiering:** Fast NVMe storage is dedicated strictly to the OS, K3s state, and PostgreSQL data files. Multi-terabyte document indexing (Paperless-ngx) and audio/book streaming libraries are routed directly to the high-capacity 1TB SATA mechanical disk.
- **Database Modernization:** Rather than deploying fragile, static database pods, relational data is managed by the **CloudNativePG Operator**. The operator provides automated PostgreSQL lifecycle management, health monitoring, self-healing failover, and Write-Ahead Log (WAL) archiving.

### Act V: Multi-Cloud Resilience (Oracle Cloud & Google Cloud Support)
A monitoring system running inside the cluster it is supposed to monitor cannot alert you when the cluster itself dies. Furthermore, local backups are vulnerable if the physical host suffers hardware failure.

To achieve enterprise-grade resilience, the architecture integrates **Oracle Cloud Infrastructure (OCI)** and **Google Cloud Platform (GCP)** support instances:

- **Out-of-Band Health Probes:** An independent cloud VM in OCI Mumbai runs **Uptime Kuma** plus the off-cluster **Prometheus + Alertmanager + Loki + Grafana** observability stack (`telemetry.vijaysingh.cloud`), polling endpoints over the public internet and dispatching severity-routed alerts to **Discord** (`#alerts-critical`, `#alerts-warning`, `#ops-info`) even if homelab broadband or power fails.
- **Remote State & Offsite Backup:** Terraform state is stored securely with remote locking in an OCI Object Storage S3-compatible backend, and nightly encrypted Restic backups are pushed offsite, fulfilling the **3-2-1 backup rule** (3 copies, 2 media types, 1 offsite).
- **Multi-Cloud Compute Support:** Supporting cloud virtual machines across OCI and GCP provide compute targets for auxiliary services and remote operations.

---

## Core Architecture Pillars

| Architectural Pillar | Core Technologies | How It Solves the Problem |
| :--- | :--- | :--- |
| **Zero-Trust Edge & Ingress** | Cloudflare Zero Trust, `cloudflared`, Traefik | Traverses CGNAT with outbound-only QUIC tunnels; provides edge WAF and reduces latency to <15ms with zero open router ports. |
| **GitOps Continuous Delivery** | Flux CD v2, Kustomize, GitHub | Pull-based reconciliation loop eliminates configuration drift; deterministic ordering ensures zero failed boots. |
| **In-Git Secret Decryption** | Mozilla SOPS, Age Cryptography | Secrets versioned declaratively in Git with asymmetric encryption; decrypted exclusively in-memory by Flux. |
| **Dual-Tier Storage Strategy** | NVMe Flash (256GB), SATA Mechanical (1TB) | Isolates high-IOPS database operations from bulk document indexing and media streaming workloads. |
| **Stateful Resilience & HA** | CloudNativePG (PostgreSQL Operator) | Self-healing relational database clustering with automated failover and continuous WAL archiving. |
| **Zero-Trust CI/CD Automation** | Tailscale Ephemeral Mesh, GitHub Actions | Connects cloud runners to private Kubernetes clusters via scoped OAuth and WireGuard; eliminates public API exposure and credential expiration. |
| **Multi-Cloud Support Plane** | OCI Mumbai, GCP Support VM, Uptime Kuma | Independent external heartbeat monitoring and remote state locking; operates even during power or ISP outages. |

---

## Application Fleet & Workload Catalog

Auto-generated directly from `kubernetes/apps/` and `kubernetes/platform/` (`python3 scripts/generate-repo-docs.py`):

<!-- BEGIN_AUTO:APP_FLEET -->
| Component | Namespace | Pinned Image | Public Hostname | StorageClass |
| :--- | :--- | :--- | :--- | :--- |
| `apps/bookorbit` | `media` | `docker.io/jvmilazz0/kavita:0.9.1@sha256:31181a32f0dd…` | `books.vijaysingh.cloud` | `local-path` |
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

## Physical Hardware & Resource Budgeting

```mermaid
pie title Mini PC 16GB RAM Allocation (3-VM Multi-Node K3s)
 "k3s-worker-01 (4.75 GiB)" : 4.75
 "k3s-worker-02 (4.75 GiB)" : 4.75
 "k3s-control-01 (3.0 GiB)" : 3.0
 "Proxmox VE Host & QEMU Margin (~3.0 GiB)" : 3.0
```

- **Physical Node:** Intel Core i5 Mini PC (4 Cores / 8 Threads)
- **Total Usable Host RAM:** `15,869 MiB` (16 GB DDR4)
- **3-VM Multi-Node K3s Cluster (`bpg/proxmox`, `15,360 MiB` allocated):**
  - **`k3s-control-01` (VM 501):** `2 vCPU`, `3,072 MiB`, `20 GB` thin NVMe, SQLite datastore, `CriticalAddonsOnly=true:NoSchedule`, `eviction-hard=memory.available<250Mi`.
  - **`k3s-worker-01` (VM 502):** `2 vCPU`, `4,864 MiB`, `30 GB` thin NVMe — `homepage`, `miniflux`, `linkding`, `ryot`, `postgres-ha` standby, `cloudflared` #1, `traefik` #1.
  - **`k3s-worker-02` (VM 503):** `2 vCPU`, `4,864 MiB`, `30 GB` thin NVMe — `n8n`, `paperless-ngx`, `paperless-redis`, `bookorbit`, `postgres-ha` primary, `cloudflared` #2, `traefik` #2.
- **Storage Posture (`₹0.00` NVMe Plan):** All active K3s PVCs live on healthy NVMe (`local-path`, 18% wear, 0 errors). The aging 1 TB SATA HDD serves strictly as regenerable local `vzdump` cache (`03:00 IST`, `zstd: 1`, `keep-last=3`) with baseline-aware SMART alerts.
- **Proxmox VE Host OS:** `99-pve-fencing.conf`, `zstd: 1`, `unattended-upgrades`, and ACME Let's Encrypt TLS (`pve.vijaysingh.cloud`).

---

## Architectural Evolution & Future Roadmap

In alignment with production platform engineering standards and peer review, the following improvements are prioritized on the active roadmap:

| Initiative | Operational Rationale | Architectural Solution | Status |
| :--- | :--- | :--- | :--- |
| **Out-of-Band Egress Origin Masking** | While Cloudflare Tunnels provide zero-trust inbound without open ports, pod-initiated egress routes via residential CGNAT. Routing *all* cluster egress through one VPS introduces a single outbound SPOF and double-hop latency. | **Deferred / Pragmatic Trade-off (Decision `#11`):** Keep direct CGNAT egress and enforce real lateral-movement isolation via internal Kubernetes **`NetworkPolicy`**. | ⚪ Deferred |
| **Hypervisor Lifecycle Upgrade (PVE 9)** | Proxmox VE 8 reached EOL. | Verified running **Proxmox VE 9.1.1** (`6.17.2-1-pve`) with `99-pve-fencing.conf`, `zstd: 1`, and `unattended-upgrades`. | ✅ Complete |
| **Guest VM Memory & Eviction Hardening** | Unconstrained workloads inside a 16 GB Mini PC risk OOM thrashing. | Moved heavy Prometheus/Grafana/Loki server stack off-cluster to OCI (**reclaims ~1.5 GiB RAM**); configured Kubelet `eviction-hard=memory.available<250Mi` on all 3 VMs. | ✅ Complete |
| **3-VM Multi-Node K3s Split** | Single K3s VM couples control plane, DB primary, and OCR bursts. | Live **3-VM cluster** (`k3s-control-01` 3 GiB + `k3s-worker-01/02` 4,864 MiB ea, `bpg/proxmox` verified TLS), `cloudflared` 2/2 HA + `traefik` 2/2 HA, all PVCs on healthy NVMe `local-path`, nightly `restic` across PVE + all 3 K3s nodes. Rook-Ceph/Longhorn stays deferred to 3 physical hosts. | ✅ Complete |

---

## Standard Engineering Documentation & Enterprise Handbook

Following CNCF and enterprise platform standards, all architecture specifications, flagship project case studies, and incident post-mortems are documented in the `docs/` hierarchy:

### 1. Production System Architecture (Single Source of Truth)
- **[01. System Architecture Overview](docs/architecture/01-system-overview.md)** — High-level multi-cloud hybrid topology, design goals, and component boundaries.
- **[02. Hardware & Virtualization](docs/architecture/02-hardware-and-virtualization.md)** — Bare-metal Mini PC specifications and Proxmox VE 9 memory fencing.
- **[03. Kubernetes & K3s Cluster](docs/architecture/03-kubernetes-k3s-cluster.md)** — 3-VM multi-node K3s cluster architecture, HA ingress, and namespaces.
- **[04. Zero-Trust Networking](docs/architecture/04-zero-trust-networking.md)** — Cloudflare Zero Trust Anycast Tunnels and Tailscale administrative mesh.
- **[05. Dual-Tier Storage Strategy](docs/architecture/05-dual-tier-storage.md)** — Partitioning high-IOPS NVMe flash from bulk mechanical SATA storage.

### 2. Featured Projects & Case Studies 
- **[Case Study: Zero-Trust Hybrid Ingress Engine](docs/projects/01-zero-trust-ingress.md)** — CGNAT traversal, Anycast edge routing, WAF, and <15ms latency.
- **[Case Study: Declarative GitOps & In-Git Secrets](docs/projects/02-gitops-and-sops.md)** — Continuous delivery via Flux CD v2 and Mozilla SOPS + Age encryption.
- **[Case Study: Stateful PostgreSQL Operator on Bare-Metal](docs/projects/03-cloudnativepg-ha.md)** — CloudNativePG high-availability operator, automated failover, and WAL archiving.
- **[Case Study: Multi-Cloud Resilience & Out-of-Band DR](docs/projects/04-multicloud-observability-dr.md)** — OCI Mumbai & GCP support compute, Uptime Kuma external probes, and 3-2-1 backup replication.
- **[Case Study: Autonomous Sysadmin & Patch Automation](docs/projects/05-autonomous-sysadmin-patching.md)** — Host OS patching engine, K3s cordon/drain coordination, and Renovate GitOps guardrails.

### 3. Architecture Decision Records (ADRs)
- **[Comprehensive ADR Register](docs/adr/README.md)** — 16 formal Architecture Decision Records documenting every pivotal architectural decision (ADR-001 through ADR-016), following the Michael Nygard standard.

### 4. Operations, DR Scenarios & Incident Templates
<!-- BEGIN_AUTO:RUNBOOK_INDEX -->
| Document | Path |
| :--- | :--- |
| Runbook: Backup & Disaster Recovery Operations | [`docs/runbooks/01-backup-and-disaster-recovery.md`](docs/runbooks/01-backup-and-disaster-recovery.md) |
| Runbook: Day-2 Cluster Operations & Maintenance | [`docs/runbooks/02-cluster-operations.md`](docs/runbooks/02-cluster-operations.md) |
| Runbook: Incident Response, Diagnostics & Triage Playbook | [`docs/runbooks/03-incident-response-and-triage.md`](docs/runbooks/03-incident-response-and-triage.md) |
| Phase 6 Cutover Runbook: `bpg/proxmox` + 3-VM Multi-Node K3s + NFS Tier 2 | [`docs/runbooks/04-phase-6-multinode-cutover.md`](docs/runbooks/04-phase-6-multinode-cutover.md) |
| DR Scenario 01: CloudNativePG PITR / Backup Recovery | [`docs/runbooks/dr-scenarios/01-cnpg-pitr-recovery.md`](docs/runbooks/dr-scenarios/01-cnpg-pitr-recovery.md) |
| DR Scenario 02: Offsite File & Config Recovery (`restic` → OCI) | [`docs/runbooks/dr-scenarios/02-restic-file-recovery.md`](docs/runbooks/dr-scenarios/02-restic-file-recovery.md) |
| DR Scenario 03: Home Power / ISP Outage Triage | [`docs/runbooks/dr-scenarios/03-home-power-isp-outage.md`](docs/runbooks/dr-scenarios/03-home-power-isp-outage.md) |
| DR Scenario 04: Proxmox Host / Disk Rebuild from Scratch | [`docs/runbooks/dr-scenarios/04-proxmox-nvme-rebuild.md`](docs/runbooks/dr-scenarios/04-proxmox-nvme-rebuild.md) |
| Incident Post-Mortem Template | [`docs/incidents/TEMPLATE.md`](docs/incidents/TEMPLATE.md) |
<!-- END_AUTO:RUNBOOK_INDEX -->

### 5. Infrastructure Modernization & Execution Phases
- **[Execution Master Index](docs/execution-phases/README.md)** — Comprehensive 7-phase execution records detailing the migration from legacy multi-bastion lab to single-node sovereign cloud.
- **[01. Architecture Baseline](docs/execution-phases/01-architecture-baseline.md)** & **[02. Codebase Pruning](docs/execution-phases/02-codebase-pruning.md)**
- **[03. Remote State Migration](docs/execution-phases/03-remote-state-migration.md)** & **[04. Hypervisor Consolidation](docs/execution-phases/04-proxmox-consolidation.md)**
- **[05. Edge Ingress & Registry](docs/execution-phases/05-edge-ingress-and-registry.md)** & **[06. GitOps & SOPS Secrets](docs/execution-phases/06-gitops-bootstrap-sops.md)**
- **[07. Fleet Deployment & ChatOps](docs/execution-phases/07-application-fleet-deployment.md)**

### 6. Historical Archive & Incident Post-Mortems (v1.0 & v2.0 Milestones)
- **[Engineering Archive Overview](docs/archive/README.md)** — Historical milestones, early technical challenges, and iterative migrations leading to v3.0.
- **[Bare-Metal Boot Failure Post-Mortem](docs/archive/post-mortems/01-debugging-boot-failure.md)** & **[WAN Connectivity Post-Mortem](docs/archive/post-mortems/02-debugging-wan-connectivity.md)**
- **[Ansible Automation Journey](docs/archive/post-mortems/04-ansible-automation-journey.md)** & **[Terraform Modularization](docs/archive/post-mortems/05-terraform-modularization.md)**
- **[Hybrid Cloud Automation Journal (n8n)](docs/archive/post-mortems/07-hybrid-cloud-automation-n8n.md)** & **[Self-Healing Watchdog](docs/archive/post-mortems/08-self-healing-watchdog.md)**

---

## Quick Operator Runbook

### Secret Encryption Workflow (SOPS + Age)
```bash
# Encrypt an updated Kubernetes Secret manifest before committing to Git
sops --encrypt --in-place kubernetes/apps/n8n/secret.enc.yaml

# Directly edit an encrypted secret file using your default editor
sops kubernetes/apps/n8n/secret.enc.yaml
```

### GitOps Synchronization
```bash
# Force immediate reconciliation of the platform layer
flux reconcile kustomization platform --with-source

# Force immediate reconciliation of the application layer
flux reconcile kustomization apps --with-source
```

### Out-of-Band Host Administration (Tailscale Mesh)
```bash
# Direct SSH access to the Proxmox VE hypervisor (Tailscale mesh)
ssh root@<tailscale-mesh-host>

# Direct SSH access to the Production K3s node
ssh devops@<k3s-node-lan-ip>

# Inspect active Cloudflare tunnel connections
kubectl logs -n cloudflared -l app.kubernetes.io/name=cloudflared --tail=50
```

---

## Engineering Leadership & Contacts

**Vijay Singh** — DevOps & Platform Engineer 

- **GitHub:** [@vsingh55](https://github.com/vsingh55) 
- **Public Showcase (Glance + Data Diode):** [https://platform.vijaysingh.cloud](https://platform.vijaysingh.cloud) 
- **Documentation Portal:** [https://docs.vijaysingh.cloud](https://docs.vijaysingh.cloud) 
- **Homelab Command Center:** [https://hub.vijaysingh.cloud](https://hub.vijaysingh.cloud) 
- **System Status & Uptime:** [https://status.vijaysingh.cloud](https://status.vijaysingh.cloud) 

---

<p align="center">
 <sub>Engineered with precision, operational discipline, and pride in sovereign platform engineering.</sub>
</p>