# DR Scenario 02: Offsite File & Config Recovery (`restic` → OCI)

**RPO target:** `24h` (nightly `systemd` timers: `04:00 IST` on `pve`, `04:10 IST` on `k3s-prod`)  
**Measured baseline RTO:** `21s` (`scripts/dr-drill-restic.sh`, SHA-256 verified 2026-12-25)

## Trigger
Loss or corruption of `/mnt/hdd/paperless`, `/etc/rancher/k3s`, or Proxmox `/etc/pve` host configs (including SATA HDD failure — note live `smartctl` watch on `Current_Pending_Sector`).

## Non-Destructive Drill
```bash
bash scripts/dr-drill-restic.sh
```
Runs `restic check --read-data-subset=5%`, restores a sample file into `/var/tmp/dr-drill`, validates SHA-256 parity against live disk, and logs elapsed RTO.

## Full File Recovery
1. Retrieve offline `restic` password from password manager / local safety vault (never stored in Git).
2. Source `/etc/restic/homelab.env` with `set -a && source /etc/restic/homelab.env && set +a`.
3. Inspect snapshots: `restic snapshots`.
4. Restore to a staging directory first (never overwrite live blindly):
   ```bash
   restic restore latest --target /var/tmp/restore-check --include /mnt/hdd/paperless
   ```
5. Verify file counts and permissions, sync back via `rsync -av`, and remove `/var/tmp/restore-check`.
