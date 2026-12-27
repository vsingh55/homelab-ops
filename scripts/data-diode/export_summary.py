#!/usr/bin/env python3
"""Read-only Data Diode exporter for platform.vijaysingh.cloud (Glance Showcase v2).

Design (Locked Decision #20 & Phase 7.1):
  1. Queries OCI Prometheus over localhost/Tailscale (read-only instant + 6h range queries).
  2. Builds summary.json strictly from an explicit allow-list of aggregate metrics,
     pre-rendered 6h SVG sparkline coordinates, and public HTTPS probe timings.
     Raw Prometheus labels, internal hostnames, pod names, and private IPs are dropped.
  3. Runs a fail-closed deny-regex audit over the serialized JSON before atomic write.
     If any IPv4, Tailscale DNS, cluster-internal DNS, or secret pattern appears,
     the exporter aborts non-zero without overwriting output.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
import time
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

PUBLIC_PROBE_SITES: tuple[tuple[str, str], ...] = (
    ("Engineering Handbook", "https://docs.vijaysingh.cloud"),
    ("Uptime Kuma Status", "https://status.vijaysingh.cloud"),
    ("This Status Page", "https://platform.vijaysingh.cloud"),
)


def assert_sanitized(payload: dict[str, Any]) -> str:
    """Serialize payload and fail closed if any deny-regex matches."""
    serialized = json.dumps(payload, indent=2, sort_keys=True)
    for name, pattern in DENY_PATTERNS:
        if pattern.search(serialized):
            raise ValueError(f"Data Diode blocked output: matched deny rule '{name}'")
    return serialized


def usage_tone(pct: float | None) -> str:
    if pct is None:
        return "ok"
    if pct >= 90.0:
        return "bad"
    if pct >= 75.0:
        return "warn"
    return "ok"


def prom_query(prom_url: str, expr: str, timeout: int = 8) -> list[dict[str, Any]]:
    qs = urllib.parse.urlencode({"query": expr})
    req = urllib.request.Request(f"{prom_url.rstrip('/')}/api/v1/query?{qs}")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if body.get("status") != "success":
        return []
    return body.get("data", {}).get("result", [])


def prom_scalar(prom_url: str, expr: str, timeout: int = 8) -> float | None:
    results = prom_query(prom_url, expr, timeout=timeout)
    if not results:
        return None
    try:
        return float(results[0]["value"][1])
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def prom_targets_summary(prom_url: str, timeout: int = 8) -> tuple[int, int]:
    req = urllib.request.Request(f"{prom_url.rstrip('/')}/api/v1/targets?state=active")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    active = body.get("data", {}).get("activeTargets", [])
    up_count = sum(1 for t in active if t.get("health") == "up")
    return up_count, len(active)


def build_sparkline_svg(values: list[float], width: int = 240, height: int = 58, decimals: int = 1) -> dict[str, Any]:
    """Convert raw numeric series into fitted SVG polyline/area coordinates."""
    clean = [v for v in values if v == v]  # drop NaN
    if len(clean) < 2:
        return {
            "has_data": False,
            "current": round(clean[-1], decimals) if clean else 0,
            "min": 0,
            "max": 0,
            "axis_min": 0,
            "axis_max": 1,
            "line_points": "",
            "area_points": "",
        }
    vmin, vmax = min(clean), max(clean)
    pad = max((vmax - vmin) * 0.22, 0.5 if decimals >= 1 else 1.0)
    axis_min = max(0.0, vmin - pad)
    axis_max = vmax + pad
    span = max(axis_max - axis_min, 1e-6)

    coords: list[str] = []
    n = len(clean)
    for i, val in enumerate(clean):
        x = (i / (n - 1)) * width
        y = height - ((val - axis_min) / span) * (height - 6) - 3
        coords.append(f"{x:.1f},{y:.1f}")
    line_pts = " ".join(coords)
    area_pts = f"0,{height} {line_pts} {width:.1f},{height}"
    return {
        "has_data": True,
        "current": round(clean[-1], decimals),
        "min": round(vmin, decimals),
        "max": round(vmax, decimals),
        "axis_min": round(axis_min, 0 if decimals == 0 else 1),
        "axis_max": round(axis_max, 0 if decimals == 0 else 1),
        "line_points": line_pts,
        "area_points": area_pts,
    }


def prom_sparkline(prom_url: str, expr: str, decimals: int = 1, timeout: int = 8) -> dict[str, Any]:
    now = int(time.time())
    qs = urllib.parse.urlencode({"query": expr, "start": now - 6 * 3600, "end": now, "step": 300})
    req = urllib.request.Request(f"{prom_url.rstrip('/')}/api/v1/query_range?{qs}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        res = body.get("data", {}).get("result", [])
        vals = [float(p[1]) for p in res[0].get("values", [])] if res else []
    except Exception:
        vals = []
    return build_sparkline_svg(vals, decimals=decimals)


def local_oci_vitals() -> dict[str, float | None]:
    """Read local memory and disk percentages on the OCI observer host."""
    mem_pct: float | None = None
    root_pct: float | None = None
    obs_pct: float | None = None
    try:
        info: dict[str, int] = {}
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) >= 2:
                    info[parts[0].rstrip(":")] = int(parts[1])
        total = info.get("MemTotal", 0)
        avail = info.get("MemAvailable", 0)
        if total > 0:
            mem_pct = round((total - avail) * 100.0 / total, 1)
    except OSError:
        pass
    for key, path in (("root", "/"), ("obs", "/mnt/oci-data")):
        try:
            st = os.statvfs(path)
            if st.f_blocks > 0:
                pct = round((st.f_blocks - st.f_bavail) * 100.0 / st.f_blocks, 1)
                if key == "root":
                    root_pct = pct
                else:
                    obs_pct = pct
        except OSError:
            pass
    return {"mem_pct": mem_pct, "root_pct": root_pct, "obs_pct": obs_pct}


def probe_public_sites(timeout: int = 5) -> list[dict[str, Any]]:
    """Measure strictly public HTTPS endpoints without following redirects."""

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(_NoRedirect)
    out: list[dict[str, Any]] = []
    for label, url in PUBLIC_PROBE_SITES:
        t0 = time.monotonic()
        ok = False
        code = 0
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "homelab-data-diode/2"})
            with opener.open(req, timeout=timeout) as resp:
                code = resp.status
                ok = 200 <= code < 400
        except urllib.error.HTTPError as err:
            code = err.code
            ok = 200 <= code < 400
        except Exception:
            code = 0
            ok = False
        ms = int((time.monotonic() - t0) * 1000)
        out.append({"name": label, "url": url, "ok": ok, "status": code, "ms": ms})
    return out


def build_summary(prom_url: str, timeout: int = 8, include_probes: bool = True) -> dict[str, Any]:
    """Assemble strictly allow-listed aggregate telemetry fields."""
    pve_up = prom_scalar(prom_url, 'max(up{job="pve-node"})', timeout)
    targets_up, targets_total = prom_targets_summary(prom_url, timeout)
    pve_uptime_s = prom_scalar(
        prom_url, 'node_time_seconds{job="pve-node"} - node_boot_time_seconds{job="pve-node"}', timeout
    )
    pve_cpu_expr = '100 * avg(1 - rate(node_cpu_seconds_total{mode="idle",job="pve-node"}[5m]))'
    pve_mem_expr = '100 * (1 - (node_memory_MemAvailable_bytes{job="pve-node"} / node_memory_MemTotal_bytes{job="pve-node"}))'
    k3s_cpu_expr = '100 * avg(1 - rate(node_cpu_seconds_total{mode="idle",cluster="k3s-prod"}[5m]))'
    k3s_mem_expr = '100 * (1 - (sum(node_memory_MemAvailable_bytes{cluster="k3s-prod"}) / sum(node_memory_MemTotal_bytes{cluster="k3s-prod"})))'
    pve_temp_expr = 'max(node_hwmon_temp_celsius{job="pve-node"})'
    logs_rate_expr = 'sum(rate(fluentbit_output_proc_records_total{cluster="k3s-prod"}[5m]))'

    pve_cpu_pct = prom_scalar(prom_url, pve_cpu_expr, timeout)
    pve_mem_pct = prom_scalar(prom_url, pve_mem_expr, timeout)
    pve_disk_pct = prom_scalar(
        prom_url,
        '100 * (1 - (node_filesystem_avail_bytes{job="pve-node",mountpoint="/"} / node_filesystem_size_bytes{job="pve-node",mountpoint="/"}))',
        timeout,
    )
    pve_cpu_temp = prom_scalar(prom_url, pve_temp_expr, timeout)
    nodes_ready = prom_scalar(
        prom_url, 'count(kube_node_status_condition{condition="Ready",status="true"} == 1)', timeout
    )
    nodes_total = prom_scalar(prom_url, "count(kube_node_info)", timeout)
    k3s_series = prom_scalar(prom_url, 'count(node_load1{cluster="k3s-prod"})', timeout)
    k3s_cpu_pct = prom_scalar(prom_url, k3s_cpu_expr, timeout)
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
    mem_used_pct = prom_scalar(prom_url, k3s_mem_expr, timeout)
    log_rate_per_s = prom_scalar(prom_url, logs_rate_expr, timeout)

    node_res = prom_query(prom_url, "kube_node_info", timeout)
    k3s_version = str(node_res[0].get("metric", {}).get("kubelet_version", "v1.33.6+k3s1")) if node_res else "v1.33.6+k3s1"
    # Strip any accidental IPv4/DNS characters; keep semver/k3s tag only
    if not re.match(r"^v[0-9]+\.[0-9]+\.[0-9]+\+k3s[0-9]+$", k3s_version):
        k3s_version = "v1.33.6+k3s1"

    oci = local_oci_vitals()
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    now_utc = dt.datetime.now(tz=dt.timezone.utc)
    now_ist = now_utc.astimezone(ist).strftime("%Y-%m-%d %H:%M IST")
    now_short = now_utc.astimezone(ist).strftime("%H:%M IST")
    generated_at = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    return {
        "schema": "homelab-data-diode-v2",
        "generated_at": generated_at,
        "fresh": True,
        "updated_ist": now_ist,
        "updated_short": now_short,
        "observer_location": "OCI Mumbai",
        "availability": {
            "overall_status": (
                "Operational"
                if (pve_up == 1 and (k3s_series or 0) >= 1 and (firing_alerts or 0) == 0)
                else "Degraded"
            ),
            "hypervisor_telemetry": "up" if pve_up == 1 else "degraded",
            "k3s_remote_write": "up" if (k3s_series or 0) >= 1 else "stale",
            "scrape_targets_up": targets_up,
            "scrape_targets_total": targets_total,
            "nodes_ready": int(nodes_ready) if nodes_ready is not None else None,
            "nodes_total": int(nodes_total) if nodes_total is not None else None,
            "running_pods": int(running_pods) if running_pods is not None else None,
            "firing_alerts_non_watchdog": int(firing_alerts) if firing_alerts is not None else None,
            "pve_uptime_days": round(pve_uptime_s / 86400.0, 1) if pve_uptime_s is not None else None,
            "pve_cpu_temp_c": int(pve_cpu_temp) if pve_cpu_temp is not None else None,
            "k3s_version": k3s_version,
        },
        "compute": {
            "k3s_cpu_percent": round(k3s_cpu_pct, 1) if k3s_cpu_pct is not None else None,
            "k3s_cpu_tone": usage_tone(k3s_cpu_pct),
            "k3s_load_avg": round(k3s_load_avg, 2) if k3s_load_avg is not None else None,
            "k3s_memory_used_percent": round(mem_used_pct, 1) if mem_used_pct is not None else None,
            "k3s_memory_tone": usage_tone(mem_used_pct),
            "pve_cpu_percent": round(pve_cpu_pct, 1) if pve_cpu_pct is not None else None,
            "pve_memory_used_percent": round(pve_mem_pct, 1) if pve_mem_pct is not None else None,
            "pve_memory_tone": usage_tone(pve_mem_pct),
            "pve_root_disk_percent": round(pve_disk_pct, 1) if pve_disk_pct is not None else None,
            "pve_root_disk_tone": usage_tone(pve_disk_pct),
            "oci_memory_used_percent": oci["mem_pct"],
            "oci_memory_tone": usage_tone(oci["mem_pct"]),
            "oci_obs_disk_percent": oci["obs_pct"],
            "oci_root_disk_percent": oci["root_pct"],
        },
        "storage_and_hardware": {
            "nvme_wear_percent": round(nvme_wear_pct, 1) if nvme_wear_pct is not None else None,
            "nvme_wear_tone": usage_tone(nvme_wear_pct),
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
        "sparklines": {
            "k3s_cpu": prom_sparkline(prom_url, k3s_cpu_expr, decimals=1, timeout=timeout),
            "k3s_mem": prom_sparkline(prom_url, k3s_mem_expr, decimals=1, timeout=timeout),
            "pve_cpu": prom_sparkline(prom_url, pve_cpu_expr, decimals=1, timeout=timeout),
            "pve_mem": prom_sparkline(prom_url, pve_mem_expr, decimals=1, timeout=timeout),
            "pve_temp": prom_sparkline(prom_url, pve_temp_expr, decimals=0, timeout=timeout),
            "logs_rate": prom_sparkline(prom_url, logs_rate_expr, decimals=2, timeout=timeout),
        },
        "public_sites": probe_public_sites() if include_probes else [],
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
