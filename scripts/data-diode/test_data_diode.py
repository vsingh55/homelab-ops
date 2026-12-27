#!/usr/bin/env python3
"""Unit tests verifying the Data Diode deny-regex fails closed."""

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
            "schema": "homelab-data-diode-v1",
            "availability": {"hypervisor_telemetry": "up", "running_pods": 24},
            "disaster_recovery": {"cnpg_rto_baseline_seconds": 182},
        }
        out = MOD.assert_sanitized(payload)
        self.assertIn("homelab-data-diode-v1", out)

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

    def test_guards_epoch_backup_age(self) -> None:
        orig = MOD.prom_scalar
        try:
            MOD.prom_scalar = lambda _u, q, timeout=8: 1798392473.0 if "last_available_backup_timestamp" in q else 1.0
            summary = MOD.build_summary("http://127.0.0.1:9090")
            self.assertIsNone(summary["disaster_recovery"]["cnpg_last_backup_age_hours"])
            self.assertEqual(summary["disaster_recovery"]["cnpg_rto_baseline_seconds"], 130)
            MOD.assert_sanitized(summary)
        finally:
            MOD.prom_scalar = orig


if __name__ == "__main__":
    unittest.main()
