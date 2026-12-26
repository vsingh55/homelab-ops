# Incident Post-Mortem Template

> Copy to `docs/incidents/YYYY-MM-DD-<short-slug>.md` for every SEV-1 / SEV-2 incident or DR event. Keep facts honest, blame-free, and sanitized (no real IPs, tokens, or secrets).

| Field | Value |
| :--- | :--- |
| **Incident ID** | `INC-YYYYMMDD-01` |
| **Severity** | `SEV-1` (Outage) / `SEV-2` (Degraded) / `SEV-3` (Warning) |
| **Detected At (IST)** | `YYYY-MM-DD HH:MM IST` |
| **Acknowledged At (IST)** | `YYYY-MM-DD HH:MM IST` |
| **Mitigated / Resolved At (IST)** | `YYYY-MM-DD HH:MM IST` |
| **MTTD** | *(Detected − First Symptom)* |
| **MTTA** | *(Acknowledged − Detected)* |
| **MTTR** | *(Resolved − Detected)* |
| **Affected Services** | e.g., `postgres-ha`, `ocr.vijaysingh.cloud` |
| **Detection Source** | e.g., OCI Alertmanager `#alerts-critical` / Uptime Kuma / `smartctl_exporter` |

## 1. Executive Summary
One concise paragraph stating what broke, user/data impact, root cause, and how it was resolved.

## 2. Timeline (IST)
| Time (IST) | Event | Actor / Signal |
| :--- | :--- | :--- |
| `HH:MM` | First anomaly | Metric / log / alert |
| `HH:MM` | Alert fired to Discord | OCI Alertmanager |
| `HH:MM` | Root cause identified | Command / dashboard |
| `HH:MM` | Mitigation verified | Health check / probe |

## 3. Root Cause Analysis (5 Whys)
1. **Why** did the symptom occur?
2. **Why** did that condition happen?
3. **Why** wasn't it caught earlier?
4. **Why** did the safeguard miss or fail?
5. **Why** was the design vulnerable?

## 4. What Went Well / What Didn't
- **Went well:**
- **Didn't go well:**
- **Where we got lucky:**

## 5. Corrective & Preventive Action Items
| Priority | Action | Owner / Path | Verification | Status |
| :--- | :--- | :--- | :--- | :--- |
| `P0` | Immediate fix | e.g. `kubernetes/...` | Probe / test | `Open` |
| `P1` | Alert / guardrail | e.g. `alerts.yml` | `promtool` + live | `Open` |
| `P2` | Documentation / DR | e.g. `docs/runbooks/...` | Drill run | `Open` |
