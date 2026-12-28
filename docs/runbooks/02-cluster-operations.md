# Runbook: Day-2 Cluster Operations

- **Related ADRs:** [ADR-005](../adr/0005-tailscale-mesh-overlay.md), [ADR-007](../adr/0007-flux-cd-gitops.md), [ADR-008](../adr/0008-sops-dual-key-secrets.md)
- **Targets:** `pve` (Proxmox VE `9.1.1`), `k3s-control-01` (VM 501), `k3s-worker-01` (VM 502), `k3s-worker-02` (VM 503), and OCI hosts over Tailscale

---

## 1. Dual-Key SOPS Secrets (`age` + GCP Cloud KMS)

```bash
# Edit an existing encrypted Secret in place (no plaintext left on disk)
sops kubernetes/apps/n8n/secrets.enc.yaml

# Re-encrypt if keys change in .sops.yaml
sops updatekeys kubernetes/apps/n8n/secrets.enc.yaml

# Verify GCP Cloud KMS recovery works without the local age key
SOPS_AGE_KEY_FILE=/dev/null sops -d kubernetes/apps/n8n/secrets.enc.yaml > /dev/null
```

Keep the `age` private key in an offline password manager alongside GCP Cloud KMS access.

---

## 2. Flux CD v2 Reconciliation

Flux polls `main` over HTTPS every **`1m`** and applies `flux-system` → `platform` → `apps` every **`10m`**.

```bash
flux get kustomizations
flux reconcile kustomization platform --with-source
flux reconcile kustomization apps --with-source
flux events --all-namespaces
```

To roll back a bad change, revert the commit via PR (or `git revert`) instead of patching live resources. When debugging live, suspend **both** parent `flux-system` and the child Kustomization so the parent does not un-suspend the child mid-change.

---

## 3. Sequential Host Patching & Worker Drains

Run routine security patching via `unattended-upgrades` (`Automatic-Reboot "false"`). For planned kernel reboots, use `configuration/playbooks/sysadmin_maintenance.yml` (draining **one worker at a time without `--force`**):

```bash
# Manual drain reference (keep cloudflared 2/2, traefik 2/2, postgres-ha 2/2 serving on peer)
kubectl drain k3s-worker-02 --ignore-daemonsets --delete-emptydir-data --timeout=180s
# ... reboot VM, wait for Ready ...
kubectl uncordon k3s-worker-02
```

For `k3s-control-01`, patch and reboot explicitly after verifying the worker plane is healthy.

---

## 4. Storage Hygiene

```bash
# Check NVMe thin pool on Proxmox (~20.55% used after retiring VM 500)
ssh root@<PVE_TAILSCALE_IP> "lvs -a pve/data && df -h / /mnt/hdd"

# Prune dangling container images on a worker node
ssh devops@<K3S_WORKER_1_IP> "sudo k3s crictl rmi --prune"
```

Keep `/mnt/hdd/dump/` capped via Proxmox `keep-last=3`. Do not place any live app PVC on `/dev/sda`.
