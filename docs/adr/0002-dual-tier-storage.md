# ADR-002: Dual-Tier Storage Layout (NVMe Flash vs SATA HDD)

- **Status:** Accepted (Updated in v4.0 — NVMe-first for live data)
- **Date:** December 2025 (Updated December 2026)

## Context
The Mini PC holds two very different drives: a **256 GB M.2 NVMe SSD** (`/dev/nvme0n1`) and a **1 TB 2.5" SATA HDD** (`/dev/sda`, `TOSHIBA MQ01ABD100`). Early backups spilled onto the root SSD and filled it up, while putting transactional databases on a slow 5400 RPM disk causes heavy I/O wait.

## Decision
Keep the two physical drives strictly separated:
1. **Tier 1 — 256 GB NVMe (`local-lvm` thin pool):** Proxmox root OS, all three K3s VM disks (`20G + 30G + 30G` thin, `discard=on`), and **every active Kubernetes PVC** via Rancher `local-path`.
2. **Tier 2 — 1 TB SATA HDD (`/mnt/hdd`, `ext4`):** Used **only** as regenerable local `vzdump` cache (`03:00 IST`, `zstd --threads=1`, `keep-last=3`). No unique application data lives on `/dev/sda`.

> **v4.0 update:** `/dev/sda` currently reports `56` pending and `7` uncorrectable sectors (`0` reallocated). Under a zero new-hardware budget, live Paperless and Kavita PVCs were moved onto the healthy NVMe (`18%` wear, `47°C`, `0` media errors) with baseline-aware SMART alerts watching for *new* degradation on `/dev/sda`.

## Alternatives Considered
- **ZFS mirror across NVMe + HDD:** Caps speed at the HDD and usable space at 256 GB.
- **Distributed CSI (Rook-Ceph / Longhorn):** Adds 2–4 GiB RAM overhead without physical redundancy on a single Mini PC.

## Consequences
- **Good:** Fast database commits, plenty of NVMe headroom (`~20.55%` thin pool used after retiring VM 500), and backups cannot fill root.
- **Trade-offs & Limits:** No local RAID. Data durability relies on offsite backups to OCI Object Storage ([ADR-011](0011-oci-observability-and-dr.md)).

## Related
[ADR-001](0001-proxmox-virtualization.md), [ADR-011](0011-oci-observability-and-dr.md), [ADR-013](0013-document-and-media-storage-tiering.md)
