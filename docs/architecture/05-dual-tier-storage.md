# 05. Dual-Tier Storage & Disaster Recovery Architecture

> **Platform Standard:** Hardware Storage Tiering & 3-2-1 Enterprise Backup Standard  
> **Physical Media:** 256GB M.2 NVMe PCIe SSD + 1TB 2.5" SATA Mechanical HDD  
> **Cloud Tier:** Oracle Cloud Infrastructure (OCI) S3-Compatible Object Storage (Mumbai)  
> **Target Recovery SLA:** RTO < 45 Minutes | RPO < 15 Minutes  

---

## 1. Storage Economics & The I/O Starvation Dilemma

Single-node virtualization environments face a classic hardware bottleneck: running high-frequency database transactions alongside heavy background file operations on the same physical disk causes severe I/O contention (manifesting as elevated `%wa` CPU wait states). 

When intensive workloads (such as Paperless Optical Character Recognition or media scanning) saturate disk bandwidth, database writes block, causing etcd consensus timeouts and application health-check failures.

To eliminate disk starvation on a single Mini PC, the storage architecture enforces a **3-Tier Storage Hierarchy**:

```mermaid
flowchart TD
    subgraph Tier1["Tier 1: Healthy Flash Storage (256GB M.2 NVMe SSD • 18% wear)"]
        direction TB
        NVMe_OS["Proxmox Host OS (ext4)"]
        NVMe_Root["3 K3s VM Thin Disks (20G + 30G + 30G)"]
        NVMe_DB["CNPG postgres-ha-1/2 (local-path)"]
        NVMe_Apps["All Active App PVCs (paperless, n8n, bookorbit, ryot, linkding)"]
    end

    subgraph Tier2["Tier 2: Local Cache Only (1TB SATA HDD • SMART Watch)"]
        direction TB
        HDD_Snapshots["Proxmox vzdump VM Snapshots (zstd:1, keep-last=3)"]
        HDD_Note["Zero live app data (₹0.00 hardware budget)"]
    end

    subgraph Tier3["Tier 3: Offsite Disaster Recovery (OCI Mumbai S3 • <20 GB)"]
        direction TB
        OCI_State["Terraform Remote State (homelab-terraform-state)"]
        OCI_WAL["CNPG Continuous WAL + Daily Backups (homelab-cnpg-immutable)"]
        OCI_Restic["Nightly Encrypted Restic (homelab-backups: PVE + 3 K3s Nodes)"]
    end

    Tier1 -->|Local Scheduled Snapshot Job 03:00 IST| Tier2
    Tier1 -.->|Continuous Stream| OCI_WAL
    Tier1 -->|Nightly Encrypted Backup 04:00–04:20 IST| OCI_Restic
```

---

## 2. Storage Tier Technical Specifications

| Storage Tier | Physical Medium | Filesystem / Driver | IOPS & Throughput Profile | Target Workloads & Directories |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1 (Hot Flash)** | 256GB M.2 NVMe PCIe SSD | `local-lvm` (LVM-Thin Pool) / `ext4` | High Random IOPS (>150,000 IOPS), Latency < 0.1ms | Proxmox base OS, K3s datastore state, CloudNativePG active database tables and write-ahead logs (`/var/lib/postgresql/data`). |
| **Tier 2 (Cold Bulk)** | 1TB 2.5" SATA HDD (5400 RPM) | Mount `/mnt/hdd` (`ext4`) | High Sequential Throughput (~120MB/s) | Paperless document archive (`/mnt/data/paperless`), BookOrbit library, daily compressed Proxmox backups (`/mnt/hdd/dump`). |
| **Tier 3 (Offsite Cloud)**| OCI Object Storage (Mumbai) | S3 REST API Protocol | High Durability (11 9s), Geographically Isolated | Encrypted Restic backup snapshots, CloudNativePG cold database backups, Terraform remote state files. |

---

## 3. Dynamic Kubernetes Volume Mapping

Storage tiers are mapped directly into Kubernetes using discrete StorageClasses and persistent volume claims:

```text
Host Physical Drive
├── /dev/nvme0n1 (NVMe, healthy) --> k3s-worker-01/02 /var/lib/rancher/k3s/storage --> local-path (Default, ALL live PVCs)
└── /dev/sda (SATA HDD, aging)   --> Proxmox /mnt/hdd/dump/ ONLY (regenerable local vzdump cache; zero live PVCs)
```

