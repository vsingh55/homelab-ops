#!/usr/bin/env python3
"""Unit tests verifying the Data Diode deny-regex, epoch guard, and sparklines."""

import importlib.util
import pathlib
import unittest

MOD_PATH = pathlib.Path(__file__).resolve().parent / "export_summary.py"
SPEC = importlib.util.spec_from_file_location("export_summary", MOD_PATH)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


class DataDiodeSanitizerTests(unittest.TestCase):
    def test_clean_payload_passes(self) -> None:
        payload = {
            "schema": "homelab-data-diode-v2",
            "availability": {"hypervisor_telemetry": "up", "running_pods": 34},
            "disaster_recovery": {"cnpg_rto_baseline_seconds": 130},
        }
        out = MOD.assert_sanitized(payload)
        self.assertIn("homelab-data-diode-v2", out)

    def test_blocks_lan_ip(self) -> None:
        with self.assertRaisesRegex(ValueError, "ipv4_address"):
            MOD.assert_sanitized({"note": "192.168.1.3"})

    def test_blocks_tailscale_ip(self) -> None:
        with self.assertRaisesRegex(ValueError, "ipv4_address"):
            MOD.assert_sanitized({"note": "100.108.178.93"})

    def test_blocks_internal_dns(self) -> None:
        with self.assertRaisesRegex(ValueError, "k8s_internal_dns"):
            MOD.assert_sanitized({"svc": "postgres-ha-rw.database.svc.cluster.local"})
        with self.assertRaisesRegex(ValueError, "tailscale_dns"):
            MOD.assert_sanitized({"host": "pve.tailnet.ts.net"})

    def test_blocks_secrets(self) -> None:
        with self.assertRaisesRegex(ValueError, "discord_webhook"):
            MOD.assert_sanitized({"url": "https://discord.com/api/webhooks/123/abc"})
        with self.assertRaisesRegex(ValueError, "age_key"):
            MOD.assert_sanitized({"key": "age1" + "a" * 58})

    def test_guards_epoch_backup_age_and_builds_summary(self) -> None:
        orig_scalar = MOD.prom_scalar
        orig_query = MOD.prom_query
        orig_targets = MOD.prom_targets_summary
        orig_spark = MOD.prom_sparkline
        try:
            MOD.prom_scalar = lambda _u, q, timeout=8: 1798392473.0 if "last_available_backup_timestamp" in q else 1.0
            MOD.prom_query = lambda _u, q, timeout=8: [{"metric": {"kubelet_version": "v1.33.6+k3s1"}}]
            MOD.prom_targets_summary = lambda _u, timeout=8: (5, 5)
            MOD.prom_sparkline = lambda _u, q, decimals=1, timeout=8: MOD.build_sparkline_svg([10.0, 12.0, 11.5], decimals=decimals)
            summary = MOD.build_summary("http://127.0.0.1:9090", include_probes=False)
            self.assertIsNone(summary["disaster_recovery"]["cnpg_last_backup_age_hours"])
            self.assertEqual(summary["disaster_recovery"]["cnpg_rto_baseline_seconds"], 130)
            self.assertTrue(summary["sparklines"]["k3s_cpu"]["has_data"])
            MOD.assert_sanitized(summary)
        finally:
            MOD.prom_scalar = orig_scalar
            MOD.prom_query = orig_query
            MOD.prom_targets_summary = orig_targets
            MOD.prom_sparkline = orig_spark

    def test_sparkline_svg_bounds(self) -> None:
        sp = MOD.build_sparkline_svg([10.0, 20.0, 15.0], decimals=1)
        self.assertTrue(sp["has_data"])
        self.assertEqual(sp["min"], 10.0)
        self.assertEqual(sp["max"], 20.0)
        self.assertEqual(sp["current"], 15.0)
        self.assertIn("0.0,", sp["line_points"])


if __name__ == "__main__":
    unittest.main()
