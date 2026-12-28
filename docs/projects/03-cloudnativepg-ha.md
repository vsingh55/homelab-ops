# Case Study: CloudNativePG HA & Offsite PITR

- **Related ADRs:** [ADR-002](../adr/0002-dual-tier-storage.md), [ADR-010](../adr/0010-cloudnativepg-ha.md), [ADR-013](../adr/0013-document-and-media-storage-tiering.md)
- **Code paths:** `kubernetes/platform/postgres-operator/`, `scripts/dr-drill-cnpg.sh`

![3-2-1 Backup Schedule (IST), CNPG PITR & Offsite DR Drills](../diagrams/backup-dr-pitr-flow.svg)

---

## Problem
The original `automation/postgres-0` StatefulSet had one replica, no continuous WAL archiving, and shared one database across multiple apps. A pod deletion meant downtime and coarse 24-hour `pg_dump` recovery.

## What Runs Now
- **Operator & cluster:** CloudNativePG (`chart 0.29.2`, operator `1.30.2`) runs `postgres-ha` (`2/2` instances) split across `k3s-worker-01` and `k3s-worker-02` on healthy NVMe `local-path`.
- **Database isolation:** Dedicated least-privilege databases and roles for `n8n`, `paperless`, `miniflux`, and `ryot`.
- **Offsite PITR:** Continuous WAL archiving + daily `03:00 IST` base backups write to versioned OCI Object Storage (`homelab-cnpg-immutable`, 14-day lifecycle rule).
- **Backup prefix isolation:** Uses **`serverName: "postgres-ha-v2"`** so the 3-VM cluster does not collide with retired VM `500`'s old S3 prefix.

---

## Real Bug Caught & Fixed
When migrating from VM `500` to the 3-VM cluster, reusing `serverName: postgres-ha` caused PostgreSQL WAL archiving to fail silently with `Expected empty archive`. Meanwhile, `cnpg_collector_last_available_backup_timestamp` reported `0`, which the Data Diode briefly rendered as a bogus `499,553h` backup age.

**Fixes shipped:**
1. Switched to `serverName: "postgres-ha-v2"` (leaving VM `500` archives untouched).
2. Added `CnpgContinuousArchivingFailing` and `CnpgBackupStale` PromQL alerts to OCI Alertmanager (`14` rules total).
3. Guarded epoch-`0` timestamps in `scripts/data-diode/export_summary.py` with unit tests (`7/7` passing).
4. Re-ran `scripts/dr-drill-cnpg.sh` against clean backup `postgres-ha-v2-verified` (`beginWal=72`, `endWal=73`) → isolated restore completed in **`130s`** (down from an earlier `182s` run).

---

## Honest Limits
- Both instances still run on **one physical Mini PC** — anti-affinity protects against single-worker drain/reboot, not host hardware loss.
- Upstream CNPG **deprecates native `barmanObjectStore` before `1.32.0`**, so migrating to the Barman Cloud Plugin is a planned future upgrade.
