# DR Scenario 02: Offsite File & Config Recovery (`restic` → OCI)

- **Schedule (IST):** `04:00` `pve` (`pve-etc`), `04:10` `k3s-worker-02`, `04:15` `k3s-worker-01`, `04:20` `k3s-control-01` (atomic `sqlite3 .backup` of `state.db` + TLS/token)
- **RPO:** `24h`
- **Measured drill:** **`21s`** (`scripts/dr-drill-restic.sh --tag pve-etc`, 5% read check + SHA-256 parity)

## Non-Destructive Drill
```bash
bash scripts/dr-drill-restic.sh --tag pve-etc
```

## Full Restore
1. Retrieve offline `restic` password from your password manager / offline vault (never stored in Git).
2. Load `/etc/restic/homelab.env`: `set -a && source /etc/restic/homelab.env && set +a`.
3. List snapshots: `restic snapshots`.
4. Restore to staging first (never overwrite live blindly):
   ```bash
   restic restore <SNAPSHOT_ID> --target /var/tmp/restore-check
   ```
5. Verify file counts, permissions, and checksums, copy back with `rsync -av`, and delete `/var/tmp/restore-check`.
