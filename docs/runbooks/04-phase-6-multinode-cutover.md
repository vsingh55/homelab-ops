# 3-VM Multi-Node K3s Cutover Notes (Completed Reference)

> **Status:** Completed in v4.0. Legacy VM `500` (`k3s-prod`) has been retired and destroyed from Proxmox and Terraform. Kept here as a concise rebuild/cutover record.

![Proxmox VE 9 3-VM K3s topology](../diagrams/k3s-3vm-topology.svg)

---

## Final Live RAM Budget (`15,869 MiB` Usable)

| Node | Allocated | Role |
| :--- | ---: | :--- |
| **`k3s-control-01` (VM 501)** | `3,072 MiB` | SQLite control plane, `CriticalAddonsOnly=true:NoSchedule`, `eviction-hard=memory.available<250Mi` |
| **`k3s-worker-01` (VM 502)** | `4,864 MiB` | `cloudflared #1`, `traefik #1`, `postgres-ha` peer, `homepage`, `miniflux`, `linkding`, `ryot`, `prom-agent`, `kwatch` |
| **`k3s-worker-02` (VM 503)** | `4,864 MiB` | `cloudflared #2`, `traefik #2`, `postgres-ha` peer, `n8n`, `paperless-ngx` + Redis, `bookorbit` (Kavita) |
| **Proxmox Host + QEMU** | `3,069 MiB` | Debian 13 kernel, QEMU overhead across 3 VMs, `vzdump` (`zstd:1`) |

## Key Deviation from Original Plan
NFS Tier 2 export from the 1 TB Toshiba SATA HDD was **intentionally skipped** after `smartctl` showed `56` pending / `7` uncorrectable sectors. All active PVCs run on healthy NVMe `local-path` (`18%` wear, `~20.55%` thin pool used after retiring VM `500`).

## Verification Record
- `bpg/proxmox` provider with verified ACME TLS (`pve.vijaysingh.cloud`), zero drift.
- `cloudflared` (`2/2`), `traefik` (`2/2`), `postgres-ha` (`2/2`) verified 1-per-worker with `required` `podAntiAffinity`.
- Clean `postgres-ha-v2-verified` backup restored in **`130s`** via `scripts/dr-drill-cnpg.sh`.
- Staggered `restic` backups verified across `pve` (`04:00`), `worker-02` (`04:10`), `worker-01` (`04:15`), and `control-01` (`04:20 IST`).
