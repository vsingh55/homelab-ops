# Runbook: Backup & Disaster Recovery Operations

- **Related ADRs:** [ADR-002](../adr/0002-dual-tier-storage.md), [ADR-010](../adr/0010-cloudnativepg-ha.md), [ADR-011](../adr/0011-oci-observability-and-dr.md)
- **Verified drills:** **`130s`** CNPG restore (`postgres-ha-v2-verified`), **`21s`** `restic` check + SHA-256 restore

![3-2-1 Backup Schedule (IST), CNPG PITR & Offsite DR Drills](../diagrams/backup-dr-pitr-flow.svg)

---

## Backup Schedule (IST)

| Time (IST) | Job | Scope | Target |
| :--- | :--- | :--- | :--- |
| **`03:00`** | Proxmox `vzdump` (`zstd:1`, `keep-last=3`) | VMs `501`, `502`, `503` | `/mnt/hdd/dump/` (local SATA cache only) |
| **Cont. + `03:00`** | CNPG Barman (`serverName: postgres-ha-v2`) | WAL stream + daily base backup | OCI `homelab-cnpg-immutable` (versioned, 14d) |
| **`04:00`** | `restic` on `pve` (`pve-etc`) | `/etc/pve`, `sysctl`, jobs | OCI `homelab-backups` (AES-256) |
| **`04:10`** | `restic` on `k3s-worker-02` | `paperless`, `n8n`, `bookorbit` + k3s config | OCI `homelab-backups` (AES-256) |
| **`04:15`** | `restic` on `k3s-worker-01` | `ryot`, `linkding` + k3s config | OCI `homelab-backups` (AES-256) |
| **`04:20`** | `restic` on `k3s-control-01` | Atomic `sqlite3 .backup` of `state.db` + TLS/token | OCI `homelab-backups` (AES-256) |

Full `vzdump` VM snapshots never leave the home SATA HDD (keeps OCI Object Storage under the `20 GB` Always-Free cap).

---

## Routine Checks

```bash
# 1. Check local Proxmox snapshots (keep-last=3)
ssh root@<PVE_TAILSCALE_IP> "ls -lh /mnt/hdd/dump/"

# 2. Check CNPG cluster health & WAL archiving
kubectl get cluster -n database postgres-ha -o wide

# 3. Run non-destructive DR drills
bash scripts/dr-drill-cnpg.sh
bash scripts/dr-drill-restic.sh --tag pve-etc
```

---

## Scenario Guides

- **[DR 01: CNPG PITR / Backup Recovery](dr-scenarios/01-cnpg-pitr-recovery.md)**
- **[DR 02: Offsite File & Config Recovery (`restic` → OCI)](dr-scenarios/02-restic-file-recovery.md)**
- **[DR 03: Home Power / ISP Outage Triage](dr-scenarios/03-home-power-isp-outage.md)**
- **[DR 04: Proxmox Host / NVMe Rebuild from Scratch](dr-scenarios/04-proxmox-nvme-rebuild.md)**

> **Reminder on Flux:** Before performing any temporary live recovery patch on a Flux-managed resource, suspend **both** the parent `flux-system` Kustomization and the child (`platform` or `apps`), otherwise `flux-system` can re-apply the child manifest and clear `suspend: true`.
