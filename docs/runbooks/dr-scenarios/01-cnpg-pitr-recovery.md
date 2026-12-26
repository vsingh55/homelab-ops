# DR Scenario 01: CloudNativePG PITR / Backup Recovery

**RPO target:** `< 5 min` (continuous WAL archiving to OCI Object Storage `homelab-cnpg-immutable`)  
**Measured baseline RTO:** `182s` (`scripts/dr-drill-cnpg.sh`, verified 2026-12-25)

## Trigger
Accidental `DROP TABLE`, bad app migration, or loss of both `postgres-ha` PVCs (`local-path`).

## Pre-Checks
- Verify OCI Object Storage credentials and bucket reachability (`homelab-cnpg-immutable`, `versioning: Enabled` + 14-day previous-version lifecycle).
- Confirm cluster has >= `1 GiB` free RAM before spinning up a recovery clone.

## Non-Destructive Drill (Recommended First)
```bash
bash scripts/dr-drill-cnpg.sh
```
This restores the latest base backup + WAL stream into an isolated temporary CNPG cluster, validates row-count parity for `n8n`, `miniflux`, `ryot`, and `paperless`, logs exact elapsed RTO, and cleans up automatically.

## Production Recovery Procedure
1. Pause Flux reconciliation on `apps` (`flux suspend kustomization apps`) so apps don't write during cutover.
2. Note the target timestamp (IST → UTC) immediately before the bad change.
3. Deploy a new CNPG `Cluster` with `bootstrap.recovery` referencing `barmanObjectStore` + `recoveryTarget.targetTime`.
4. Verify table & row parity for all 4 dedicated databases (`n8n`, `miniflux`, `ryot`, `paperless`) and least-privilege roles.
5. Repoint `postgres-ha` Service (or promote the recovered cluster), resume Flux (`flux resume kustomization apps`), and confirm `HTTP 200` on all apps.
6. Force a fresh `Backup` baseline once healthy.
