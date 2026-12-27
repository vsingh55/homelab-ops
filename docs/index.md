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

### High-Level Platform Topology

The interactive topology below illustrates how external client traffic enters through Cloudflare Zero Trust, reaches the sovereign bare-metal cluster via outbound QUIC tunnels, and connects to persistent databases and multi-cloud resilience monitors:

```mermaid
graph TD
    classDef edge fill:#0f172a,stroke:#06b6d4,stroke-width:2px,color:#f8fafc;
    classDef cluster fill:#1e293b,stroke:#8b5cf6,stroke-width:2px,color:#f8fafc;
    classDef cloud fill:#0284c7,stroke:#38bdf8,stroke-width:2px,color:#ffffff;
    classDef storage fill:#334155,stroke:#e2e8f0,stroke-width:1px,color:#f8fafc;

    subgraph Internet_Edge["Global Anycast Edge"]
        User["Public Client / Webhook"]:::edge -->|HTTPS / &lt;15ms| CF["Cloudflare Zero Trust Edge"]:::edge
    end

    subgraph Bare_Metal["Sovereign Bare-Metal (Mumbai, India)"]
        CF -->|Outbound QUIC Tunnel| Tunnel["cloudflared Connector"]:::cluster
        Tunnel --> Traefik["Traefik Ingress Controller"]:::cluster
        
        Traefik --> AppFleet["Application Fleet (n8n, Paperless, BookOrbit, Ryot)"]:::cluster
        AppFleet --> CNPG["CloudNativePG PostgreSQL Cluster"]:::cluster
        
        CNPG --> NVMe[("Tier 1: 256GB NVMe Flash")]:::storage
        AppFleet --> SATA[("Tier 2: 1TB SATA HDD")]:::storage
        
        Flux["Flux CD v2 Controller"]:::cluster -.->|Reconciles State| AppFleet
        GitRepo[("GitHub GitOps Repository")]:::edge -.->|Git Pull| Flux
    end

    subgraph Multi_Cloud["Hybrid Cloud Resilience"]
        Kuma["OCI Mumbai (Uptime Kuma)"]:::cloud -->|Public Health Probes| CF
        Kuma -.->|Alerts| Discord["Discord Webhooks"]:::cloud
    end
```

---


The platform architecture is organized into three distinct structural diagrams:

### 1. Live Architecture Topology (Generated as Code)
*Sovereign Proxmox VE 9 + K3s + Off-Cluster OCI Mumbai Observability + GCP Cloud KMS/WIF + Cloudflare Zero Trust:*

![Homelab Architecture](diagrams/homelab-architecture.svg)

---

### 2. Animated Active Data & Control Flows
*4 active production flows (Public HTTPS/Zero-Trust, GitOps+SOPS, Off-Cluster Telemetry/Alerting, 3-2-1 Backups & CNPG PITR):*

![Homelab Traffic Flow](diagrams/homelab-traffic-flow.svg)

---

## The Engineering Story: From Bare Metal to Sovereign GitOps

### Act I: The Bare-Metal Foundation
Every robust platform begins with physical constraints. The on-premise foundation is an ultra-efficient Intel Core i5 Mini PC with 16GB DDR4 RAM, a 256GB NVMe SSD, and a 1TB SATA mechanical drive. 

To convert this single machine into an enterprise platform, **Proxmox VE 9** (upgraded from 8) runs as the Type-1 hypervisor with host memory fencing (`99-pve-fencing.conf`, `zstd: 1`) safeguarding the Debian kernel while giving Kubernetes workloads strong memory headroom.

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

### Act IV: Storage Economics & Stateful High Availability
Single-node virtualization often stumbles when high-IOPS database queries compete with heavy background disk writes:

- **Storage Tiering:** Fast NVMe storage is dedicated strictly to the OS, K3s state, and PostgreSQL data files. Multi-terabyte document indexing (Paperless-ngx) and audio/book streaming libraries are routed directly to the high-capacity 1TB SATA mechanical disk.
- **Database Modernization:** Rather than deploying fragile, static database pods, relational data is managed by the **CloudNativePG Operator**. The operator provides automated PostgreSQL lifecycle management, health monitoring, self-healing failover, and Write-Ahead Log (WAL) archiving.

