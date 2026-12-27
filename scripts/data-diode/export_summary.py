#!/usr/bin/env python3
"""Read-only Data Diode exporter for platform.vijaysingh.cloud (Glance).

Design (Locked Decisions #20 & Phase 7.1):
  1. Queries OCI Prometheus over localhost/Tailscale (read-only).
  2. Builds summary.json strictly from an explicit allow-list of aggregate metrics.
     Raw Prometheus labels, hostnames, pod names, and instance strings are dropped.
  3. Runs a fail-closed deny-regex audit over the serialized JSON before atomic write.
     If any private IP, Tailscale IP, bare IPv4, internal DNS suffix, or secret pattern
     is detected, the exporter aborts with a non-zero exit code without overwriting output.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from typing import Any

# Fail-closed deny-list applied to the final JSON payload
DENY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ipv4_address", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")),
    ("tailscale_dns", re.compile(r"\.ts\.net\b", re.IGNORECASE)),
    ("k8s_internal_dns", re.compile(r"\.svc\.cluster\.local\b", re.IGNORECASE)),
    ("discord_webhook", re.compile(r"discord(?:app)?\.com/api/webhooks", re.IGNORECASE)),
    ("jwt_token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.")),
    ("age_key", re.compile(r"\bage1[0-9a-z]{20,}\b")),
    ("aws_or_s3_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)


def assert_sanitized(payload: dict[str, Any]) -> str:
    """Serialize payload and fail closed if any deny-regex matches."""
    serialized = json.dumps(payload, indent=2, sort_keys=True)
    for name, pattern in DENY_PATTERNS:
        if pattern.search(serialized):
            raise ValueError(f"Data Diode blocked output: matched deny rule '{name}'")
    return serialized


def prom_scalar(prom_url: str, expr: str, timeout: int = 8) -> float | None:
    """Execute a read-only instant PromQL query and return the first scalar value."""
    qs = urllib.parse.urlencode({"query": expr})
    req = urllib.request.Request(f"{prom_url.rstrip('/')}/api/v1/query?{qs}")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if body.get("status") != "success":
        return None
    results = body.get("data", {}).get("result", [])
    if not results:
        return None
    try:
        return float(results[0]["value"][1])
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def build_summary(prom_url: str, timeout: int = 8) -> dict[str, Any]:
    """Assemble strictly allow-listed aggregate telemetry fields."""
    pve_up = prom_scalar(prom_url, 'max(up{job="pve-node"})', timeout)
    pve_uptime_s = prom_scalar(
        prom_url, 'node_time_seconds{job="pve-node"} - node_boot_time_seconds{job="pve-node"}', timeout
    )
    pve_cpu_pct = prom_scalar(
        prom_url, '100 * avg(1 - rate(node_cpu_seconds_total{mode="idle",job="pve-node"}[5m]))', timeout
    )
    pve_mem_pct = prom_scalar(
        prom_url,
        '100 * (1 - (node_memory_MemAvailable_bytes{job="pve-node"} / node_memory_MemTotal_bytes{job="pve-node"}))',
        timeout,
    )
    nodes_ready = prom_scalar(
        prom_url, 'count(kube_node_status_condition{condition="Ready",status="true"} == 1)', timeout
    )
    nodes_total = prom_scalar(prom_url, "count(kube_node_info)", timeout)
    k3s_series = prom_scalar(prom_url, 'count(node_load1{cluster="k3s-prod"})', timeout)
    k3s_cpu_pct = prom_scalar(
        prom_url, '100 * avg(1 - rate(node_cpu_seconds_total{mode="idle",cluster="k3s-prod"}[5m]))', timeout
    )
    k3s_load_avg = prom_scalar(prom_url, 'avg(node_load1{cluster="k3s-prod"})', timeout)
    running_pods = prom_scalar(prom_url, 'count(kube_pod_status_phase{phase="Running"} == 1)', timeout)
    firing_alerts = prom_scalar(
        prom_url, 'count(ALERTS{alertstate="firing",alertname!="Watchdog"}) or vector(0)', timeout
    )
    cnpg_backup_age_s = prom_scalar(
        prom_url, "time() - max(cnpg_collector_last_available_backup_timestamp > 0)", timeout
    )
    cnpg_wal_24h = prom_scalar(
        prom_url, "sum(increase(cnpg_pg_stat_archiver_archived_count[24h]))", timeout
    )
    nvme_wear_pct = prom_scalar(
        prom_url, 'max(smartctl_device_percentage_used{device=~"nvme.*"})', timeout
    )
    nvme_temp_c = prom_scalar(
        prom_url, 'max(smartctl_device_temperature{device=~"nvme.*",temperature_type="current"})', timeout
    )
    sata_temp_c = prom_scalar(
        prom_url, 'max(smartctl_device_temperature{device="sda",temperature_type="current"})', timeout
    )
    sata_pending_sectors = prom_scalar(
        prom_url,
        'max(smartctl_device_attribute{device="sda",attribute_name="Current_Pending_Sector",attribute_value_type="raw"}) or vector(0)',
        timeout,
    )
    sata_uncorrectable = prom_scalar(
        prom_url,
        'max(smartctl_device_attribute{device="sda",attribute_name="Offline_Uncorrectable",attribute_value_type="raw"}) or vector(0)',
        timeout,
    )
    sata_reallocated = prom_scalar(
        prom_url,
        'max(smartctl_device_attribute{device="sda",attribute_name="Reallocated_Sector_Ct",attribute_value_type="raw"}) or vector(0)',
        timeout,
    )
    mem_used_pct = prom_scalar(
        prom_url,
        '100 * (1 - (sum(node_memory_MemAvailable_bytes{cluster="k3s-prod"}) / sum(node_memory_MemTotal_bytes{cluster="k3s-prod"})))',
        timeout,
    )
    log_rate_per_s = prom_scalar(
        prom_url, 'sum(rate(fluentbit_output_proc_records_total{cluster="k3s-prod"}[5m]))', timeout
    )
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    now_ist = dt.datetime.now(tz=ist).strftime("%Y-%m-%d %H:%M IST")

    return {
        "schema": "homelab-data-diode-v1",
        "updated_ist": now_ist,
        "observer_location": "OCI Mumbai",
        "availability": {
            "overall_status": (
                "Operational"
                if (pve_up == 1 and (k3s_series or 0) >= 1 and (firing_alerts or 0) == 0)
                else "Degraded"
            ),
            "hypervisor_telemetry": "up" if pve_up == 1 else "degraded",
            "k3s_remote_write": "up" if (k3s_series or 0) >= 1 else "stale",
            "nodes_ready": int(nodes_ready) if nodes_ready is not None else None,
            "nodes_total": int(nodes_total) if nodes_total is not None else None,
            "running_pods": int(running_pods) if running_pods is not None else None,
            "firing_alerts_non_watchdog": int(firing_alerts) if firing_alerts is not None else None,
            "pve_uptime_days": round(pve_uptime_s / 86400.0, 1) if pve_uptime_s is not None else None,
        },
        "compute": {
            "k3s_cpu_percent": round(k3s_cpu_pct, 1) if k3s_cpu_pct is not None else None,
            "k3s_load_avg": round(k3s_load_avg, 2) if k3s_load_avg is not None else None,
            "k3s_memory_used_percent": round(mem_used_pct, 1) if mem_used_pct is not None else None,
            "pve_cpu_percent": round(pve_cpu_pct, 1) if pve_cpu_pct is not None else None,
            "pve_memory_used_percent": round(pve_mem_pct, 1) if pve_mem_pct is not None else None,
        },
        "storage_and_hardware": {
            "k3s_memory_used_percent": round(mem_used_pct, 1) if mem_used_pct is not None else None,
            "nvme_wear_percent": round(nvme_wear_pct, 1) if nvme_wear_pct is not None else None,
            "nvme_temp_c": int(nvme_temp_c) if nvme_temp_c is not None else None,
            "sata_temp_c": int(sata_temp_c) if sata_temp_c is not None else None,
            "sata_pending_sectors": int(sata_pending_sectors) if sata_pending_sectors is not None else None,
            "sata_uncorrectable_sectors": int(sata_uncorrectable) if sata_uncorrectable is not None else None,
            "sata_reallocated_sectors": int(sata_reallocated) if sata_reallocated is not None else None,
        },
        "observability": {
            "fluentbit_logs_per_sec": round(log_rate_per_s, 2) if log_rate_per_s is not None else None,
            "cnpg_wal_archived_24h": int(cnpg_wal_24h) if cnpg_wal_24h is not None else None,
        },
        "disaster_recovery": {
            "cnpg_last_backup_age_hours": (
                round(cnpg_backup_age_s / 3600.0, 2)
                if cnpg_backup_age_s is not None and 0 <= cnpg_backup_age_s < 8760 * 3600
                else None
            ),
            "cnpg_rto_baseline_seconds": 130,
            "restic_rto_baseline_seconds": 21,
            "backup_schedule_ist": "03:00 vzdump | 04:00–04:20 restic | daily CNPG",
        },
        "links": {
            "docs": "https://docs.vijaysingh.cloud",
            "status": "https://status.vijaysingh.cloud",
            "repo": "https://github.com/vsingh55/homelab-ops",
        },
    }


def write_atomic(output_path: str, content: str) -> None:
    """Atomically write sanitized summary.json so readers never see partial files."""
    out_dir = os.path.dirname(os.path.abspath(output_path))
    os.makedirs(out_dir, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".summary.", suffix=".tmp", dir=out_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
            fh.write("\n")
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, output_path)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Export sanitized public homelab summary.json")
    parser.add_argument("--prom-url", default=os.environ.get("PROM_URL", "http://127.0.0.1:9090"))
    parser.add_argument("--output", default=os.environ.get("SUMMARY_OUTPUT", "./summary.json"))
    parser.add_argument("--timeout", type=int, default=8)
    args = parser.parse_args()

    payload = build_summary(args.prom_url, timeout=args.timeout)
    sanitized = assert_sanitized(payload)
    write_atomic(args.output, sanitized)
    print(f"OK: wrote sanitized {args.output} ({len(sanitized)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
