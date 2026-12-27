# 03. Kubernetes & K3s Cluster Architecture

> **Platform Standard:** 3-VM Multi-Node Production Kubernetes (CNCF Certified K3s `v1.33.6+k3s1`)  
> **Nodes:** `k3s-control-01` (VM 501, SQLite, `NoSchedule`) • `k3s-worker-01` (VM 502) • `k3s-worker-02` (VM 503)  
> **Compute Budget:** `3,072 MiB` CP + `2 × 4,864 MiB` Workers (`2 vCPU` each, Ubuntu 24.04 LTS)  
> **Runtime Engine:** containerd with native cgroups v2 & `eviction-hard=memory.available<250Mi`  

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
    subgraph K3sCluster["3-VM K3s Cluster Architecture"]
        direction TB

        subgraph NS_Cloudflared["Namespace: cloudflared & kube-system"]
            CF_Daemon["cloudflared (2/2 HA) → Traefik (2/2 HA)\n(required podAntiAffinity across both workers)"]
        end

        subgraph NS_Flux["Namespace: flux-system (GitOps Engine)"]
            Flux_Source["Source Controller\n(GitRepository Sync 1m)"]
            Flux_Kust["Kustomize Controller\n(SOPS age Decryption 10m)"]
        end

        subgraph NS_Platform["Platform Namespaces (platform / monitoring-agent / kwatch)"]
            direction LR
            Agents["prom-agent + fluent-bit\n(remote_write → OCI)"]
            KWatch["kwatch Event Watcher"]
            Homepage["Homepage (hub)"]
        end

        subgraph NS_Database["Namespace: database (Stateful Persistence)"]
            CNPG_Op["CloudNativePG Operator"]
            PG_Cluster["postgres-ha (2/2 HA across workers)\n(NVMe local-path + OCI Barman PITR)"]
        end

        subgraph NS_Apps["Workload Namespaces (automation / documents / media / productivity / health)"]
            direction LR
            n8n["n8n (worker-02)"]
            Paperless["Paperless OCR (worker-02)"]
            BookOrbit["BookOrbit (worker-02)"]
            Miniflux["Miniflux RSS (worker-01)"]
            Linkding["Linkding (worker-01)"]
            Ryot["Ryot Tracker (worker-01)"]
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
| **Homepage** | `platform` | [`kubernetes/platform/homepage/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/homepage) | `https://hub.vijaysingh.cloud` | Stateless | Centralized platform navigation portal and internal health board (`worker-01`). |
| **Platform Docs** | *(Edge)* | Cloudflare Pages (`docs-pages.yml`) | `https://docs.vijaysingh.cloud` | Edge CDN | Material MkDocs documentation portal (always up during home outages). |
| **PostgreSQL** | `database` | [`kubernetes/platform/postgres-operator/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/platform/postgres-operator) | Internal Service Only | NVMe (`local-path`) | CloudNativePG `2/2` cluster split across `worker-01`/`worker-02` with dedicated app DBs & OCI WAL PITR. |
| **Paperless-ngx** | `documents` | [`kubernetes/apps/paperless/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/paperless) | `https://ocr.vijaysingh.cloud` | NVMe (`local-path`) | Document indexing, OCR, and searchable archive (`worker-02`). |
| **n8n** | `automation` | [`kubernetes/apps/n8n/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/n8n) | `https://hooks.vijaysingh.cloud` | NVMe (`local-path`) | Event-driven workflow automation engine and webhook handler (`worker-02`). |
| **Kavita (BookOrbit)** | `media` | [`kubernetes/apps/bookorbit/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/bookorbit) | `https://books.vijaysingh.cloud` | NVMe (`local-path`) | Digital book catalog, metadata fetcher, and reading companion (`worker-02`). |
| **Miniflux** | `productivity` | [`kubernetes/apps/miniflux/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/miniflux) | `https://rss.vijaysingh.cloud` | Stateless (PG) | Lightweight RSS reader (`worker-01`). |
| **Linkding** | `productivity` | [`kubernetes/apps/linkding/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/linkding) | `https://links.vijaysingh.cloud` | NVMe (`local-path`) | Minimalist bookmark manager (`worker-01`). |
| **Ryot** | `health` | [`kubernetes/apps/ryot/`](https://github.com/vsingh55/homelab-ops/tree/main/kubernetes/apps/ryot) | `https://health.vijaysingh.cloud` | NVMe (`local-path`) | Personal life-tracking and fitness metrics tracker (`worker-01`). |

---

## 4. Storage Provisioning inside Kubernetes

All active PersistentVolumeClaims run on healthy NVMe flash via Rancher `local-path` (with aging 1 TB SATA HDD kept strictly for regenerable local `vzdump` cache under the `₹0.00` hardware constraint):

| Storage Class | Physical Media | Path on Worker Nodes | Workloads Bound | IOPS Profile |
| :--- | :--- | :--- | :--- | :--- |
| **`local-path`** (Default) | 256GB NVMe SSD | `/var/lib/rancher/k3s/storage` | `postgres-ha-1/2`, `paperless-pvc`, `n8n-pvc`, `bookorbit-pvc`, `linkding-pvc`, `ryot-pvc`. | High Random Read/Write (>150k IOPS) |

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
