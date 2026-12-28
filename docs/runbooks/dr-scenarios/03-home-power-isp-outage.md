# DR Scenario 03: Home Power / ISP Outage Triage

Prometheus, Alertmanager, Loki, Grafana (`telemetry.vijaysingh.cloud`), Glance (`platform.vijaysingh.cloud`), and Uptime Kuma (`status.vijaysingh.cloud`) run on **OCI Mumbai**, and `docs.vijaysingh.cloud` runs on **Cloudflare Pages**. They stay online during home outages.

![Off-Cluster Observability, Alerting & Public Data Diode](../../diagrams/oci-observability-alerting.svg)

## Expected Signals (~3 min)
1. `HomelabMetricsMissing` fires from OCI Alertmanager → Discord `#alerts-critical`.
2. `K3sRemoteWriteMissing` fires from OCI Alertmanager → Discord `#alerts-critical`.
3. Uptime Kuma marks tunneled home apps (`hub`, `ocr`, `hooks`, `books`, `rss`, `links`, `health`) down.

## Quick Root-Cause Table
| Tailscale (`pve`) | Tunneled Apps (`hub`/`ocr`) | Likely Cause |
| :---: | :---: | :--- |
| DOWN | UP (`200`/`302`) | Power & ISP are fine — **Tailscale** stopped on `pve`. |
| DOWN | DOWN | **Home power or ISP outage** (or Mini PC down). Pre-outage logs/metrics stay preserved on OCI `oci-data-obs`. |
| UP | DOWN | `cloudflared`, `traefik`, or app issue inside K3s. Inspect over Tailscale. |

## After Recovery
1. Check `sysctl vm.swappiness` (`10`) on `pve`.
2. Confirm all 3 K3s nodes `Ready`, `cloudflared` `2/2`, `traefik` `2/2`, and `postgres-ha` `2/2`.
3. Confirm OCI Alertmanager clears `HomelabMetricsMissing` and `K3sRemoteWriteMissing` and `fluent-bit` resumes shipping logs to Loki.
