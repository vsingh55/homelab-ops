# 05. Storage Tiering, Backups & Recovery Drills

All backups follow a practical 3-2-1 layout adapted to actual hardware health and a zero new-hardware budget (`₹0.00`).

![3-2-1 Backup Schedule (IST), CNPG PITR & Offsite DR Drills](../diagrams/backup-dr-pitr-flow.svg)

---

## Current Drive Posture

| Tier | Medium | What Lives There | Health & Limit |
| :--- | :--- | :--- | :--- |
| **Tier 1 (Live)** | 256 GB M.2 NVMe SSD (`/dev/nvme0n1`) | Proxmox OS, 3 VM thin disks (`20.55%` pool used, `~112 GB` free), **all active PVCs** (`postgres-ha`, `paperless`, `n8n`, `bookorbit`, `ryot`, `linkding`) | **`18%` wear, `47°C`, `0` media errors** |
| **Tier 2 (Local Cache)** | 1 TB 2.5" SATA HDD (`/dev/sda`, `TOSHIBA MQ01ABD100`) | Regenerable `vzdump` VM snapshots only (`/mnt/hdd/dump`, `keep-last=3`, `zstd:1`) | **`56` pending / `7` uncorrectable sectors** (`0` reallocated); zero unique live data |
| **Tier 3 (Offsite S3)** | OCI Mumbai Object Storage (`< 20 GB` free cap) | `homelab-cnpg-immutable` (versioned + 14d lifecycle), `homelab-backups` (AES-256 `restic`), `homelab-terraform-state` | Survives home hardware loss |
| **GCP State & Cold Archive** | GCS `US-EAST1` | `homelab-vijay-tfstate` (versioned, nightly WIF drift) & `homelab-vijay-archive` (archived old Prometheus TSDB) | 5 GB free tier |

---

## Why All Live PVCs Moved to NVMe

Earlier plans put Paperless and Kavita files on the 1 TB SATA HDD. After checking `smartctl` output (`56` pending and `7` uncorrectable sectors) and retiring VM `500` to free NVMe space, every live PVC moved onto the healthy NVMe SSD via Rancher `local-path` ([ADR-013](../adr/0013-document-and-media-storage-tiering.md)). Baseline-aware Prometheus alerts now fire only if `/dev/sda` degrades further (`> 56` pending or `> 7` uncorrectable).

Why `local-path` instead of Rook-Ceph or Longhorn? Distributed storage engines add 2–4 GiB RAM overhead without providing physical redundancy on a single Mini PC. Durability comes from continuous database WAL shipping and nightly encrypted `restic` backups instead.

---

## Automated Backup Schedule (IST)

| Time (IST) | Job | Scope | Destination |
| :--- | :--- | :--- | :--- |
| **`03:00`** | Proxmox `vzdump` (`zstd:1`, `keep-last=3`) | VMs `501`, `502`, `503` | `/mnt/hdd/dump/` (local cache only) |
| **Continuous + `03:00`** | CNPG Barman (`serverName: postgres-ha-v2`) | WAL stream + daily base backup (`n8n`, `paperless`, `miniflux`, `ryot`) | OCI `homelab-cnpg-immutable` (versioned, 14d) |
| **`04:00`** | `restic` on `pve` (`pve-etc`) | `/etc/pve`, `sysctl`, backup jobs | OCI `homelab-backups` (AES-256) |
| **`04:10`** | `restic` on `k3s-worker-02` | `paperless`, `n8n`, `bookorbit` PVCs + `/etc/rancher/k3s` | OCI `homelab-backups` (AES-256) |
| **`04:15`** | `restic` on `k3s-worker-01` | `ryot`, `linkding` PVCs + `/etc/rancher/k3s` | OCI `homelab-backups` (AES-256) |
| **`04:20`** | `restic` on `k3s-control-01` | Atomic `sqlite3 .backup` of `state.db` + TLS/token + config | OCI `homelab-backups` (AES-256) |

`restic` prunes with `--keep-daily 7 --keep-weekly 4 --prune` to stay well inside OCI's `20 GB` Always-Free cap. Full `vzdump` images are **never** uploaded to OCI Object Storage.

---

## Measured Restore Drills

- **CNPG PostgreSQL PITR (`scripts/dr-drill-cnpg.sh`):** Restored `postgres-ha-v2-verified` (`beginWal=72`, `endWal=73`) into isolated namespace `dr-drill-cnpg` in **`130s`** (down from an earlier `182s` run).
- **Restic Offsite File Check (`scripts/dr-drill-restic.sh`):** Ran `restic check --read-data-subset=5%`, restored sample file into `/var/tmp/dr-drill`, and verified SHA-256 parity in **`21s`**.
- **RPO honesty:** Database WAL streaming targets a few minutes (guarded by `CnpgContinuousArchivingFailing` and `CnpgBackupStale` alerts); file/config `restic` backups have a **`24h` RPO**.
