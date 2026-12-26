# DR Scenario 04: Proxmox Host / Disk Rebuild from Scratch

## Trigger
Total NVMe boot drive failure or unrecoverable SATA HDD failure on the `pve` Mini PC.

## Pre-Requisites (Kept Off-Host)
- Git repo (`github.com/vsingh55/homelab-ops`)
- Dual-key SOPS recovery: primary `age` key (password manager) **OR** GCP Cloud KMS (`homelab-vijay`, works with zero local `age` key!)
- Offline `restic` repo password + OCI Object Storage S3 credentials
- Proxmox `/etc` tarball (`pve-etc-safety-*.tar.gz` / `restic` `pve` snapshot)

## Rebuild Sequence
1. **Hypervisor:** Install Proxmox VE 9 on replacement NVMe, apply `/etc/sysctl.d/99-pve-fencing.conf`, restore `/etc/pve/jobs.cfg` (`03:00 IST`, `keep-last=3`) and `/etc/vzdump.conf` (`zstd: 1`).
2. **Access & Exporters:** Rejoin Tailscale (`tag:infra`, key expiry disabled), restore read-only `prometheus@pve!exporter` token and systemd units (`node_exporter`, `smartctl_exporter`, `pve-exporter`) bound strictly to the Tailscale interface.
3. **VMs:** Restore latest `vzdump` from `/mnt/hdd/dump/` (if HDD intact) **OR** provision fresh Ubuntu 24.04 VM(s) via `infrastructure/on-prem/` (`Taskfile.yaml`).
4. **K3s & GitOps:** Install K3s (`eviction-hard=memory.available<250Mi`), install `sops-age` secret, bootstrap Flux pointing to `origin/main`.
5. **Data:**
   - Databases: bootstrap CNPG `postgres-ha` from OCI `homelab-cnpg-immutable` (DR Scenario 01).
   - Bulk files (`/mnt/hdd/paperless`): restore via `restic` from OCI `homelab-backups` (DR Scenario 02).
6. **Verify:** Check `telemetry.vijaysingh.cloud`, Uptime Kuma probes, `dr-drill-cnpg.sh`, and `dr-drill-restic.sh`.
