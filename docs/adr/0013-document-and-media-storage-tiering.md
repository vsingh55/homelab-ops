# ADR-013: Document & Media Storage Placement

- **Status:** Accepted (Updated in v4.0 — NVMe-first under zero hardware budget)
- **Date:** September 2026 (Updated December 2026)

## Context
The original plan placed Paperless-ngx documents and Kavita (BookOrbit) books on the 1 TB SATA HDD (`/mnt/hdd`) to save NVMe space.

## Decision (Updated for v4.0)
During Phase 6–7 verification, `/dev/sda` (`TOSHIBA MQ01ABD100`) reported `56` pending and `7` uncorrectable SMART sectors (`0` reallocated). Because the current budget for replacement hardware is `₹0.00`:
- **Active placement:** All live PVCs for `paperless`, `n8n`, `bookorbit` (Kavita), `ryot`, `linkding`, and `postgres-ha` sit on **healthy NVMe `local-path`** (`18%` wear, `47°C`, `0` errors, `~20.55%` thin pool used after retiring VM 500).
- **Backup protection:** Nightly staggered `restic` jobs encrypt and upload worker PVCs (`04:10 IST` `worker-02`, `04:15 IST` `worker-01`) to OCI Object Storage (`homelab-backups`).
- **SATA HDD:** Used strictly as regenerable local `vzdump` cache (`/mnt/hdd/dump`).

## Review Conditions
When a healthy replacement HDD/SSD is purchased later, bulk read-heavy archives (media/PDF originals) can move back onto dedicated storage while keeping SQLite and Postgres on NVMe.

## Related
[ADR-002](0002-dual-tier-storage.md), [ADR-011](0011-oci-observability-and-dr.md)
