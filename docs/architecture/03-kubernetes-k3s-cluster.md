# 03. Kubernetes & K3s Cluster Architecture

> **Platform Standard:** Single-Node Production Kubernetes (CNCF Certified K3s)  
> **Node Identity:** `k3s-prod` (Virtual Machine 500)  
> **Compute Budget:** 12GB RAM, 4 vCPUs, Debian 12 Guest OS  
> **Runtime Engine:** containerd v1.7+ with native cgroups v2 enforcement  

---

## 1. Cluster Overview & Engineering Rationale

The core application platform runs on **K3s**, a lightweight, fully compliant Kubernetes distribution optimized for resource efficiency, operational simplicity, and low memory footprint:

| Architectural Component | Engine / Implementation | Engineering Rationale |
| :--- | :--- | :--- |
| **Control Plane Datastore** | Embedded SQLite Datastore | Eliminates the 500MB+ RAM overhead of running a full etcd cluster on a single node, while providing atomic transaction guarantees and instant recovery. |
| **Container Runtime** | `containerd` v1.7+ | Industry-standard OCI runtime enforcing strict cgroup v2 memory limits and CPU throttling across all pods. |
| **Network CNI** | Flannel (Host-Gateway / VXLAN) | Minimal overhead container networking providing seamless pod-to-pod routing across cluster namespaces. |
| **Ingress Controller** | Embedded Traefik Ingress Controller | Lightweight reverse proxy terminating in-cluster routing from the `cloudflared` edge daemon to Kubernetes Services. |
| **Storage Provisioner** | Rancher Local Path Provisioner | Dynamically provisions PersistentVolumes directly on host NVMe and SATA block mounts with zero distributed storage overhead. |
| **Continuous Delivery** | Flux CD v2 (GitOps) | Reconciles cluster state every 5 minutes directly from [`kubernetes/bootstrap/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/bootstrap), decrypting secrets in-memory via [`.sops.yaml`](https://github.com/vsingh55/homelab-ops/blob/main/.sops.yaml). |

---

## 2. Namespace Topology & Isolation

The cluster isolates platform infrastructure from end-user workloads using strict namespace boundaries:

```mermaid
flowchart TD
    subgraph K3sCluster["k3s-prod Cluster Architecture"]
        direction TB

        subgraph NS_Cloudflared["Namespace: cloudflared"]
            CF_Daemon["cloudflared Tunnel Daemon\n(Outbound QUIC Tunnel to Cloudflare Edge)"]
        end

        subgraph NS_Flux["Namespace: flux-system (GitOps Engine)"]
            Flux_Source["Source Controller\n(GitRepository Sync)"]
            Flux_Kust["Kustomize Controller\n(SOPS Decryption & Apply)"]
        end

        subgraph NS_Platform["Namespace: platform (Foundation Services)"]
            direction LR
            Prometheus["Prometheus Telemetry"]
            Grafana["Grafana Dashboards"]
            KWatch["kwatch Event Watcher"]
            Homepage["Homepage Dashboard"]
            Docs["MkDocs Documentation"]
        end

        subgraph NS_Database["Namespace: database (Stateful Persistence)"]
            CNPG_Op["CloudNativePG Operator"]
            PG_Cluster["PostgreSQL Production Cluster\n(High-IOPS NVMe Storage)"]
        end

        subgraph NS_Apps["Namespace: apps (Workload Layer)"]
            direction LR
            n8n["n8n Workflow Engine"]
            Paperless["Paperless-ngx (OCR)"]
            BookOrbit["BookOrbit Library"]
            Miniflux["Miniflux RSS"]
            Linkding["Linkding Bookmarks"]
            Ryot["Ryot Tracker"]
        end
    end

    CF_Daemon -->|Forward Ingress Traffic| NS_Platform
    CF_Daemon -->|Forward Ingress Traffic| NS_Apps
    NS_Flux -. "Reconciles Foundation" .-> NS_Platform
    NS_Flux -. "Reconciles Database" .-> NS_Database
    NS_Flux -. "Reconciles Workloads" .-> NS_Apps
    NS_Apps <-->|TCP 5432 Direct Queries| PG_Cluster
```

---

## 3. Production Workload Fleet Inventory

| Workload Name | Namespace | In-Repo Manifests | Public Ingress URL | Storage Tier | Workload Function |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Homepage** | `platform` | [`kubernetes/platform/homepage/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/homepage) | `https://home.vijaysingh.cloud` | NVMe (Tier 1) | Centralized platform navigation portal and real-time service health board. |
| **Platform Docs** | `platform` | [`kubernetes/platform/docs/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/docs) | `https://docs.vijaysingh.cloud` | NVMe (Tier 1) | Material MkDocs documentation portal and architecture handbook. |
| **PostgreSQL** | `database` | [`kubernetes/platform/postgres-operator/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/postgres-operator) | Internal Service Only | NVMe (Tier 1) | Centralized, operator-managed database cluster for applications. |
| **Paperless-ngx** | `apps` | [`kubernetes/apps/paperless/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/paperless) | `https://ocr.vijaysingh.cloud` | Hybrid (NVMe + SATA) | Document indexing, Optical Character Recognition (OCR), and searchable archive. |
| **n8n** | `apps` | [`kubernetes/apps/n8n/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/n8n) | `https://hooks.vijaysingh.cloud` | NVMe (Tier 1) | Event-driven workflow automation engine and webhook ingestion handler. |
| **BookOrbit** | `apps` | [`kubernetes/apps/bookorbit/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/bookorbit) | `https://books.vijaysingh.cloud` | SATA HDD (Tier 2) | Digital book catalog, metadata fetcher, and reading companion. |
| **Miniflux** | `apps` | [`kubernetes/apps/miniflux/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/miniflux) | `https://rss.vijaysingh.cloud` | NVMe (Tier 1) | Lightweight, privacy-focused RSS news aggregator. |
| **Linkding** | `apps` | [`kubernetes/apps/linkding/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/linkding) | `https://links.vijaysingh.cloud` | NVMe (Tier 1) | Minimalist bookmark manager with automatic archive caching. |
| **Ryot** | `health` | [`kubernetes/apps/ryot/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/ryot) | `https://health.vijaysingh.cloud` | NVMe (Tier 1) | Personal life-tracking and fitness metrics tracker. |

---

## 4. Storage Provisioning inside Kubernetes

Storage volumes are dynamically and statically mapped to the physical storage tiers:

| Storage Class | Physical Media | Path on Host | Workloads Bound | IOPS Profile |
| :--- | :--- | :--- | :--- | :--- |
| **`local-path`** (Default) | 256GB NVMe SSD | `/var/lib/rancher/k3s/storage` | PostgreSQL database tables, Redis caches, Homepage configuration, Miniflux DB. | High Random Read/Write (>150k IOPS) |
| **`local-hdd`** | 1TB SATA HDD | `/mnt/data/` | Paperless media originals, BookOrbit e-book archive. | High Sequential Throughput (~120MB/s) |

---

## 5. In-Cluster Self-Healing & Event Monitoring

To ensure complete operational visibility into container health, the `platform` namespace runs **`kwatch`**:

```mermaid
flowchart LR
    KubeAPI["Kubernetes API Event Stream"]
    KWatchPod["kwatch Event Watcher\n(platform namespace)"]
    FilterEngine["Event Classifier & Filter\n(OOMKilled, CrashLoopBackOff)"]
    DiscordNotification["Discord Webhooks\n(#alerts-critical / #alerts-warning / #ops-info)"]

    KubeAPI -->|Watch Pod Events| KWatchPod
    KWatchPod --> FilterEngine
    FilterEngine -->|Dispatch Detailed Crash Dump| DiscordNotification
```

- **Instant Alert Dispatch:** Monitors all pod status changes across every namespace; alerts dispatch within 3 seconds of a crash.
- **Log Extraction:** Automatically captures the last 50 lines of container stdout/stderr before restart, enabling immediate triage without requiring manual `kubectl logs` commands.
- **Operator Integration:** Works alongside CloudNativePG automated failover to guarantee immediate notice of database failover events.
