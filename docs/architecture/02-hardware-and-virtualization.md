# 02. Physical Hardware & Virtualization Architecture

> **Platform Standard:** Bare-Metal Hypervisor & Host Resource Fencing  
> **Host OS:** Proxmox VE 9.1.1 (Debian 13 Trixie / Linux Kernel 6.17.x)  
> **Physical Compute:** Intel Core i5 Mini PC (x86-64 Architecture)  
> **Operational Profile:** 24/7 Continuous Operation (~15W Idle / ~35W Peak)  

---

## 1. Hardware Specification & Compute Profile

The sovereign on-premise foundation runs on an energy-efficient Mini PC engineered for continuous 24/7 reliability, minimal thermal dissipation, and silent acoustic operation:

| Component | Hardware Specification | Architectural Role | Operational SLA |
| :--- | :--- | :--- | :--- |
| **Processor (CPU)** | Intel Core i5 (4 Physical Cores / 8 Threads @ 3.10GHz) | Virtualized compute execution for Kubernetes scheduler, container runtimes, and OCR pipelines. | Host CPU type pass-through for AES-NI and virtualization instructions. |
| **Physical Memory (RAM)** | 16,384 MB (16 GB) DDR4 Non-ECC (Single Channel) | Hard-budgeted between hypervisor kernel daemons and the primary Kubernetes workload VM. | Strictly fenced memory boundaries; zero unconstrained ballooning. |
| **Primary Storage (Tier 1)**| 256GB M.2 NVMe PCIe SSD | High-IOPS low-latency pool for Proxmox OS, K3s etcd state, and CloudNativePG PostgreSQL tables. | Random I/O > 150,000 IOPS; TRIM/discard enabled. |
| **Secondary Storage (Tier 2)**| 1TB 2.5" SATA Mechanical HDD (5400 RPM) | High-capacity bulk storage for Paperless document archives, digital media, and local VM snapshots. | Sequential throughput ~120MB/s; formatted ext4. |
| **Network Interface (NIC)** | 1x 1Gbps Realtek RTL8111 PCI Express Gigabit Ethernet | Direct physical uplink to residential local area network (LAN). | Line-rate gigabit forwarding; hardware checksum offload. |
| **Power Consumption** | ~15W Idle / ~35W Peak Load (12V DC Adapter) | Ultra-low operational energy draw (~₹400 / ~$5.00 USD per month in electricity). | Sustained 24/7 operation with passive heat dissipation. |

---

## 2. Hypervisor Memory Fencing & Resource Budget

Running a production-grade Kubernetes cluster on a 16GB host requires disciplined memory fencing. An unconstrained cluster will inevitably trigger an Out-Of-Memory (OOM) condition on the physical hypervisor, leading to host kernel panics, unresponsive SSH daemons, and storage superblock corruption.

![Bare-Metal & Cluster Architecture](../images/v.3.0.0/bare-metal-cluster-architecture.png)

### Strict Memory Allocation Breakdown

| Memory Domain | Allocated Capacity | Percentage of Usable RAM (`15,869 MiB`) | Operational Responsibilities & Headroom |
| :--- | :--- | :--- | :--- |
| **`k3s-control-01` (VM 501)** | **3,072 MiB (3.0 GiB)** | **19.4%** | SQLite K3s control plane (`CriticalAddonsOnly=true:NoSchedule`), CoreDNS, local-path provisioner, metrics-server. |
| **`k3s-worker-01` (VM 502)** | **4,864 MiB (4.75 GiB)** | **30.6%** | `homepage`, `miniflux`, `linkding`, `ryot`, `postgres-ha` standby, `cloudflared` #1, `traefik` #1. |
| **`k3s-worker-02` (VM 503)** | **4,864 MiB (4.75 GiB)** | **30.6%** | `n8n`, `paperless-ngx` OCR, `paperless-redis`, `bookorbit`, `postgres-ha` primary, `cloudflared` #2, `traefik` #2. |
| **Proxmox VE Host & QEMU Overhead** | **~3,069 MiB (~3.0 GiB)** | **19.4%** | Debian 13 kernel, KVM/QEMU overhead across 3 VMs, `vzdump` (`zstd: 1`), and emergency buffer (`~2.8 GiB` available live). |

### Hypervisor Kernel Tuning
To guarantee that the hypervisor never aggressively swaps host daemons to mechanical disk during high load, the following kernel parameters are codified on the Proxmox host:

```ini
# /etc/sysctl.d/99-pve-fencing.conf
# Discourage aggressive swapping to preserve hypervisor responsiveness
vm.swappiness = 10

# Throttle dirty page writeback buffers
vm.dirty_ratio = 10
vm.dirty_background_ratio = 5

# Protect Proxmox cluster daemons from OOM invocation
vm.overcommit_memory = 0
```

---

## 3. Storage Virtualization & Drive Mapping

To prevent disk I/O starvation, the host enforces a strict hardware boundary between high-IOPS flash storage and bulk mechanical storage:

