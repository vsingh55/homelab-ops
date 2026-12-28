# 02. Hardware & Proxmox VE 9 Virtualization

This node runs **Proxmox VE `9.1.1`** (Debian 13 Trixie, kernel `6.17.2-1-pve`) on a single Intel Core i5 Mini PC (`~15W` idle). Legacy VM `500` (`k3s-prod`) has been retired and destroyed from both Proxmox and Terraform (`0 added, 0 changed, 1 destroyed`).

![Proxmox VE 9 3-VM K3s topology](../diagrams/k3s-3vm-topology.svg)

---

## Hardware Inventory

| Component | Spec | Role |
| :--- | :--- | :--- |
| **CPU** | Intel Core i5 (4C / 8T) | Host passthrough (`2 vCPU` allocated per VM) |
| **RAM** | **`15,869 MiB`** usable DDR4 | `12,800 MiB` to 3 VMs + `3,069 MiB` host OS & QEMU overhead |
| **NVMe SSD** | 256 GB M.2 PCIe (`/dev/nvme0n1`) | Proxmox OS, all 3 VM thin disks (`20.55%` pool used, `~112 GB` free), all live PVCs (`18%` wear, `47°C`, `0` media errors) |
| **SATA HDD** | 1 TB 2.5" (`/dev/sda`, Toshiba `MQ01ABD100`) | Regenerable local `vzdump` cache only (`03:00 IST`, `zstd:1`, `keep-last=3`); **`56` pending / `7` uncorrectable sectors** monitored against baseline |
| **NIC** | 1 Gbps Ethernet (`vmbr0`) | LAN bridge + Tailscale overlay (`tailscale0`) |

---

## RAM Fencing Breakdown

| Domain | Allocated | Share of `15,869 MiB` | Workloads |
| :--- | ---: | ---: | :--- |
| **`k3s-control-01` (VM 501)** | `3,072 MiB` | `19.4%` | Embedded SQLite K3s control plane (`NoSchedule`), CoreDNS, Flux CD v2, `metrics-server` |
| **`k3s-worker-01` (VM 502)** | `4,864 MiB` | `30.6%` | `cloudflared #1`, `traefik #1`, `postgres-ha` peer, `homepage`, `miniflux`, `linkding`, `ryot`, lean monitoring agents |
| **`k3s-worker-02` (VM 503)** | `4,864 MiB` | `30.6%` | `cloudflared #2`, `traefik #2`, `postgres-ha` peer, `n8n`, `paperless-ngx` + Redis, `bookorbit` (Kavita) |
| **Proxmox Host + QEMU** | `3,069 MiB` | `19.4%` | Debian 13 kernel, QEMU overhead across 3 VMs, `vzdump` (`zstd:1`), buffer |

Kernel fencing in `/etc/sysctl.d/99-pve-fencing.conf` keeps the host responsive under pressure:

```ini
vm.swappiness = 10
vm.dirty_ratio = 10
vm.dirty_background_ratio = 5
vm.overcommit_memory = 0
```

Inside each guest VM, `/etc/rancher/k3s/config.yaml` sets `kubelet-arg: ["eviction-hard=memory.available<250Mi"]` so Kubernetes evicts pods before the guest kernel OOM killer triggers.

---

## Storage & Virtualization Settings

- **Provider:** `bpg/proxmox` with verified ACME Let's Encrypt TLS on `pve.vijaysingh.cloud` (no `insecure = true`).
- **Disk controller:** `virtio-scsi-single` with `discard=on` (TRIM pass-through) and `cache=none`.
- **Thin pool after VM 500 retirement:** `20.55%` used (`~112 GB` free NVMe).
- **Local backup job:** `vzdump` runs daily at **`03:00 IST`**, `zstd --threads=1`, `keep-last=3`, writing strictly to `/mnt/hdd/dump/`.

---

## Host Security & Monitoring

- Password root SSH is disabled (`PermitRootLogin prohibit-password`).
- `unattended-upgrades` applies security updates without automatic reboots.
- Read-only exporters (`node_exporter :9100`, `smartctl_exporter :9633`, `pve-exporter :9221`) bind strictly to the Tailscale interface for scraping by OCI Prometheus.
- No router ports are forwarded to `vmbr0` or any VM LAN address (`<PVE_LAN_IP>`, `<K3S_CONTROL_IP>`, `<K3S_WORKER_1_IP>`, `<K3S_WORKER_2_IP>`).
