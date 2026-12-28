# ADR-010: Stateful PostgreSQL HA with CloudNativePG

- **Status:** Accepted (Updated in v4.0 — `postgres-ha-v2` + OCI S3)
- **Date:** September 2026 (Updated December 2026)

## Context
A single standalone PostgreSQL StatefulSet (`automation/postgres-0`) had no automated failover, no continuous WAL archiving, and only coarse nightly dumps.

## Decision
Run **CloudNativePG** (`chart 0.29.2`, operator `1.30.2`) managing `postgres-ha` (`2/2` instances across `k3s-worker-01` and `k3s-worker-02` on healthy NVMe `local-path`):
- **Isolated databases & roles:** Dedicated least-privilege DBs/users for `n8n`, `paperless`, `miniflux`, and `ryot` (no shared database).
- **Offsite PITR:** Continuous WAL archiving + daily `03:00 IST` base backup to versioned OCI Object Storage (`homelab-cnpg-immutable`, 14-day lifecycle rule).
- **Prefix isolation:** Uses `serverName: "postgres-ha-v2"` so the fresh 3-VM cluster never collides with the retired VM 500 backup prefix (which previously caused silent `Expected empty archive` failures).
- **Alerts:** `CnpgContinuousArchivingFailing` and `CnpgBackupStale` in OCI Alertmanager catch broken archiving automatically.
- **Verified DR drill:** Isolated restore of `postgres-ha-v2-verified` via `scripts/dr-drill-cnpg.sh` completed in **`130s`**.

## Alternatives Considered
- **Standalone Postgres + cron `pg_dump`:** 24-hour RPO and manual recovery.
- **Zalando Postgres Operator:** Heavier CRD surface for a small cluster.

## Consequences
- **Good:** Automated rolling switchover, dedicated app credentials, and measured `130s` offsite restore.
- **Trade-offs & Limits:** Both instances still live inside VMs on **one physical Mini PC**. Also note upstream CNPG **deprecates native `barmanObjectStore` before `1.32.0`**, so migrating to the Barman Cloud Plugin is a planned future upgrade.

## Related
[ADR-002](0002-dual-tier-storage.md), [ADR-011](0011-oci-observability-and-dr.md)
