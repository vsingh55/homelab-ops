# DR Scenario 03: Home Power / ISP Outage Triage

**Design principle:** Observer/observed separation — Prometheus, Alertmanager, Loki, Grafana (`telemetry.vijaysingh.cloud`), and Uptime Kuma (`status.vijaysingh.cloud`) run on **OCI Mumbai**, remaining 100% online when the home Mini PC or ISP drops.

## Automated Signals (Expected within ~3 min)
1. **`HomelabMetricsMissing`** fires from OCI Alertmanager → Discord `#alerts-critical` (`absent(up{job="pve-node"} == 1)` for `3m`).
2. **`K3sRemoteWriteMissing`** fires from OCI Alertmanager → Discord `#alerts-critical`.
3. **OCI Uptime Kuma** checks over Cloudflare Tunnel (`hub`, `ocr`, `hooks`, etc.).

## Instant Root-Cause Matrix
| Tailscale (`pve-node`) | Cloudflare Tunnel (`hub`/`ocr`) | Diagnosis |
| :---: | :---: | :--- |
| DOWN | UP (`200`/`302`) | Home power & ISP are **fine**; **Tailscale auth/daemon** broke on `pve`/`k3s-prod`. Use Cloudflare Browser SSH break-glass. |
| DOWN | DOWN | **Home ISP or power outage** (or Mini PC down). Wait for recovery; logs/metrics prior to outage are preserved on OCI `/mnt/oci-data`. |
| UP | DOWN | `cloudflared` connector or Traefik/app failure inside K3s. SSH over Tailscale and inspect `kubectl get pods -A`. |

## Post-Recovery Verification
1. Confirm `pve` boots cleanly and `99-pve-fencing.conf` is active (`sysctl vm.swappiness`).
2. Confirm K3s nodes `Ready`, CNPG `2/2`, and `cloudflared` `2/2`.
3. Confirm OCI Alertmanager resolves `HomelabMetricsMissing` & `K3sRemoteWriteMissing` automatically.
4. Check `fluentbit` log ingestion resumes in Loki.
