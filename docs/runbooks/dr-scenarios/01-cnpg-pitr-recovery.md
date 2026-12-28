# DR Scenario 01: CloudNativePG PITR / Backup Recovery

- **Target:** Continuous WAL archiving (`serverName: postgres-ha-v2`) → OCI `homelab-cnpg-immutable` (versioned + 14-day lifecycle)
- **Measured restore drill:** **`130s`** (`scripts/dr-drill-cnpg.sh`, `postgres-ha-v2-verified`, `beginWal=72`, `endWal=73`)

## Trigger
Accidental `DROP TABLE`, bad app migration, or loss of both `postgres-ha` NVMe PVCs.

## Pre-Checks
- Confirm OCI bucket `homelab-cnpg-immutable` and `oci-s3-secrets.enc.yaml` are accessible.
- Confirm ≥ `1 GiB` free cluster RAM before starting an isolated recovery clone.

## Non-Destructive Drill (First Step)
```bash
bash scripts/dr-drill-cnpg.sh
```
Restores the latest base backup + WAL stream into isolated namespace `dr-drill-cnpg`, verifies table/row parity for `n8n`, `miniflux`, `ryot`, and `paperless`, prints elapsed RTO, and cleans up the temporary namespace.

## Production Recovery Steps
1. Suspend **both** `flux-system` and `apps` (`flux suspend kustomization flux-system apps`) so Flux does not revert edits mid-recovery.
2. Note the target recovery timestamp (IST → UTC) immediately before the bad change.
3. Deploy a recovery CNPG `Cluster` with `bootstrap.recovery` pointing at `serverName: postgres-ha-v2` and `recoveryTarget.targetTime`.
4. Verify table and row parity across all 4 dedicated databases (`n8n`, `miniflux`, `ryot`, `paperless`) and least-privilege roles.
5. Repoint services (or promote recovered cluster), resume Flux, and confirm healthy endpoints.
6. Trigger a fresh `Backup` baseline once stable.