### Act V: Multi-Cloud Resilience (Oracle Cloud & Google Cloud Support)
A monitoring system running inside the cluster it is supposed to monitor cannot alert you when the cluster itself dies. Furthermore, local backups are vulnerable if the physical host suffers hardware failure.

To achieve enterprise-grade resilience, the architecture integrates **Oracle Cloud Infrastructure (OCI)** and **Google Cloud Platform (GCP)** support instances:

- **Out-of-Band Health Probes:** An independent cloud VM in OCI Mumbai runs **Uptime Kuma**, continuously polling public endpoints over the public internet and dispatching alerts to Discord if homelab broadband or power fails.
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
| **Multi-Cloud Support Plane** | OCI Mumbai, GCP Support VM, Uptime Kuma | Independent external heartbeat monitoring and remote state locking; operates even during power or ISP outages. |

---

## Application Fleet & Workload Catalog

All services are containerized, declared in Git, and routed through Cloudflare Zero Trust:

| Workload Domain | Component / Service | In-Repo Kubernetes Manifests | Production Role & Engineering Function |
| :--- | :--- | :--- | :--- |
| **Platform & Security** | `cloudflared` | [`kubernetes/platform/cloudflared/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/cloudflared) | High-availability Anycast edge ingress tunnel |
| | `postgres-operator` | [`kubernetes/platform/postgres-operator/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/postgres-operator) | CloudNativePG enterprise PostgreSQL lifecycle operator |
| | `homepage` | [`kubernetes/platform/homepage/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/homepage) | Homelab Command Center (Live CPU/RAM & status portal) |
| **Platform & Security** | `monitoring-agent` | [`kubernetes/platform/monitoring-agent/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/monitoring-agent) | Lean Prometheus Agent (`remote_write`) + Fluent Bit + exporters shipping to OCI Mumbai |
| | `flux-notifications` | [`kubernetes/platform/flux-notifications/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/flux-notifications) | Flux `notification-controller` alerts → Discord (`#ops-info`) |
| | `kwatch` | [`kubernetes/platform/kwatch/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/kwatch) | Instant Discord notifier for crashed pods |
| | `docs` | Cloudflare Pages (`docs-pages.yml`) | MkDocs Material engineering handbook (`docs.vijaysingh.cloud`) |
| **Operations & Automation** | `n8n` | [`kubernetes/apps/n8n/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/n8n) | Hardened event-driven workflow automation engine |
| **Sovereign Documents & Media** | `paperless-ngx` | [`kubernetes/apps/paperless/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/paperless) | OCR document ingestion, tagging, and search archive (1TB HDD) |
| | `bookorbit` | [`kubernetes/apps/bookorbit/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/bookorbit) | Multi-user digital book library & sync manager (1TB HDD) |
| **Productivity & Utilities** | `miniflux` | [`kubernetes/apps/miniflux/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/miniflux) | Ultra-fast, lightweight Go RSS reader |
| | `linkding` | [`kubernetes/apps/linkding/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/linkding) | Bookmarking service with tag search |
| | `ryot` | [`kubernetes/apps/ryot/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/ryot) | Fitness analytics and workout tracking platform (`health.vijaysingh.cloud`) |
| **Bootstrapping & Fleet** | `bootstrap` | [`kubernetes/bootstrap/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/bootstrap) | Flux CD root sync definitions and dependency sequencing |

---

## Physical Hardware & Resource Budgeting

| Resource Domain | Allocated Hardware | Role & Engineering Purpose |
| :--- | :--- | :--- |
| **Host System RAM** | 15,869 MiB usable (16 GB DDR4) | Live 3-VM K3s cluster: `k3s-control-01` (`3,072 MiB`) + `k3s-worker-01` (`4,864 MiB`) + `k3s-worker-02` (`4,864 MiB`, `15,360 MiB` total). |
| **Compute Core Budget** | Intel Core i5 (4C / 8T) | `2 vCPU` per VM across control plane and 2 workers. |
| **Tier 1: Hot NVMe Flash** | 256GB PCIe M.2 SSD | Proxmox host root, all 3 VM disks, CNPG PostgreSQL, and **all active app PVCs** (`local-path`). |
| **Tier 2: Cold Mechanical** | 1TB 2.5" SATA HDD | Regenerable local `vzdump` cache only (`03:00 IST`, `zstd: 1`, `keep-last=3`); baseline SMART alerts active. |

---

## Architectural Evolution & Future Roadmap

In alignment with production platform engineering standards and peer review, the following improvements are prioritized on the active roadmap:

| Initiative | Operational Rationale | Architectural Solution | Status |
| :--- | :--- | :--- | :--- |
| **Out-of-Band Egress Origin Masking** | Routing *all* cluster egress through one VPS introduces a single outbound SPOF and double-hop latency. | **Deferred (Decision `#11`):** Keep direct CGNAT egress; enforce lateral isolation via K8s **`NetworkPolicy`**. | ⚪ Deferred |
| **Hypervisor Lifecycle Upgrade (PVE 9)** | Proxmox VE 8 reached EOL. | Running **Proxmox VE 9.1.1** (`6.17.2-1-pve`) with `99-pve-fencing.conf`, `zstd: 1`, and `unattended-upgrades`. | ✅ Complete |
| **Guest VM Memory & Eviction Hardening** | Unconstrained workloads risk OOM thrashing on a 16 GB node. | Moved heavy Prometheus/Grafana/Loki server stack off-cluster to OCI (**reclaims ~1.5 GiB RAM**); Kubelet `eviction-hard=memory.available<250Mi` on all 3 VMs. | ✅ Complete |
| **3-VM Multi-Node K3s Split** | Single K3s VM couples control plane, DB primary, and OCR bursts. | Live **3-VM cluster** (`k3s-control-01` 3 GiB + 2 workers `4,864 MiB` ea, `cloudflared` 2/2 HA, `traefik` 2/2 HA, all PVCs on NVMe `local-path`). Rook-Ceph/Longhorn deferred to 3 physical hosts. | ✅ Complete |

---

## Standard Engineering Documentation & Enterprise Handbook

Following CNCF and enterprise platform standards, all architecture specifications, flagship project case studies, and incident post-mortems are documented in the sections below:

### 1. Production System Architecture (Single Source of Truth)
- **[01. System Architecture Overview](architecture/01-system-overview.md)** — High-level multi-cloud hybrid topology, design goals, and component boundaries.
- **[02. Hardware & Virtualization](architecture/02-hardware-and-virtualization.md)** — Bare-metal Mini PC specifications and Proxmox VE 9 memory fencing.
- **[03. Kubernetes & K3s Cluster](architecture/03-kubernetes-k3s-cluster.md)** — 3-VM multi-node K3s cluster architecture, HA ingress, and namespaces.
- **[04. Zero-Trust Networking](architecture/04-zero-trust-networking.md)** — Cloudflare Zero Trust Anycast Tunnels and Tailscale administrative mesh.
- **[05. Dual-Tier Storage Strategy](architecture/05-dual-tier-storage.md)** — Partitioning high-IOPS NVMe flash from bulk mechanical SATA storage.

### 2. Featured Projects & Case Studies
- **[Case Study: Zero-Trust Hybrid Ingress Engine](projects/01-zero-trust-ingress.md)** — CGNAT traversal, Anycast edge routing, WAF, and <15ms latency.
- **[Case Study: Declarative GitOps & In-Git Secrets](projects/02-gitops-and-sops.md)** — Continuous delivery via Flux CD v2 and Mozilla SOPS + Age encryption.
- **[Case Study: Stateful PostgreSQL Operator on Bare-Metal](projects/03-cloudnativepg-ha.md)** — CloudNativePG high-availability operator, automated failover, and WAL archiving.
- **[Case Study: Multi-Cloud Resilience & Out-of-Band DR](projects/04-multicloud-observability-dr.md)** — OCI Mumbai & GCP support compute, Uptime Kuma external probes, and 3-2-1 backup replication.
- **[Case Study: Autonomous Sysadmin & Patch Automation](projects/05-autonomous-sysadmin-patching.md)** — Host OS patching engine, K3s cordon/drain coordination, and Renovate GitOps guardrails.

### 3. Architecture Decision Records (ADRs)
- **[Comprehensive ADR Register](adr/README.md)** — 16 formal Architecture Decision Records documenting every pivotal architectural decision (ADR-001 through ADR-016), following the Michael Nygard standard.

### 4. Operations & Runbooks
- **[Backup & Disaster Recovery Runbook](runbooks/01-backup-and-disaster-recovery.md)** — Procedures for 3-2-1 backup verification and bare-metal disaster recovery.
- **[Day-2 Cluster Operations Runbook](runbooks/02-cluster-operations.md)** — SOPS secret rotation, manual GitOps reconciliation, and host maintenance.
- **[Incident Response & Triage Playbook](runbooks/03-incident-response-and-triage.md)** — Emergency diagnostic workflows, P0–P3 severity triage, and automated failover playbooks.

### 5. Infrastructure Modernization & Execution Phases
- **[Execution Master Index](execution-phases/README.md)** — Comprehensive 7-phase execution records detailing the migration from legacy multi-bastion lab to single-node sovereign cloud.
- **[01. Architecture Baseline](execution-phases/01-architecture-baseline.md)** & **[02. Codebase Pruning](execution-phases/02-codebase-pruning.md)**
- **[03. Remote State Migration](execution-phases/03-remote-state-migration.md)** & **[04. Hypervisor Consolidation](execution-phases/04-proxmox-consolidation.md)**
- **[05. Edge Ingress & Registry](execution-phases/05-edge-ingress-and-registry.md)** & **[06. GitOps & SOPS Secrets](execution-phases/06-gitops-bootstrap-sops.md)**
- **[07. Fleet Deployment & ChatOps](execution-phases/07-application-fleet-deployment.md)**

### 6. Historical Archive & Incident Post-Mortems (v1.0 & v2.0 Milestones)
- **[Engineering Archive Overview](archive/README.md)** — Historical milestones, early technical challenges, and iterative migrations leading to v3.0.
- **[Bare-Metal Boot Failure Post-Mortem](archive/post-mortems/01-debugging-boot-failure.md)** & **[WAN Connectivity Post-Mortem](archive/post-mortems/02-debugging-wan-connectivity.md)**
- **[Ansible Automation Journey](archive/post-mortems/04-ansible-automation-journey.md)** & **[Terraform Modularization](archive/post-mortems/05-terraform-modularization.md)**
- **[Hybrid Cloud Automation Journal (n8n)](archive/post-mortems/07-hybrid-cloud-automation-n8n.md)** & **[Self-Healing Watchdog](archive/post-mortems/08-self-healing-watchdog.md)**

---

## Quick Operator Runbook

### Secret Encryption Workflow (SOPS + Age)
Rules configured in [`.sops.yaml`](https://github.com/vsingh55/homelab-ops/blob/main/.sops.yaml):
```bash
# Encrypt an updated Kubernetes Secret manifest before committing to Git
sops --encrypt --in-place kubernetes/apps/n8n/secrets.enc.yaml

# Directly edit an encrypted secret file using your default editor
sops kubernetes/apps/n8n/secrets.enc.yaml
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
# Direct SSH access to the Proxmox VE hypervisor
ssh root@[IP_ADDRESS]

# Direct SSH access to the Production K3s node
ssh devops@[IP_ADDRESS]

# Inspect active Cloudflare tunnel connections
kubectl logs -n platform -l app.kubernetes.io/name=cloudflared --tail=50
```

---

## Portfolio & Engineering Profiles  

**Vijay Kumar Singh** — DevOps & Platform Engineer  

- **Portfolio:** [https://vijaysingh.cloud](https://vijaysingh.cloud)
- **GitHub:** [@vsingh55](https://github.com/vsingh55) 
- **GitHub Projects Portfolio:** [https://gh.showcase.vijaysingh.cloud](https://gh.showcase.vijaysingh.cloud) 
- **Documentation Portal:** [https://docs.vijaysingh.cloud](https://docs.vijaysingh.cloud)  
- **Homelab Homepage:** [https://hub.vijaysingh.cloud](https://hub.vijaysingh.cloud) 
- **Observability & Monitoring:** [https://telemetry.vijaysingh.cloud](https://telemetry.vijaysingh.cloud)
- **System Status & Uptime:** [https://status.vijaysingh.cloud](https://status.vijaysingh.cloud)  

---

<p align="center">
  <sub>Engineered with precision, operational discipline, and pride in sovereign platform engineering.</sub>
</p>
