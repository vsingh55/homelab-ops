# Phase 6 Cutover Runbook: `bpg/proxmox` + 3-VM Multi-Node K3s + NFS Tier 2

> **Pre-flight hardware note:** Check `/dev/sda` (`Current_Pending_Sector = 56`, `Short offline` passed `2026-12-26`) with a non-destructive `smartctl -t long /dev/sda` and decide on SATA HDD replacement **before** exporting Tier 2 NFS from `pve`.

## 1. RAM Budget (`15,869 MiB` Usable on Proxmox VE 9 Host)

| Node | RAM | Role & Pinning |
| :--- | ---: | :--- |
| **Proxmox VE 9 (`pve`)** | `2,560 MiB` (`2.5 GiB`) | Hypervisor (`99-pve-fencing.conf`, `zstd: 1`), NFS server (`nfs-hdd`) |
| **`k3s-control-01`** | `3,072 MiB` (`3.0 GiB`) | SQLite datastore (no etcd overhead), `CriticalAddonsOnly=true:NoSchedule`, `eviction-hard=memory.available<250Mi` |
| **`k3s-worker-01`** | `4,864 MiB` (`4.75 GiB`) | `CNPG Primary`, `monitoring-agent`, `cloudflared #1`, `Homepage`, `Miniflux`, `Linkding`, `Ryot` |
| **`k3s-worker-02`** | `4,864 MiB` (`4.75 GiB`) | `Paperless OCR`, `n8n`, `CNPG Standby`, `BookOrbit`, `cloudflared #2` |
| **Sum** | **`15,360 MiB` (`15.0 GiB`)** | Leaves **`~509 MiB`** physical margin for QEMU overhead (`~150 MiB/VM`) |

## 2. Step A — Migrate Terraform State (`Telmate/proxmox` → `bpg/proxmox`)
1. Issue a valid ACME cert via Cloudflare DNS-01 on `pve.vijaysingh.cloud` (preferred over self-signed CA) so `insecure = false` passes natively.
2. Back up remote state first (`terraform -chdir=infrastructure/on-prem state pull > /tmp/on-prem-state-backup.json` — delete after verification).
3. Remove old `Telmate` address from state (`terraform state rm module.k3s_prod.proxmox_vm_qemu.vm`), switch provider to `bpg/proxmox`, and import VM 500 (`terraform import module.k3s_prod.proxmox_virtual_environment_vm.vm pve/qemu/500`).
4. Confirm `terraform plan` shows **zero destroy/replace** before proceeding.

## 3. Step B — Configure NFS (`nfs-hdd`) on `pve` with Strict Guardrails
- Export `/mnt/hdd/paperless` and `/mnt/hdd/books` **strictly to the two worker LAN IPs** in `/etc/exports` (`rw,sync,no_subtree_check,no_root_squash`).
- **CRITICAL GUARDRAIL:** Never place SQLite databases (`Kavita /kavita/config`, `Linkding`), PostgreSQL (`postgres-ha`), or Prometheus/Loki TSDB on NFS — keep all DB/config PVCs on NVMe `local-path` pinned per worker! (Verify Paperless Whoosh index stays fast on NVMe if lock contention appears.)

## 4. Step C — Enable 3-VM Rollout (`enable_multinode = true`)
1. Verify fresh `dr-drill-cnpg.sh` (`182s`) and `dr-drill-restic.sh` (`21s`) + Proxmox `vzdump` right before cutover.
2. Set `enable_multinode = true` in gitignored `infrastructure/on-prem/terraform.tfvars` and run `terraform plan` → `apply`.
3. Bootstrap `k3s-control-01` (SQLite, `NoSchedule` taint, `eviction-hard=memory.available<250Mi`), join `k3s-worker-01` and `k3s-worker-02`.
4. Bootstrap Flux CD v2 (`sops-age` secret) pointing at `origin/main` + CNPG restores cleanly from `homelab-cnpg-immutable`.
5. Run a **rolling worker drain test** (`kubectl drain k3s-worker-02 --ignore-daemonsets --delete-emptydir-data`, zero `--force`) verifying `cloudflared` (`2/2`) stays up and `CNPG` anti-affinity holds.
6. Only after full parity verification, decommission legacy single-node VM 500.