### StorageClass Capabilities:
- **`local-path`:** Allocates persistent volume subdirectories on healthy NVMe flash across `k3s-worker-01` and `k3s-worker-02` for PostgreSQL (`postgres-ha-1/2`) and all application PVCs (`paperless`, `n8n`, `bookorbit`, `ryot`, `linkding`). Because the aging Toshiba SATA HDD shows elevated SMART pending/uncorrectable sectors and the platform maintains a `₹0.00` hardware budget, all live data was migrated off the HDD onto healthy NVMe + encrypted offsite OCI Object Storage.

---

## 4. The Enterprise 3-2-1 Backup Standard

The platform adheres strictly to the industry **3-2-1 Backup Standard**:

| Backup Principle | Architecture Implementation | Automated Mechanism |
| :--- | :--- | :--- |
| **3 Copies of Data** | 1. Production database & live storage<br>2. Local Proxmox backup snapshot<br>3. Offsite cloud encrypted snapshot | Continuous live writes + Daily local backups + Nightly cloud sync. |
| **2 Different Media Types**| 1. High-speed solid-state flash memory (NVMe)<br>2. Magnetic mechanical disk storage (SATA HDD) | Prevents simultaneous hardware degradation or controller failure. |
| **1 Offsite Location** | Oracle Cloud Infrastructure (OCI) in Mumbai | Guarantees survival against physical hardware destruction, fire, or theft. |

---

## 5. Automated Disaster Recovery Playbooks

1. **Daily Virtual Machine Snapshots:**
   - Every morning at **03:00 IST**, Proxmox VE executes live snapshot backups using `vzdump` compressed with single-threaded **Zstandard (`zstd: 1`)** to `/mnt/hdd/dump/` with **`keep-last=3`**.

2. **Database Point-in-Time Recovery (PITR):**
   - CloudNativePG continuously streams Write-Ahead Logs (WAL) to versioned OCI Object Storage (`homelab-cnpg-immutable`, 14-day lifecycle rule) and runs daily backups at **03:00 IST** (measured RTO: **`182s`** via `scripts/dr-drill-cnpg.sh`).

3. **Nightly Offsite Encrypted Synchronization (`restic` → `homelab-backups`):**
   - Staggered systemd timers encrypt (AES-256) and deduplicate critical configs and live PVCs with `--keep-daily 7 --keep-weekly 4 --prune`: **`pve`** (`04:00 IST`), **`k3s-worker-02`** (`04:10 IST`: `paperless`/`n8n`/`bookorbit`), **`k3s-worker-01`** (`04:15 IST`: `ryot`/`linkding`), and **`k3s-control-01`** (`04:20 IST`: atomic `sqlite3 .backup` of `state.db` + TLS/token). Measured file restore drill: **`21s`** via `scripts/dr-drill-restic.sh`.

---

## 6. Storage SLA & Verification Metrics

- **Recovery Point Objective (RPO):** < 15 Minutes (Maximum potential data loss window during catastrophic hardware failure).
- **Recovery Time Objective (RTO):** < 45 Minutes (Time required to flash a replacement machine, restore VM snapshot, and restore public ingress).
- **Storage Durability:** Multi-regional redundancy across bare metal and enterprise cloud object storage.

---

## 7. CSI Driver Rationale & Multi-Node Storage Evolution

### 1. Why Rancher `local-path-provisioner` for Single-Node?
Many homelab architects default to deploying distributed storage operators (such as Longhorn, Rook-Ceph, or Mayastor) even on single-node machines. In an enterprise single-node context, this represents severe resource inefficiency:
- **Daemon Overhead:** Distributed storage engines consume **2GB to 4GB of RAM** and significant CPU cycles running quorum, synchronous replication, and snapshot daemons.
- **Zero Replication Benefit:** When running on a single physical box, replicating blocks across virtual disks provides zero physical hardware failure protection while introducing network and virtualization I/O amplification.
- **The Sovereign Alternative:** Rancher `local-path-provisioner` mounts persistent directories directly from host NVMe and SATA partitions with zero daemon overhead, delivering **native bare-metal I/O speeds** and freeing RAM for production workloads. Data durability is offloaded to CloudNativePG WAL streaming and Restic 3-2-1 offsite backups.

### 2. Multi-Node Distributed CSI Roadmap
- **Trigger:** Expansion from single-node bare metal to a 3-node physical Proxmox VE / K3s cluster.
- **Target Storage Architecture:** Evaluate **Rook-Ceph** or **Longhorn / Mayastor** to implement true three-way synchronous block replication across physical nodes, enabling automatic Kubernetes PersistentVolume failover if a physical machine loses power.

