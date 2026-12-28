# Runbook: Incident Response & Triage

- **Alert channels:** Discord `#alerts-critical` (outages, WAL failures), `#alerts-warning` (temp, disk, GCP budget), `#ops-info` (Flux sync, `kwatch`, drift)
- **Related ADRs:** [ADR-006](../adr/0006-cloudflare-zero-trust-tunnels.md), [ADR-010](../adr/0010-cloudnativepg-ha.md), [ADR-011](../adr/0011-oci-observability-and-dr.md)

---

## Severity Levels

| Level | Meaning | Examples | Channel |
| :--- | :--- | :--- | :--- |
| **P0** | Total outage or data risk | Home power/ISP down, CNPG corrupted, `HomelabMetricsMissing` | `#alerts-critical` |
| **P1** | Core path degraded | `cloudflared` down (`530`), `CnpgContinuousArchivingFailing`, SMART growth on `/dev/sda` | `#alerts-critical` |
| **P2** | Single app down | `CrashLoopBackOff` / `OOMKilled` on one app while ingress stays up | `#alerts-critical` / `kwatch` |
| **P3** | Minor / informational | Flux sync error, Renovate PR drift, GCP budget warning | `#alerts-warning` / `#ops-info` |

---

## First 5 Minutes

```bash
# 1. Check public sites (stays up on OCI/Pages even if home is down)
curl -sI https://platform.vijaysingh.cloud | head -n 5
curl -sI https://docs.vijaysingh.cloud | head -n 5

# 2. Check Proxmox over Tailscale
curl -s -o /dev/null -w "%{http_code}\n" https://pve.vijaysingh.cloud:8006/api2/json

# 3. Check 3-VM K3s cluster health
kubectl get nodes
kubectl get pods -A | grep -v -E "Running|Completed"
```

- Public `platform`/`docs` `200`, `pve` down, apps down → home power/ISP outage ([DR 03](dr-scenarios/03-home-power-isp-outage.md)).
- `pve` up, apps `530`/`502` → check `cloudflared` (`cloudflared` ns) and `traefik` (`kube-system` ns).
- OCI host unresponsive → use OCI Bastion (`homelab-breakglass-bastion`) or check OCI Cloud Monitoring CPU/RAM alarms.

---

## Quick Playbooks

### 1. Pod `CrashLoopBackOff` / `OOMKilled`
```bash
kubectl describe pod -n <NS> <POD> | grep -E "State:|Reason:|Exit Code:"
kubectl logs -n <NS> <POD> --previous --tail=100
```
If `OOMKilled`, raise `resources.limits.memory` via PR and let Flux reconcile.

### 2. Cloudflare Tunnel `530` / `502`
```bash
kubectl -n cloudflared get pods -o wide
kubectl -n cloudflared logs -l app.kubernetes.io/name=cloudflared --tail=50
kubectl -n kube-system get pods -l app.kubernetes.io/name=traefik -o wide
```
Confirm one replica sits on each worker (`k3s-worker-01`, `k3s-worker-02`).

### 3. CNPG Failover or WAL Archive Failure
```bash
kubectl get cluster -n database postgres-ha -o wide
kubectl describe cluster -n database postgres-ha | grep -A 15 "Status:"
```
If `CnpgContinuousArchivingFailing` fires, verify `serverName: postgres-ha-v2` matches the OCI `homelab-cnpg-immutable` prefix and check S3 credentials (`oci-s3-secrets.enc.yaml`).

### 4. SOPS Decryption Failure
```bash
kubectl -n flux-system get secret sops-age
kubectl -n flux-system get secret sops-age -o jsonpath="{.data['age\.agekey']}" | base64 -d | age-keygen -y
```
Compare the printed public key against `.sops.yaml`.

### 5. Post-Incident Record
For any P0/P1 event, copy [`docs/incidents/TEMPLATE.md`](../incidents/TEMPLATE.md) to `docs/incidents/YYYY-MM-DD-<slug>.md` with honest timestamps (IST) and preventive actions.
