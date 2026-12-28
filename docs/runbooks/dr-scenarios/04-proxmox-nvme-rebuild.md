# DR Scenario 04: Proxmox Host / NVMe Rebuild from Scratch

## Trigger
NVMe boot drive failure or complete replacement of the home Mini PC.

## Off-Host Items Needed
- Public Git repo (`github.com/vsingh55/homelab-ops`)
- Dual-key SOPS recovery: offline `age` key **or** GCP Cloud KMS (`homelab-vijay`, verified with `SOPS_AGE_KEY_FILE=/dev/null`)
- Offline `restic` password + OCI Object Storage S3 credentials
- `restic` `pve-etc` snapshot (or offline `pve-etc-safety-*.tar.gz`)

## Rebuild Order
1. **Install Proxmox VE 9** on the replacement NVMe, apply `/etc/sysctl.d/99-pve-fencing.conf`, restore `/etc/pve/jobs.cfg` (`03:00 IST`, `keep-last=3`) and `/etc/vzdump.conf` (`zstd:1`).
2. **Access & exporters:** Rejoin Tailscale (`tag:infra`, key expiry disabled), restore read-only `prometheus@pve!exporter` token, and bind `node_exporter`, `smartctl_exporter`, and `pve-exporter` strictly to the Tailscale interface.
3. **Provision 3 VMs:** Run `infrastructure/on-prem/` (`bpg/proxmox` + `Taskfile.yaml`) to create `k3s-control-01` (`3,072 MiB`), `k3s-worker-01` (`4,864 MiB`), and `k3s-worker-02` (`4,864 MiB`).
4. **Bootstrap K3s & Flux:** Install K3s (`eviction-hard=memory.available<250Mi`), load `sops-age`, bootstrap Flux against public HTTPS `origin/main`.
5. **Restore data:**
   - Databases: [DR Scenario 01](01-cnpg-pitr-recovery.md) from `homelab-cnpg-immutable` (`postgres-ha-v2`).
   - App PVCs: [DR Scenario 02](02-restic-file-recovery.md) from `homelab-backups`.
6. **Verify:** Check `platform.vijaysingh.cloud`, `telemetry.vijaysingh.cloud`, Uptime Kuma, `dr-drill-cnpg.sh`, and `dr-drill-restic.sh`.