```text
Physical Host (Proxmox VE 9)
├── /dev/nvme0n1 (256GB NVMe SSD - Tier 1 Healthy Flash, 18% wear)
│   ├── pve-root (ext4)                   --> Proxmox Base OS & Hypervisor Binaries
│   └── local-lvm (LVM-Thin Pool)         --> Thin-Provisioned VM Disks (discard=on)
│       ├── vm-501-disk-0 (20GB thin)     --> k3s-control-01 (SQLite control plane)
│       ├── vm-502-disk-0 (30GB thin)     --> k3s-worker-01 (all worker PVCs on local-path)
│       ├── vm-503-disk-0 (30GB thin)     --> k3s-worker-02 (all worker PVCs on local-path)
│       └── vm-500-disk-0 (50GB, stopped) --> Legacy k3s-prod rollback copy (not running)
│
└── /dev/sda (1TB SATA Mechanical HDD - Regenerable Local Cache Only)
    └── backup-hdd (/mnt/hdd ext4)        --> vzdump Compressed VM Snapshots (.vma.zst, keep-last=3)
                                              Zero live app data (baseline SMART alerts active)
```

### Storage Virtualization Configuration:
- **Disk Bus Controller:** `virtio-scsi-single` with dedicated **IOThreads** enabled, allowing the QEMU disk process to execute asynchronous I/O independently from the VM's main vCPU execution threads.
- **SSD Emulation & Discard:** `discard=on` (TRIM pass-through) enabled on `vm-500-disk-0`. Deleted blocks inside Kubernetes immediately release physical storage in the underlying LVM-thin pool.
- **Cache Policy:** `cache=none` for direct write-through to disk, preventing double-caching penalties between host RAM and guest OS page cache.

---

## 4. Virtual Networking & Linux Bridge Architecture

The hypervisor manages host and guest traffic through a standard Linux bridge (`vmbr0`):

```text
Physical Network (192.168.1.0/24 LAN)
                   |
     [ Physical NIC: enp2s0 ]
                   |
       [ Linux Bridge: vmbr0 ] (<PVE_LAN_IP>/24)
         |               |
         |               +--> [ tap501i0 / tap502i0 / tap503i0 ]
         |                            |
         |                   [ k3s-control-01, k3s-worker-01, k3s-worker-02 ]
         |                   (<K3S_CONTROL_IP>, <K3S_WORKER_1_IP>, <K3S_WORKER_2_IP>)
         |
         +--> [ Tailscale Encrypted Overlay Interface: tailscale0 ] (<PVE_TAILSCALE_IP>)
```

- **Driver:** VirtIO Network Adapter (`virtio`), delivering multi-queue gigabit throughput with low CPU overhead.
- **VLAN Support:** Default configuration operates in untagged mode (`tag=-1`), with 802.1Q trunking ready for future network segmentation.
- **Zero Inbound NAT:** No router ports are mapped to `vmbr0` or `<K3S_LAN_IP>`. Ingress is managed exclusively via outbound Cloudflare tunnels and Tailscale overlays.

---

## 5. Host Security Hardening & Isolation

1. **Root Password SSH Disabled:** Direct root login via password is strictly blocked in OpenSSH configuration (`PermitRootLogin prohibit-password`).
2. **Dedicated Automation User:** Automated operations execute as the unprivileged `devops` user with scoped `sudoers` privileges.
3. **Proxmox Firewall:** Hypervisor administration interface (`8006`) is restricted to the local management subnet and authenticated Tailscale nodes.
4. **Kernel Livepatching:** Automated security updates are scheduled via Debian `unattended-upgrades`, ensuring security patches apply without manual intervention.

---

## 6. Hypervisor Lifecycle & OOM Dynamics (Operational Learnings)

### Hypervisor Lifecycle (Proxmox VE 8 to 9 Upgrade)
- **Support Lifecycle:** Proxmox VE 8 reached official End of Life (EOL) on August 31, 2026, tracking Debian 12's oldstable cycle. Proxmox VE 9 (based on Debian 13 Trixie) is the current long-term stable release.
- **Maintenance Path:** Because the production Kubernetes cluster runs decoupled inside VM 500 (`k3s-prod`), the hypervisor upgrade is non-disruptive to persistent cluster state. Upgrades are staged during a maintenance window via:
  1. Offsite disk backup via `vzdump` to secondary storage and OCI S3.
  2. Execution of the `pve8to9 --full` pre-upgrade checklist.
  3. In-place Debian package repository migration (`bookworm` -> `trixie`).
  4. Host reboot with automated VM auto-start.

### Host vs. Guest OOM Dynamics
- **Host Protection:** Reserving 3.5GB strictly for the Debian hypervisor prevents host-level kernel panics and hypervisor freezes during background I/O operations (such as backup compression or disk replication).
- **Guest-Level Constraint:** Fencing RAM at the hypervisor level does not prevent out-of-memory events *inside* a virtual machine if workloads spike. Kubelet enforces `eviction-hard=memory.available<250Mi` on all 3 VMs alongside container `resources.limits` in GitOps manifests to evict non-critical pods before guest kernel OOM occurs.

