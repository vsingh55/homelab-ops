"""Cloud Run Function: relay GCP Billing Budget Pub/Sub alerts to Discord.

Triggered by Pub/Sub topic `homelab-billing-alerts` (private, IAM-authenticated).
Reads Discord webhook URL from Secret Manager env var `DISCORD_WARNING_WEBHOOK`.

Note on frequency: GCP Billing Budgets publishes status snapshots to Pub/Sub
roughly every 20-30 minutes even when spend hasn't crossed a threshold. This
handler silently skips routine snapshots (no `alertThresholdExceeded` or below
`MIN_ALERT_THRESHOLD`, default 0.50 = 50%) so Discord only fires on real alerts.
"""

import base64
import json
import os
import urllib.request

import functions_framework


def _extract_payload(cloud_event) -> dict:
    message = (cloud_event.data or {}).get("message") or {}
    raw_b64 = message.get("data", "")
    if not raw_b64:
        return {}
    decoded = base64.b64decode(raw_b64).decode("utf-8", errors="replace")
    try:
        return json.loads(decoded)
    except json.JSONDecodeError:
        return {"raw": decoded[:500]}


def _should_notify(payload: dict) -> bool:
    """Only notify Discord when a real budget threshold >= MIN_ALERT_THRESHOLD is crossed."""
    min_threshold = float(os.environ.get("MIN_ALERT_THRESHOLD", "0.5"))
    threshold = payload.get("alertThresholdExceeded")
    if isinstance(threshold, (int, float)):
        return threshold >= min_threshold
    # Allow explicit manual test messages that pass {"forceNotify": true}
    return bool(payload.get("forceNotify"))


def _format_message(payload: dict) -> str:
    if "budgetDisplayName" not in payload:
        return f"GCP Billing Alert (`homelab-vijay`): {payload.get('raw', str(payload))}"

    name = payload.get("budgetDisplayName", "homelab-vijay")
    cost = payload.get("costAmount", "?")
    budget = payload.get("budgetAmount", "?")
    currency = payload.get("currencyCode", "")
    threshold = payload.get("alertThresholdExceeded")
    pct = f"{threshold * 100:.0f}%" if isinstance(threshold, (int, float)) else "n/a"

    return (
        f"💸 **GCP Billing Budget Alert — `{name}`**\n"
        f"Spend: **{cost} {currency}** / **{budget} {currency}** (threshold: `{pct}`)\n"
        f"Project: `homelab-vijay` — inspect Billing → Budgets & alerts."
    )


@functions_framework.cloud_event
def billing_alert_discord(cloud_event) -> None:
    payload = _extract_payload(cloud_event)
    if not _should_notify(payload):
        print(
            json.dumps(
                {
                    "action": "skipped_routine_heartbeat",
                    "budgetDisplayName": payload.get("budgetDisplayName"),
                    "costAmount": payload.get("costAmount"),
                    "budgetAmount": payload.get("budgetAmount"),
                    "alertThresholdExceeded": payload.get("alertThresholdExceeded"),
                }
            )
        )
        return

    webhook_url = os.environ["DISCORD_WARNING_WEBHOOK"].strip()
    if not webhook_url.startswith("https://discord.com/api/webhooks/"):
        raise ValueError("Invalid DISCORD_WARNING_WEBHOOK format")

    body = json.dumps({"content": _format_message(payload)}).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "homelab-gcp-billing-relay/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"Discord webhook returned HTTP {resp.status}")
