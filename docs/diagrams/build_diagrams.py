#!/usr/bin/env python3
"""Generate dark-themed, high-contrast vector diagrams for Homelab-Ops (stdlib only).

Outputs 7 XML-validated SVGs into docs/diagrams/ (and mirrors them into
infrastructure/oci/glance/assets/ when invoked with --sync-glance):
  1. homelab-architecture.svg        - High-level hybrid-cloud topology
  2. homelab-traffic-flow.svg        - 4 animated active traffic/control flows
  3. k3s-3vm-topology.svg            - Proxmox VE 9 RAM fencing, 3-VM K3s & storage
  4. gitops-sops-pipeline.svg        - PR Ruleset, node24 CI, Flux CD v2 & dual-key SOPS
  5. oci-observability-alerting.svg  - Lean collectors -> OCI Prom/Loki/AM/Grafana/Glance
  6. backup-dr-pitr-flow.svg         - 3-2-1 IST schedule, CNPG PITR (130s) & restic (21s)
  7. zero-trust-access-matrix.svg    - Edge SSO, QUIC tunnels, NSG/UFW, Tailscale & WIF

Design rules:
  - Explicit width/height matching viewBox so browsers/Glance compute true naturalWidth.
  - High-contrast text (#f8fafc / #f1f5f9 / #cbd5e1 on #0b1120-#162032 plates) with
    >= 11px body/label text (zero dim #64748b or tiny 8.5px text).
  - All connectors and animated dots are drawn BEFORE opaque boxes/pills.
  - Zero real IPs, tokens, or secrets appear in outputs.
"""

from __future__ import annotations

import argparse
import pathlib
import shutil
import xml.etree.ElementTree as ET

OUT_DIR = pathlib.Path(__file__).resolve().parent
GLANCE_ASSETS_DIR = OUT_DIR.parents[1] / "infrastructure" / "oci" / "glance" / "assets"


def _defs(prefix: str) -> str:
    return f"""  <defs>
    <linearGradient id="{prefix}bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0b1120"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
    <marker id="{prefix}arrowSky" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#38bdf8"/>
    </marker>
    <marker id="{prefix}arrowIndigo" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#818cf8"/>
    </marker>
    <marker id="{prefix}arrowEmerald" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#34d399"/>
    </marker>
    <marker id="{prefix}arrowAmber" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#fbbf24"/>
    </marker>
    <marker id="{prefix}arrowSlate" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#cbd5e1"/>
    </marker>
  </defs>"""


def build_architecture_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="752" viewBox="0 0 1240 752" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("a_")}
  <rect width="1240" height="752" rx="16" fill="url(#a_bg)"/>
  <text x="40" y="46" fill="#f8fafc" font-size="25" font-weight="700">Homelab-Ops — Hybrid-Cloud Homelab Architecture</text>
  <text x="40" y="72" fill="#cbd5e1" font-size="13.5" font-weight="500">Proxmox VE 9 • 3-VM K3s • Flux CD v2 • Dual-Key SOPS (age + GCP KMS ~$0.06/mo) • Off-Cluster OCI Observability • Zero Open Home Ports</text>

  <!-- Connector Paths (drawn BEHIND labels and boxes) -->
  <path d="M 200 308 L 200 374" stroke="#38bdf8" stroke-width="2.6" fill="none" marker-end="url(#a_arrowSky)"/>
  <path d="M 590 308 L 590 336 L 310 336 L 310 374" stroke="#818cf8" stroke-width="2.4" stroke-dasharray="6,4" fill="none" marker-end="url(#a_arrowIndigo)"/>
  <path d="M 366 212 L 826 212" stroke="#cbd5e1" stroke-width="1.8" stroke-dasharray="5,4" fill="none" marker-end="url(#a_arrowSlate)"/>
  <path d="M 780 486 L 826 486" stroke="#38bdf8" stroke-width="2.6" fill="none" marker-end="url(#a_arrowSky)"/>
  <path d="M 780 624 L 826 624" stroke="#34d399" stroke-width="2.6" fill="none" marker-end="url(#a_arrowEmerald)"/>

  <!-- Cloudflare Edge -->
  <rect x="40" y="114" width="326" height="194" rx="12" fill="#0f172a" stroke="#38bdf8" stroke-width="2.2"/>
  <text x="60" y="142" fill="#bae6fd" font-size="14" font-weight="700">CLOUDFLARE ZERO TRUST EDGE</text>
  <rect x="58" y="158" width="290" height="38" rx="6" fill="#1e293b"/>
  <text x="72" y="182" fill="#f8fafc" font-size="12.5" font-weight="500">Access SSO (0 MB) + /webhook* Bypass</text>
  <rect x="58" y="206" width="290" height="38" rx="6" fill="#1e293b"/>
  <text x="72" y="230" fill="#f8fafc" font-size="12.5" font-weight="500">WAF + HSTS/CSP + Outbound QUIC Tunnels</text>
  <rect x="58" y="254" width="290" height="38" rx="6" fill="#1e293b"/>
  <text x="72" y="278" fill="#f8fafc" font-size="12.5" font-weight="500">Cloudflare Pages: docs.vijaysingh.cloud</text>

  <!-- GitHub + GCP Control -->
  <rect x="418" y="114" width="362" height="194" rx="12" fill="#0f172a" stroke="#818cf8" stroke-width="2.2"/>
  <text x="438" y="142" fill="#c7d2fe" font-size="14" font-weight="700">GITHUB ACTIONS &amp; GCP (us-east1)</text>
  <rect x="436" y="158" width="326" height="38" rx="6" fill="#1e293b"/>
  <text x="450" y="182" fill="#f8fafc" font-size="12.5" font-weight="500">SHA-pinned node24 CI: validate, gitleaks, drift</text>
  <rect x="436" y="206" width="326" height="38" rx="6" fill="#1e293b"/>
  <text x="450" y="230" fill="#f8fafc" font-size="12.5" font-weight="500">GCP Cloud KMS (SOPS ~$0.06/mo) + WIF</text>
  <rect x="436" y="254" width="326" height="38" rx="6" fill="#1e293b"/>
  <text x="450" y="278" fill="#f8fafc" font-size="12.5" font-weight="500">GCS tfstate + archive • e2-micro IPv6 + IAP</text>

  <!-- Connector pill labels -->
  <rect x="112" y="325" width="176" height="24" rx="12" fill="#0b1120" stroke="#38bdf8" stroke-width="1.4"/>
  <text x="200" y="341" text-anchor="middle" fill="#bae6fd" font-size="11.5" font-weight="600">QUIC Tunnel (HTTPS)</text>

  <rect x="348" y="324" width="156" height="24" rx="12" fill="#0b1120" stroke="#818cf8" stroke-width="1.4"/>
  <text x="426" y="340" text-anchor="middle" fill="#e0e7ff" font-size="11.5" font-weight="600">Flux Pull + SOPS</text>

  <rect x="438" y="84" width="364" height="25" rx="12" fill="#0b1120"/>
  <text x="620" y="101" text-anchor="middle" fill="#e2e8f0" font-size="11.5" font-weight="600">Tailscale WireGuard Mesh (metrics, logs, admin)</text>

  <!-- OCI Mumbai Off-Cluster Observability & DR -->
  <rect x="826" y="114" width="374" height="594" rx="12" fill="#0f172a" stroke="#10b981" stroke-width="2.2"/>
  <text x="844" y="142" fill="#a7f3d0" font-size="14" font-weight="700">OCI MUMBAI (ap-mumbai-1 • Free)</text>
  <text x="844" y="162" fill="#cbd5e1" font-size="11.5" font-weight="500">Stays up during home outages • Public :22 closed</text>

  <rect x="844" y="178" width="338" height="218" rx="8" fill="#111c2d" stroke="#38bdf8" stroke-width="1.4"/>
  <text x="860" y="204" fill="#bae6fd" font-size="13.5" font-weight="700">oci-core-a1 (A1.Flex 2 OCPU / 12 GB)</text>
  <text x="860" y="229" fill="#f8fafc" font-size="12.5">• Prometheus v3.2.1 (30d, Tailscale only)</text>
  <text x="860" y="252" fill="#f8fafc" font-size="12.5">• Alertmanager v0.28.1 → Discord (3 ch)</text>
  <text x="860" y="275" fill="#f8fafc" font-size="12.5">• Loki 3.4.2 (14d TSDB, filtered logs)</text>
  <text x="860" y="298" fill="#f8fafc" font-size="12.5">• Grafana 11.5.2 (telemetry SSO)</text>
  <text x="860" y="321" fill="#f8fafc" font-size="12.5">• Glance v0.8.8 + Data Diode (platform)</text>
  <text x="860" y="344" fill="#f8fafc" font-size="12.5">• cloudflared (host-mode connector)</text>
  <text x="860" y="372" fill="#bae6fd" font-size="11.5" font-weight="600">50 GB boot + 50 GB oci-data-obs (ext4)</text>

  <rect x="844" y="412" width="338" height="116" rx="8" fill="#1e293b" stroke="#38bdf8" stroke-width="1.4"/>
  <text x="860" y="438" fill="#bae6fd" font-size="13.5" font-weight="700">2 × E2.1.Micro (DMZ &amp; Witness)</text>
  <text x="860" y="463" fill="#f8fafc" font-size="12.5">• oci-uptime-kuma: status.vijaysingh.cloud</text>
  <text x="860" y="486" fill="#f8fafc" font-size="12.5">• oci-witness: Tailscale + synthetic checks</text>
  <text x="860" y="510" fill="#cbd5e1" font-size="11.5" font-weight="500">4×50 = 200 GB Free Block • Bastion + Alarms</text>

  <rect x="844" y="544" width="338" height="146" rx="8" fill="#062c22" stroke="#10b981" stroke-width="1.4"/>
  <text x="860" y="570" fill="#a7f3d0" font-size="13.5" font-weight="700">OCI Object Storage (&lt; 20 GB Cap)</text>
  <text x="860" y="595" fill="#ecfdf5" font-size="12.5">• homelab-cnpg-immutable (14d rule)</text>
  <text x="860" y="618" fill="#ecfdf5" font-size="12">  postgres-ha-v2 WAL + base (130s drill)</text>
  <text x="860" y="643" fill="#ecfdf5" font-size="12.5">• homelab-backups (restic, AES-256)</text>
  <text x="860" y="666" fill="#ecfdf5" font-size="12">  PVE + 3 K3s nodes (04:00–04:20 IST, 21s)</text>

  <!-- On-Prem Home Lab -->
  <rect x="40" y="374" width="740" height="334" rx="12" fill="#0f172a" stroke="#10b981" stroke-width="2.2"/>
  <text x="60" y="402" fill="#a7f3d0" font-size="14" font-weight="700">HOME MINI PC — PROXMOX VE 9.1.1 (15,869 MiB DDR4 • LVM/ext4)</text>
  <text x="60" y="422" fill="#cbd5e1" font-size="12" font-weight="500">99-pve-fencing.conf • ACME TLS • Exporters on Tailscale only • Zero inbound NAT (single host)</text>

  <rect x="60" y="440" width="352" height="248" rx="8" fill="#1e293b" stroke="#64748b" stroke-width="1.4"/>
  <text x="76" y="466" fill="#f8fafc" font-size="13.5" font-weight="700">3-VM K3s Cluster (Flux CD v2 + SOPS)</text>
  <text x="76" y="492" fill="#f1f5f9" font-size="12.5">• cloudflared (2/2 HA) → Traefik (2/2 HA)</text>
  <text x="76" y="516" fill="#f1f5f9" font-size="12.5">• CNPG postgres-ha (2/2 • isolated DBs)</text>
  <text x="76" y="540" fill="#f1f5f9" font-size="12.5">• worker-01: Hub, Miniflux, Linkding, Ryot</text>
  <text x="76" y="564" fill="#f1f5f9" font-size="12.5">• worker-02: n8n, Paperless OCR, Kavita</text>
  <text x="76" y="588" fill="#f1f5f9" font-size="12.5">• kwatch + Flux notification-controller</text>
  <text x="76" y="613" fill="#bae6fd" font-size="12.5" font-weight="600">• Lean agents: prom-agent + fluent-bit</text>
  <text x="76" y="635" fill="#e2e8f0" font-size="11.5">  + kube-state-metrics + node-exporter</text>
  <text x="76" y="666" fill="#a7f3d0" font-size="11.5" font-weight="600">1 CP (3G) + 2 Workers (4.75G ea) • bpg/proxmox</text>

  <rect x="430" y="440" width="330" height="116" rx="8" fill="#1e293b" stroke="#10b981" stroke-width="1.4"/>
  <text x="446" y="466" fill="#a7f3d0" font-size="13.5" font-weight="700">Tier 1: 256 GB NVMe (ALL live PVCs)</text>
  <text x="446" y="492" fill="#f1f5f9" font-size="12.5">• Proxmox OS + 3 VM disks (20.5% pool)</text>
  <text x="446" y="516" fill="#f1f5f9" font-size="12.5">• CNPG, paperless, n8n, books, ryot, links</text>
  <text x="446" y="540" fill="#a7f3d0" font-size="11.5" font-weight="600">SMART: 18% wear • 47°C • 0 media errors</text>

  <rect x="430" y="572" width="330" height="116" rx="8" fill="#1e293b" stroke="#f59e0b" stroke-width="1.8"/>
  <text x="446" y="598" fill="#fde68a" font-size="13.5" font-weight="700">Tier 2: 1 TB SATA HDD (Cache Only)</text>
  <text x="446" y="624" fill="#f1f5f9" font-size="12.5">• vzdump cache (03:00 IST, zstd=1, keep 3)</text>
  <text x="446" y="648" fill="#f1f5f9" font-size="12.5">• Aging Toshiba HDD • zero live app data</text>
  <text x="446" y="672" fill="#fde68a" font-size="11.5" font-weight="600">SMART watch (&gt;56 pend / &gt;7 uncorr)</text>

  <!-- Right-gutter link labels -->
  <rect x="752" y="458" width="96" height="36" rx="6" fill="#0b1120" stroke="#38bdf8" stroke-width="1.3"/>
  <text x="800" y="473" text-anchor="middle" fill="#bae6fd" font-size="11" font-weight="600">remote_write</text>
  <text x="800" y="487" text-anchor="middle" fill="#bae6fd" font-size="11" font-weight="600">+ Loki push</text>

  <rect x="754" y="596" width="92" height="36" rx="6" fill="#0b1120" stroke="#10b981" stroke-width="1.3"/>
  <text x="800" y="611" text-anchor="middle" fill="#a7f3d0" font-size="11" font-weight="600">WAL +</text>
  <text x="800" y="625" text-anchor="middle" fill="#a7f3d0" font-size="11" font-weight="600">restic S3</text>
</svg>
"""


def build_traffic_flow_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="548" viewBox="0 0 1200 548" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
  <defs>
    <linearGradient id="tf_bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0b1120"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
    <filter id="dotGlow" x="-100%" y="-100%" width="300%" height="300%">
      <feGaussianBlur stdDeviation="3" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <rect width="1200" height="548" rx="16" fill="url(#tf_bg)"/>
  <text x="40" y="46" fill="#f8fafc" font-size="24" font-weight="700">Homelab-Ops — 4 Active Traffic &amp; Control Flows</text>
  <text x="40" y="70" fill="#cbd5e1" font-size="13" font-weight="500">Animated data-plane &amp; control-plane paths (dots pass behind boxes • measured 45–171ms TTFB from OCI Mumbai)</text>

  <!-- Paths & Animated Dots (BEHIND node boxes) -->
  <path id="f1" d="M 190 152 L 890 152" stroke="#38bdf8" stroke-width="2.6" stroke-opacity="0.7" fill="none"/>
  <circle r="5" fill="#38bdf8" filter="url(#dotGlow)"><animateMotion dur="3.4s" repeatCount="indefinite"><mpath href="#f1"/></animateMotion></circle>
  <circle r="5" fill="#bae6fd" filter="url(#dotGlow)"><animateMotion dur="3.4s" begin="1.7s" repeatCount="indefinite"><mpath href="#f1"/></animateMotion></circle>

  <path id="f2" d="M 190 256 L 890 256" stroke="#818cf8" stroke-width="2.6" stroke-opacity="0.7" fill="none"/>
  <circle r="5" fill="#818cf8" filter="url(#dotGlow)"><animateMotion dur="3.8s" repeatCount="indefinite"><mpath href="#f2"/></animateMotion></circle>

  <path id="f3" d="M 220 360 L 890 360" stroke="#22d3ee" stroke-width="2.6" stroke-opacity="0.7" fill="none"/>
  <circle r="5" fill="#22d3ee" filter="url(#dotGlow)"><animateMotion dur="2.9s" repeatCount="indefinite"><mpath href="#f3"/></animateMotion></circle>
  <circle r="5" fill="#a5f3fc" filter="url(#dotGlow)"><animateMotion dur="2.9s" begin="1.45s" repeatCount="indefinite"><mpath href="#f3"/></animateMotion></circle>

  <path id="f4" d="M 220 464 L 890 464" stroke="#10b981" stroke-width="2.6" stroke-opacity="0.7" fill="none"/>
  <circle r="5" fill="#10b981" filter="url(#dotGlow)"><animateMotion dur="4.1s" repeatCount="indefinite"><mpath href="#f4"/></animateMotion></circle>

  <!-- Opaque Node Boxes (ON TOP) -->
  <text x="40" y="116" fill="#bae6fd" font-size="13.5" font-weight="700">1. PUBLIC HTTPS / ZERO-TRUST INGRESS (Zero Open Home Ports)</text>
  <rect x="40" y="130" width="150" height="44" rx="8" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/><text x="115" y="157" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">User / Webhook</text>
  <rect x="280" y="130" width="246" height="44" rx="8" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/><text x="403" y="157" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">Cloudflare Access SSO / Bypass</text>
  <rect x="580" y="130" width="232" height="44" rx="8" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/><text x="696" y="157" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">cloudflared + Traefik (2/2 HA)</text>
  <rect x="880" y="130" width="280" height="44" rx="8" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/><text x="1020" y="157" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">App Pod (hub, ocr, hooks, rss…)</text>

  <text x="40" y="220" fill="#c7d2fe" font-size="13.5" font-weight="700">2. DECLARATIVE GITOPS &amp; DUAL-KEY SOPS (age + GCP Cloud KMS)</text>
  <rect x="40" y="234" width="150" height="44" rx="8" fill="#162032" stroke="#818cf8" stroke-width="1.8"/><text x="115" y="261" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">PR (SOPS *.enc)</text>
  <rect x="280" y="234" width="246" height="44" rx="8" fill="#162032" stroke="#818cf8" stroke-width="1.8"/><text x="403" y="261" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">GitHub CI (validate + gitleaks)</text>
  <rect x="580" y="234" width="232" height="44" rx="8" fill="#162032" stroke="#818cf8" stroke-width="1.8"/><text x="696" y="261" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">Flux CD v2 (in-memory age)</text>
  <rect x="880" y="234" width="280" height="44" rx="8" fill="#162032" stroke="#818cf8" stroke-width="1.8"/><text x="1020" y="261" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">K3s + Cloudflare Pages (docs)</text>

  <text x="40" y="324" fill="#a5f3fc" font-size="13.5" font-weight="700">3. OFF-CLUSTER TELEMETRY, LOGS &amp; ALERTING (Tailscale → OCI Mumbai)</text>
  <rect x="40" y="338" width="186" height="44" rx="8" fill="#162032" stroke="#22d3ee" stroke-width="1.8"/><text x="133" y="365" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">PVE Exporters + K3s</text>
  <rect x="280" y="338" width="246" height="44" rx="8" fill="#162032" stroke="#22d3ee" stroke-width="1.8"/><text x="403" y="365" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">Tailscale WireGuard Mesh</text>
  <rect x="580" y="338" width="232" height="44" rx="8" fill="#162032" stroke="#22d3ee" stroke-width="1.8"/><text x="696" y="365" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">OCI Prom + Loki + AM</text>
  <rect x="880" y="338" width="280" height="44" rx="8" fill="#162032" stroke="#22d3ee" stroke-width="1.8"/><text x="1020" y="365" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">Grafana + Discord (3 channels)</text>

  <text x="40" y="428" fill="#a7f3d0" font-size="13.5" font-weight="700">4. 3-2-1 OFFSITE BACKUPS &amp; CNPG PITR (Measured Drills: 130s DB / 21s Files)</text>
  <rect x="40" y="442" width="186" height="44" rx="8" fill="#162032" stroke="#10b981" stroke-width="1.8"/><text x="133" y="469" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">CNPG WAL + Files / /etc</text>
  <rect x="280" y="442" width="246" height="44" rx="8" fill="#162032" stroke="#10b981" stroke-width="1.8"/><text x="403" y="469" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">Barman + restic (04:00–04:20 IST)</text>
  <rect x="580" y="442" width="232" height="44" rx="8" fill="#162032" stroke="#10b981" stroke-width="1.8"/><text x="696" y="469" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">OCI S3 (Versioned, &lt;20 GB)</text>
  <rect x="880" y="442" width="280" height="44" rx="8" fill="#162032" stroke="#10b981" stroke-width="1.8"/><text x="1020" y="469" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="600">DR Drills (Parity + SHA-256)</text>

  <text x="40" y="520" fill="#cbd5e1" font-size="12">Generated by docs/diagrams/build_diagrams.py — zero external assets, safe for GitHub README &amp; Cloudflare Pages.</text>
</svg>
"""


def build_k3s_3vm_topology_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="670" viewBox="0 0 1200 670" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("k3_")}
  <rect width="1200" height="670" rx="16" fill="url(#k3_bg)"/>
  <text x="40" y="46" fill="#f8fafc" font-size="24" font-weight="700">Proxmox VE 9 — 3-VM K3s Topology, Memory Fencing &amp; Storage</text>
  <text x="40" y="70" fill="#cbd5e1" font-size="13" font-weight="500">Single Intel Core i5 Mini PC (4C/8T • 15,869 MiB usable DDR4) • Legacy VM 500 retired • All live PVCs on healthy NVMe</text>

  <!-- Outer Host Box -->
  <rect x="40" y="96" width="1120" height="544" rx="14" fill="#0f172a" stroke="#64748b" stroke-width="2"/>
  <text x="64" y="124" fill="#f8fafc" font-size="13.5" font-weight="700">HOST: pve (Proxmox VE 9.1.1 • Kernel 6.17.2 • LVM/ext4 • ACME TLS pve.vijaysingh.cloud)</text>
  <text x="64" y="145" fill="#cbd5e1" font-size="12">99-pve-fencing.conf (swappiness=10, dirty_ratio=10, overcommit=0) • unattended-upgrades • Tailscale exporters (:9100 / :9633 / :9221)</text>

  <!-- RAM Budget Bar (15,869 MiB total) -->
  <text x="64" y="178" fill="#e2e8f0" font-size="12" font-weight="700">RAM ALLOCATION — 15,869 MiB USABLE (12,800 MiB VMs • 3,069 MiB Proxmox host + QEMU overhead)</text>
  <rect x="64" y="188" width="1072" height="32" rx="6" fill="#1e293b"/>
  <rect x="64" y="188" width="208" height="32" rx="6" fill="#6366f1"/>
  <rect x="272" y="188" width="328" height="32" fill="#0284c7"/>
  <rect x="600" y="188" width="328" height="32" fill="#0ea5e9"/>
  <rect x="928" y="188" width="208" height="32" rx="6" fill="#475569"/>
  <text x="168" y="209" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="700">control-01 · 3,072 MiB</text>
  <text x="436" y="209" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="700">worker-01 · 4,864 MiB</text>
  <text x="764" y="209" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="700">worker-02 · 4,864 MiB</text>
  <text x="1032" y="209" text-anchor="middle" fill="#f8fafc" font-size="12" font-weight="700">PVE + QEMU · ~3.0 GiB</text>

  <!-- Connector lines (BEHIND VM boxes) -->
  <path d="M 380 350 L 418 350" stroke="#38bdf8" stroke-width="2.2" stroke-dasharray="4,3" fill="none" marker-end="url(#k3_arrowSky)"/>
  <path d="M 754 350 L 792 350" stroke="#10b981" stroke-width="2.2" stroke-dasharray="4,3" fill="none" marker-start="url(#k3_arrowEmerald)" marker-end="url(#k3_arrowEmerald)"/>
  <path d="M 222 464 L 222 504" stroke="#818cf8" stroke-width="2.2" fill="none" marker-end="url(#k3_arrowIndigo)"/>
  <path d="M 586 464 L 586 504" stroke="#38bdf8" stroke-width="2.2" fill="none" marker-end="url(#k3_arrowSky)"/>
  <path d="M 964 464 L 964 504" stroke="#38bdf8" stroke-width="2.2" fill="none" marker-end="url(#k3_arrowSky)"/>

  <!-- VM 501: Control Plane -->
  <rect x="64" y="242" width="316" height="222" rx="10" fill="#162032" stroke="#818cf8" stroke-width="2"/>
  <text x="82" y="269" fill="#c7d2fe" font-size="14" font-weight="700">k3s-control-01 (VM 501)</text>
  <text x="82" y="289" fill="#cbd5e1" font-size="12">2 vCPU • 3,072 MiB • 20 GB thin NVMe</text>
  <rect x="80" y="302" width="284" height="26" rx="5" fill="#1e293b"/>
  <text x="92" y="320" fill="#f8fafc" font-size="11.5" font-weight="500">K3s v1.33.6 · SQLite (no etcd overhead)</text>
  <rect x="80" y="334" width="284" height="26" rx="5" fill="#1e293b"/>
  <text x="92" y="352" fill="#f8fafc" font-size="11.5" font-weight="500">Taint: CriticalAddonsOnly:NoSchedule</text>
  <rect x="80" y="366" width="284" height="26" rx="5" fill="#1e293b"/>
  <text x="92" y="384" fill="#f8fafc" font-size="11.5" font-weight="500">Flux CD v2 • CoreDNS • metrics-server</text>
  <rect x="80" y="398" width="284" height="26" rx="5" fill="#1e293b"/>
  <text x="92" y="416" fill="#e2e8f0" font-size="11.5">eviction-hard=memory.available&lt;250Mi</text>
  <text x="82" y="446" fill="#c7d2fe" font-size="11.5" font-weight="600">restic 04:20 IST: sqlite3 .backup + TLS</text>

  <!-- VM 502: Worker 01 -->
  <rect x="418" y="242" width="336" height="222" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="2"/>
  <text x="436" y="269" fill="#bae6fd" font-size="14" font-weight="700">k3s-worker-01 (VM 502)</text>
  <text x="436" y="289" fill="#cbd5e1" font-size="12">2 vCPU • 4,864 MiB • 30 GB thin NVMe</text>
  <rect x="434" y="302" width="304" height="26" rx="5" fill="#0c2d48"/>
  <text x="446" y="320" fill="#e0f2fe" font-size="11.5" font-weight="600">HA: cloudflared #1 • Traefik #1</text>
  <rect x="434" y="334" width="304" height="26" rx="5" fill="#062c22"/>
  <text x="446" y="352" fill="#a7f3d0" font-size="11.5" font-weight="600">DB: CNPG postgres-ha peer (NVMe)</text>
  <rect x="434" y="366" width="304" height="26" rx="5" fill="#1e293b"/>
  <text x="446" y="384" fill="#f8fafc" font-size="11.5" font-weight="500">Apps: Hub, Miniflux, Linkding, Ryot</text>
  <rect x="434" y="398" width="304" height="26" rx="5" fill="#1e293b"/>
  <text x="446" y="416" fill="#e2e8f0" font-size="11.5">Agents: prom-agent • fluent-bit • kwatch</text>
  <text x="436" y="446" fill="#bae6fd" font-size="11.5" font-weight="600">restic 04:15 IST: ryot/linkding + k3s cfg</text>

  <!-- VM 503: Worker 02 -->
  <rect x="792" y="242" width="344" height="222" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="2"/>
  <text x="810" y="269" fill="#bae6fd" font-size="14" font-weight="700">k3s-worker-02 (VM 503)</text>
  <text x="810" y="289" fill="#cbd5e1" font-size="12">2 vCPU • 4,864 MiB • 30 GB thin NVMe</text>
  <rect x="808" y="302" width="312" height="26" rx="5" fill="#0c2d48"/>
  <text x="820" y="320" fill="#e0f2fe" font-size="11.5" font-weight="600">HA: cloudflared #2 • Traefik #2</text>
  <rect x="808" y="334" width="312" height="26" rx="5" fill="#062c22"/>
  <text x="820" y="352" fill="#a7f3d0" font-size="11.5" font-weight="600">DB: CNPG postgres-ha peer (NVMe)</text>
  <rect x="808" y="366" width="312" height="26" rx="5" fill="#1e293b"/>
  <text x="820" y="384" fill="#f8fafc" font-size="11.5" font-weight="500">Apps: n8n, Paperless OCR + Redis, Kavita</text>
  <rect x="808" y="398" width="312" height="26" rx="5" fill="#1e293b"/>
  <text x="820" y="416" fill="#e2e8f0" font-size="11.5">Agents: fluent-bit • node-exporter (DS)</text>
  <text x="810" y="446" fill="#bae6fd" font-size="11.5" font-weight="600">restic 04:10 IST: paperless/n8n/kavita</text>

  <!-- Pill on CNPG replication line -->
  <rect x="750" y="335" width="46" height="24" rx="5" fill="#0b1120" stroke="#10b981" stroke-width="1.2"/>
  <text x="773" y="351" text-anchor="middle" fill="#a7f3d0" font-size="11" font-weight="700">WAL</text>

  <!-- Bottom Storage Row -->
  <rect x="64" y="504" width="690" height="114" rx="10" fill="#062c22" stroke="#10b981" stroke-width="2"/>
  <text x="84" y="532" fill="#a7f3d0" font-size="14" font-weight="700">TIER 1 — 256 GB M.2 NVMe SSD (/dev/nvme0n1 • local-lvm thin pool)</text>
  <text x="84" y="558" fill="#ecfdf5" font-size="12.5">• Proxmox root OS + 3 VM disks (20G + 30G + 30G thin, discard=on, ~20.5% used)</text>
  <text x="84" y="581" fill="#ecfdf5" font-size="12.5">• ALL live Kubernetes PVCs use local-path on healthy NVMe (~112 GB free)</text>
  <text x="84" y="604" fill="#a7f3d0" font-size="11.5" font-weight="600">SMART: 18% wear • 47°C • 0 media errors — No Rook-Ceph/Longhorn on 1 physical host</text>

  <rect x="776" y="504" width="360" height="114" rx="10" fill="#1e293b" stroke="#f59e0b" stroke-width="2"/>
  <text x="796" y="532" fill="#fde68a" font-size="14" font-weight="700">TIER 2 — 1 TB SATA HDD (Cache Only)</text>
  <text x="796" y="558" fill="#f8fafc" font-size="12.5">• /mnt/hdd/dump: vzdump zstd:1 (03:00)</text>
  <text x="796" y="581" fill="#f8fafc" font-size="12.5">• keep-last=3 • regenerable cache only</text>
  <text x="796" y="604" fill="#fde68a" font-size="11.5" font-weight="600">Toshiba HDD: 56 pend / 7 uncorr watch</text>
</svg>
"""


def build_gitops_sops_pipeline_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="568" viewBox="0 0 1200 568" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("go_")}
  <rect width="1200" height="568" rx="16" fill="url(#go_bg)"/>
  <text x="40" y="46" fill="#f8fafc" font-size="24" font-weight="700">GitOps Delivery, CI Gates &amp; Dual-Key SOPS Pipeline</text>
  <text x="40" y="70" fill="#cbd5e1" font-size="13" font-weight="500">Pull-based Flux CD v2 • SHA-pinned node24 GitHub Actions • protect-main Ruleset • age + GCP Cloud KMS recovery</text>

  <!-- Main horizontal pipeline connectors (BEHIND boxes) -->
  <path d="M 228 198 L 268 198" stroke="#818cf8" stroke-width="2.6" fill="none" marker-end="url(#go_arrowIndigo)"/>
  <path d="M 556 198 L 596 198" stroke="#38bdf8" stroke-width="2.6" fill="none" marker-end="url(#go_arrowSky)"/>
  <path d="M 884 198 L 924 198" stroke="#10b981" stroke-width="2.6" fill="none" marker-end="url(#go_arrowEmerald)"/>

  <!-- Secondary branches -->
  <path d="M 740 286 L 740 344" stroke="#38bdf8" stroke-width="2.2" fill="none" marker-end="url(#go_arrowSky)"/>
  <path d="M 1038 286 L 1038 344" stroke="#10b981" stroke-width="2.2" fill="none" marker-end="url(#go_arrowEmerald)"/>
  <path d="M 134 344 L 134 286" stroke="#f59e0b" stroke-width="2.2" stroke-dasharray="5,4" fill="none" marker-end="url(#go_arrowAmber)"/>
  <path d="M 412 344 L 412 286" stroke="#818cf8" stroke-width="2.2" stroke-dasharray="5,4" fill="none" marker-end="url(#go_arrowIndigo)"/>

  <!-- Stage 1: PR -->
  <rect x="40" y="110" width="188" height="176" rx="10" fill="#162032" stroke="#818cf8" stroke-width="2"/>
  <text x="56" y="138" fill="#c7d2fe" font-size="13" font-weight="700">1. PULL REQUEST</text>
  <text x="56" y="166" fill="#f8fafc" font-size="12">• Feature branch</text>
  <text x="56" y="190" fill="#f8fafc" font-size="12">• .githooks/pre-commit</text>
  <text x="56" y="214" fill="#f8fafc" font-size="12">• *.enc.yaml encrypted</text>
  <text x="56" y="238" fill="#f8fafc" font-size="12">• Digest-pinned images</text>
  <text x="56" y="266" fill="#cbd5e1" font-size="11.5" font-weight="500">No direct push to main</text>

  <!-- Stage 2: Ruleset CI -->
  <rect x="268" y="110" width="288" height="176" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="2"/>
  <text x="286" y="138" fill="#bae6fd" font-size="13" font-weight="700">2. protect-main RULESET (CI)</text>
  <text x="286" y="166" fill="#f8fafc" font-size="12">• Gitleaks v3.0.0 secret scan</text>
  <text x="286" y="190" fill="#f8fafc" font-size="12">• Kustomize + kubeconform</text>
  <text x="286" y="214" fill="#f8fafc" font-size="12">• terraform fmt/validate + promtool</text>
  <text x="286" y="238" fill="#f8fafc" font-size="12">• yamllint + auto-docs --check</text>
  <text x="286" y="266" fill="#bae6fd" font-size="11.5" font-weight="600">All 6 Actions SHA-pinned (node24)</text>

  <!-- Stage 3: main -->
  <rect x="596" y="110" width="288" height="176" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="2"/>
  <text x="614" y="138" fill="#bae6fd" font-size="13" font-weight="700">3. MERGE → origin/main</text>
  <text x="614" y="166" fill="#f8fafc" font-size="12">• GitRepository poll: 1m</text>
  <text x="614" y="190" fill="#f8fafc" font-size="12">• Kustomization apply: 10m</text>
  <text x="614" y="214" fill="#f8fafc" font-size="12">• Public HTTPS clone (no SSH key)</text>
  <text x="614" y="238" fill="#f8fafc" font-size="12">• Nightly WIF Terraform drift CI</text>
  <text x="614" y="266" fill="#cbd5e1" font-size="11.5" font-weight="500">Rollback: git revert + PR</text>

  <!-- Stage 4: Flux -->
  <rect x="924" y="110" width="236" height="176" rx="10" fill="#062c22" stroke="#10b981" stroke-width="2"/>
  <text x="940" y="138" fill="#a7f3d0" font-size="13" font-weight="700">4. FLUX CD v2 ORDER</text>
  <text x="940" y="168" fill="#ecfdf5" font-size="12.5" font-weight="700">flux-system</text>
  <text x="940" y="192" fill="#ecfdf5" font-size="12" font-weight="600">  ↳ platform (CNPG, CF, Traefik)</text>
  <text x="940" y="216" fill="#ecfdf5" font-size="12" font-weight="600">      ↳ apps (6 workloads)</text>
  <text x="940" y="242" fill="#a7f3d0" font-size="11.5" font-weight="600">prune: true • healthChecks</text>
  <text x="940" y="266" fill="#d1fae5" font-size="11.5">Discord alerts → #ops-info</text>

  <!-- Bottom Row -->
  <rect x="40" y="344" width="248" height="162" rx="10" fill="#1e293b" stroke="#f59e0b" stroke-width="2"/>
  <text x="58" y="372" fill="#fde68a" font-size="13" font-weight="700">RENOVATE GUARDRAILS</text>
  <text x="58" y="400" fill="#f8fafc" font-size="12">• 3-day release quarantine</text>
  <text x="58" y="423" fill="#f8fafc" font-size="12">• Weekly patch batch PRs</text>
  <text x="58" y="446" fill="#f8fafc" font-size="12">• Minor PRs isolated for review</text>
  <text x="58" y="469" fill="#f8fafc" font-size="12">• Postgres / CNPG major frozen</text>
  <text x="58" y="492" fill="#fde68a" font-size="11.5" font-weight="600">Docker, Helm, Actions, TF</text>

  <rect x="312" y="344" width="286" height="162" rx="10" fill="#1e293b" stroke="#818cf8" stroke-width="2"/>
  <text x="330" y="372" fill="#c7d2fe" font-size="13" font-weight="700">DUAL-KEY SOPS (8 / 8 FILES)</text>
  <text x="330" y="400" fill="#f8fafc" font-size="12">• Key 1: age (in-cluster Flux RAM)</text>
  <text x="330" y="423" fill="#e2e8f0" font-size="11.5">  No cloud call needed at runtime</text>
  <text x="330" y="446" fill="#f8fafc" font-size="12">• Key 2: GCP Cloud KMS (us-east1)</text>
  <text x="330" y="469" fill="#e2e8f0" font-size="11.5">  Tested w/ AGE_KEY_FILE=/dev/null</text>
  <text x="330" y="492" fill="#c7d2fe" font-size="11.5" font-weight="600">data/stringData only (~$0.06/mo)</text>

  <rect x="622" y="344" width="256" height="162" rx="10" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>
  <text x="640" y="372" fill="#bae6fd" font-size="13" font-weight="700">CLOUDFLARE PAGES (DOCS)</text>
  <text x="640" y="400" fill="#f8fafc" font-size="12">• docs-pages.yml on push</text>
  <text x="640" y="423" fill="#f8fafc" font-size="12">• MkDocs Material (--strict)</text>
  <text x="640" y="446" fill="#f8fafc" font-size="12">• No KUBECONFIG in CI</text>
  <text x="640" y="469" fill="#f8fafc" font-size="12">• Stays up if home goes down</text>
  <text x="640" y="492" fill="#bae6fd" font-size="11.5" font-weight="600">docs.vijaysingh.cloud</text>

  <rect x="902" y="344" width="258" height="162" rx="10" fill="#1e293b" stroke="#10b981" stroke-width="2"/>
  <text x="920" y="372" fill="#a7f3d0" font-size="13" font-weight="700">LIVE CLUSTER ENFORCEMENT</text>
  <text x="920" y="400" fill="#f8fafc" font-size="12">• Manual kubectl drift reverted</text>
  <text x="920" y="423" fill="#f8fafc" font-size="12">• Suspend parent + child before</text>
  <text x="920" y="446" fill="#f8fafc" font-size="12">  any temporary live patch</text>
  <text x="920" y="469" fill="#f8fafc" font-size="12">• kwatch posts crash snippets</text>
  <text x="920" y="492" fill="#a7f3d0" font-size="11.5" font-weight="600">flux-system / platform / apps: OK</text>

  <text x="40" y="538" fill="#cbd5e1" font-size="12">Generated by docs/diagrams/build_diagrams.py — zero secrets or private keys stored in Git.</text>
</svg>
"""


def build_oci_observability_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="608" viewBox="0 0 1240 608" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("ob_")}
  <rect width="1240" height="608" rx="16" fill="url(#ob_bg)"/>
  <text x="40" y="46" fill="#f8fafc" font-size="24" font-weight="700">Off-Cluster Observability, Alerting &amp; Public Data Diode</text>
  <text x="40" y="70" fill="#cbd5e1" font-size="13" font-weight="500">Observer/observed separation: Prometheus, Loki, Alertmanager, Grafana &amp; Glance run on OCI Mumbai (survive home outages)</text>

  <!-- Connector Paths (BEHIND boxes) -->
  <path d="M 300 220 L 414 220" stroke="#38bdf8" stroke-width="2.4" fill="none" marker-end="url(#ob_arrowSky)"/>
  <path d="M 300 416 L 414 416" stroke="#22d3ee" stroke-width="2.4" fill="none" marker-end="url(#ob_arrowSky)"/>
  <path d="M 792 222 L 870 222" stroke="#f59e0b" stroke-width="2.4" fill="none" marker-end="url(#ob_arrowAmber)"/>
  <path d="M 792 346 L 870 346" stroke="#38bdf8" stroke-width="2.4" fill="none" marker-end="url(#ob_arrowSky)"/>
  <path d="M 792 470 L 870 470" stroke="#10b981" stroke-width="2.4" fill="none" marker-end="url(#ob_arrowEmerald)"/>

  <!-- Home Collectors Column -->
  <rect x="40" y="110" width="260" height="218" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="2"/>
  <text x="58" y="138" fill="#bae6fd" font-size="13.5" font-weight="700">PROXMOX EXPORTERS</text>
  <text x="58" y="160" fill="#cbd5e1" font-size="11.5">Bound strictly to Tailscale IP</text>
  <rect x="56" y="176" width="228" height="34" rx="6" fill="#1e293b"/><text x="70" y="198" fill="#f8fafc" font-size="12" font-weight="500">node_exporter (:9100)</text>
  <rect x="56" y="218" width="228" height="34" rx="6" fill="#1e293b"/><text x="70" y="240" fill="#f8fafc" font-size="12" font-weight="500">smartctl_exporter (:9633)</text>
  <rect x="56" y="260" width="228" height="34" rx="6" fill="#1e293b"/><text x="70" y="282" fill="#f8fafc" font-size="12" font-weight="500">pve-exporter (:9221, read-only)</text>

  <rect x="40" y="348" width="260" height="200" rx="10" fill="#162032" stroke="#22d3ee" stroke-width="2"/>
  <text x="58" y="376" fill="#a5f3fc" font-size="13.5" font-weight="700">K3S LEAN AGENTS</text>
  <text x="58" y="398" fill="#cbd5e1" font-size="11.5">Frees ~1.5 GiB RAM on Mini PC</text>
  <rect x="56" y="414" width="228" height="32" rx="6" fill="#1e293b"/><text x="70" y="435" fill="#f8fafc" font-size="12" font-weight="500">Prometheus Agent (remote_write)</text>
  <rect x="56" y="454" width="228" height="32" rx="6" fill="#1e293b"/><text x="70" y="475" fill="#f8fafc" font-size="12" font-weight="500">kube-state-metrics + node-exp</text>
  <rect x="56" y="494" width="228" height="32" rx="6" fill="#1e293b"/><text x="70" y="515" fill="#f8fafc" font-size="12" font-weight="500">Fluent Bit (drops /healthz noise)</text>

  <!-- Tailscale pill labels -->
  <rect x="310" y="207" width="94" height="26" rx="11" fill="#0b1120" stroke="#38bdf8" stroke-width="1.4"/>
  <text x="357" y="224" text-anchor="middle" fill="#bae6fd" font-size="11" font-weight="600">Scrape</text>
  <rect x="310" y="403" width="94" height="26" rx="11" fill="#0b1120" stroke="#22d3ee" stroke-width="1.4"/>
  <text x="357" y="420" text-anchor="middle" fill="#a5f3fc" font-size="11" font-weight="600">Push / WAL</text>
  <text x="357" y="324" text-anchor="middle" fill="#e2e8f0" font-size="11.5" font-weight="600">Tailscale Mesh</text>

  <!-- Center OCI Core A1 Box -->
  <rect x="414" y="110" width="378" height="438" rx="12" fill="#0f172a" stroke="#10b981" stroke-width="2.2"/>
  <text x="434" y="138" fill="#a7f3d0" font-size="14" font-weight="700">oci-core-a1 (OCI Mumbai • 2 OCPU / 12 GB)</text>
  <text x="434" y="159" fill="#cbd5e1" font-size="11.5" font-weight="500">50 GB ext4 oci-data-obs • Tailscale / loopback only</text>

  <rect x="434" y="176" width="338" height="92" rx="8" fill="#162032" stroke="#38bdf8" stroke-width="1.4"/>
  <text x="450" y="202" fill="#bae6fd" font-size="13" font-weight="700">Alertmanager v0.28.1 (14 PromQL rules)</text>
  <text x="450" y="226" fill="#f1f5f9" font-size="11.5">HomelabMetricsMissing • K3sRemoteWriteMissing</text>
  <text x="450" y="247" fill="#f1f5f9" font-size="11.5">CnpgContinuousArchivingFailing • SMART watch</text>

  <rect x="434" y="284" width="338" height="108" rx="8" fill="#162032" stroke="#38bdf8" stroke-width="1.4"/>
  <text x="450" y="310" fill="#bae6fd" font-size="13" font-weight="700">Prometheus + Loki + Grafana (11.5.2)</text>
  <text x="450" y="334" fill="#f1f5f9" font-size="12">• Prom TSDB v3.2.1: 30d (5/5 targets up)</text>
  <text x="450" y="356" fill="#f1f5f9" font-size="12">• Loki 3.4.2: 14d logs (SilentNodeLogs &gt;30m)</text>
  <text x="450" y="378" fill="#f1f5f9" font-size="12">• Grafana: telemetry.vijaysingh.cloud (SSO)</text>

  <rect x="434" y="408" width="338" height="120" rx="8" fill="#062c22" stroke="#10b981" stroke-width="1.6"/>
  <text x="450" y="434" fill="#a7f3d0" font-size="13" font-weight="700">Data Diode (60s timer) → Glance v0.8.8</text>
  <text x="450" y="458" fill="#ecfdf5" font-size="11.5">• Strict allow-list + deny-regex sanitizer</text>
  <text x="450" y="479" fill="#ecfdf5" font-size="11.5">• Atomic write inside dir mount ./assets</text>
  <text x="450" y="500" fill="#ecfdf5" font-size="11.5">• Guarded epoch=0 backup age • 6h sparks</text>
  <text x="450" y="519" fill="#a7f3d0" font-size="11.5" font-weight="600">Public read-only: platform.vijaysingh.cloud</text>

  <!-- Right Outputs Column -->
  <rect x="870" y="148" width="330" height="134" rx="10" fill="#162032" stroke="#f59e0b" stroke-width="2"/>
  <text x="888" y="176" fill="#fde68a" font-size="13.5" font-weight="700">DISCORD (3 SEVERITY CHANNELS)</text>
  <text x="888" y="203" fill="#fecaca" font-size="12" font-weight="600">• #alerts-critical (outages, WAL fail)</text>
  <text x="888" y="228" fill="#fef08a" font-size="12" font-weight="600">• #alerts-warning (temp, disk, GCP bill)</text>
  <text x="888" y="253" fill="#bae6fd" font-size="12" font-weight="600">• #ops-info (Flux sync, kwatch, drift)</text>

  <rect x="870" y="298" width="330" height="114" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="2"/>
  <text x="888" y="326" fill="#bae6fd" font-size="13.5" font-weight="700">OUT-OF-BAND SELF-CHECKS</text>
  <text x="888" y="351" fill="#f8fafc" font-size="12">• Watchdog push every 2m → Kuma</text>
  <text x="888" y="374" fill="#f8fafc" font-size="12">• oci-witness synthetic probes</text>
  <text x="888" y="397" fill="#f8fafc" font-size="12">• OCI Cloud Monitoring (CPU/RAM)</text>

  <rect x="870" y="428" width="330" height="114" rx="10" fill="#162032" stroke="#10b981" stroke-width="2"/>
  <text x="888" y="456" fill="#a7f3d0" font-size="13.5" font-weight="700">PUBLIC STATUS &amp; SHOWCASE</text>
  <text x="888" y="481" fill="#f8fafc" font-size="12">• platform.vijaysingh.cloud (Glance)</text>
  <text x="888" y="504" fill="#f8fafc" font-size="12">• status.vijaysingh.cloud (Kuma)</text>
  <text x="888" y="527" fill="#cbd5e1" font-size="11.5">No cookies • no trackers • HSTS + CSP</text>

  <text x="40" y="580" fill="#cbd5e1" font-size="12">Generated by docs/diagrams/build_diagrams.py — OCI internal ports (:9090, :9093, :3100) are blocked from the public internet.</text>
</svg>
"""


def build_backup_dr_flow_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="584" viewBox="0 0 1200 584" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("dr_")}
  <rect width="1200" height="584" rx="16" fill="url(#dr_bg)"/>
  <text x="40" y="46" fill="#f8fafc" font-size="24" font-weight="700">3-2-1 Backup Schedule (IST), CNPG PITR &amp; Offsite DR Drills</text>
  <text x="40" y="70" fill="#cbd5e1" font-size="13" font-weight="500">All OCI Object Storage kept &lt;20 GB Always-Free cap • Full vzdump VM images stay strictly local (never uploaded to OCI)</text>

  <!-- Connector Paths (BEHIND boxes) -->
  <path d="M 340 162 L 416 162" stroke="#f59e0b" stroke-width="2.4" fill="none" marker-end="url(#dr_arrowAmber)"/>
  <path d="M 340 284 L 416 284" stroke="#10b981" stroke-width="2.4" fill="none" marker-end="url(#dr_arrowEmerald)"/>
  <path d="M 340 412 L 416 412" stroke="#38bdf8" stroke-width="2.4" fill="none" marker-end="url(#dr_arrowSky)"/>
  <path d="M 792 284 L 866 284" stroke="#10b981" stroke-width="2.4" fill="none" marker-end="url(#dr_arrowEmerald)"/>
  <path d="M 792 412 L 866 412" stroke="#38bdf8" stroke-width="2.4" fill="none" marker-end="url(#dr_arrowSky)"/>

  <!-- Column 1: Sources & IST Schedule -->
  <rect x="40" y="106" width="300" height="110" rx="10" fill="#162032" stroke="#f59e0b" stroke-width="2"/>
  <text x="58" y="134" fill="#fde68a" font-size="13" font-weight="700">03:00 IST · PROXMOX vzdump</text>
  <text x="58" y="159" fill="#f8fafc" font-size="12">• VMs 501, 502, 503 snapshots</text>
  <text x="58" y="182" fill="#f8fafc" font-size="12">• zstd --threads=1 • keep-last=3</text>
  <text x="58" y="204" fill="#fde68a" font-size="11.5" font-weight="600">Protects host RAM during compress</text>

  <rect x="40" y="230" width="300" height="110" rx="10" fill="#162032" stroke="#10b981" stroke-width="2"/>
  <text x="58" y="258" fill="#a7f3d0" font-size="13" font-weight="700">CONT. + 03:00 IST · CNPG PITR</text>
  <text x="58" y="283" fill="#f8fafc" font-size="12">• serverName: postgres-ha-v2</text>
  <text x="58" y="306" fill="#f8fafc" font-size="12">• Dedicated DBs: n8n, paperless,</text>
  <text x="58" y="327" fill="#f8fafc" font-size="12">  miniflux, ryot (isolated roles)</text>

  <rect x="40" y="354" width="300" height="138" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="2"/>
  <text x="58" y="382" fill="#bae6fd" font-size="13" font-weight="700">04:00–04:20 IST · RESTIC (AES-256)</text>
  <text x="58" y="407" fill="#f8fafc" font-size="11.5">• 04:00 pve (/etc/pve, sysctl, jobs)</text>
  <text x="58" y="429" fill="#f8fafc" font-size="11.5">• 04:10 worker-02 (paperless/n8n/kavita)</text>
  <text x="58" y="451" fill="#f8fafc" font-size="11.5">• 04:15 worker-01 (ryot/linkding + k3s)</text>
  <text x="58" y="473" fill="#f8fafc" font-size="11.5">• 04:20 control-01 (sqlite3 .backup + TLS)</text>

  <!-- Column 2: Destinations -->
  <rect x="416" y="106" width="376" height="110" rx="10" fill="#1e293b" stroke="#f59e0b" stroke-width="2"/>
  <text x="434" y="134" fill="#fde68a" font-size="13" font-weight="700">LOCAL CACHE: /mnt/hdd/dump (SATA)</text>
  <text x="434" y="159" fill="#f8fafc" font-size="12">• Fast local VM restore if NVMe disk fails</text>
  <text x="434" y="182" fill="#f8fafc" font-size="12">• Regenerable only — zero unique data</text>
  <text x="434" y="204" fill="#fde68a" font-size="11.5" font-weight="600">Toshiba HDD SMART baseline active</text>

  <rect x="416" y="230" width="376" height="110" rx="10" fill="#062c22" stroke="#10b981" stroke-width="2"/>
  <text x="434" y="258" fill="#a7f3d0" font-size="13" font-weight="700">OCI: homelab-cnpg-immutable (S3)</text>
  <text x="434" y="283" fill="#ecfdf5" font-size="12">• Versioned bucket + 14-day lifecycle</text>
  <text x="434" y="306" fill="#ecfdf5" font-size="12">• Prefix postgres-ha-v2/ (isolated)</text>
  <text x="434" y="328" fill="#a7f3d0" font-size="11.5" font-weight="600">Alerts: ArchivingFailing &amp; BackupStale</text>

  <rect x="416" y="354" width="376" height="138" rx="10" fill="#0c2d48" stroke="#38bdf8" stroke-width="2"/>
  <text x="434" y="382" fill="#bae6fd" font-size="13" font-weight="700">OCI: homelab-backups (S3, restic)</text>
  <text x="434" y="407" fill="#f8fafc" font-size="12">• Client-side AES-256 before upload</text>
  <text x="434" y="430" fill="#f8fafc" font-size="12">• --keep-daily 7 --keep-weekly 4 --prune</text>
  <text x="434" y="453" fill="#f8fafc" font-size="12">• Offline password kept outside Git</text>
  <text x="434" y="476" fill="#bae6fd" font-size="11.5" font-weight="600">All 4 staggered node jobs exit 0</text>

  <!-- Column 3: Verified Drills -->
  <rect x="866" y="230" width="294" height="110" rx="10" fill="#162032" stroke="#10b981" stroke-width="2"/>
  <text x="884" y="258" fill="#a7f3d0" font-size="13.5" font-weight="700">CNPG DR DRILL: 130s</text>
  <text x="884" y="283" fill="#f8fafc" font-size="12">• scripts/dr-drill-cnpg.sh</text>
  <text x="884" y="306" fill="#f8fafc" font-size="12">• Isolated dr-drill-cnpg restore</text>
  <text x="884" y="328" fill="#a7f3d0" font-size="11.5" font-weight="600">postgres-ha-v2-verified (WAL 72→73)</text>

  <rect x="866" y="354" width="294" height="138" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="2"/>
  <text x="884" y="382" fill="#bae6fd" font-size="13.5" font-weight="700">RESTIC DR DRILL: 21s</text>
  <text x="884" y="407" fill="#f8fafc" font-size="12">• scripts/dr-drill-restic.sh</text>
  <text x="884" y="430" fill="#f8fafc" font-size="12">• check --read-data-subset=5%</text>
  <text x="884" y="453" fill="#f8fafc" font-size="12">• Sample restore + SHA-256 parity</text>
  <text x="884" y="476" fill="#bae6fd" font-size="11.5" font-weight="600">Auto-cleans /var/tmp/dr-drill</text>

  <!-- Bottom State & Cold Archive Strip -->
  <rect x="40" y="510" width="1120" height="46" rx="8" fill="#1e293b" stroke="#64748b" stroke-width="1.2"/>
  <text x="64" y="538" fill="#f1f5f9" font-size="12"><tspan fill="#c7d2fe" font-weight="700">State &amp; Cold Archives:</tspan>  OCI <tspan font-weight="600">homelab-terraform-state</tspan> (on-prem/oci)  •  GCP GCS <tspan font-weight="600">homelab-vijay-tfstate</tspan> (WIF drift)  •  GCP GCS <tspan font-weight="600">homelab-vijay-archive</tspan> (old TSDB)</text>
</svg>
"""


def build_zero_trust_access_matrix_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="588" viewBox="0 0 1200 588" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("zt_")}
  <rect width="1200" height="588" rx="16" fill="url(#zt_bg)"/>
  <text x="40" y="46" fill="#f8fafc" font-size="24" font-weight="700">Zero-Trust Access Matrix &amp; Network Boundaries</text>
  <text x="40" y="70" fill="#cbd5e1" font-size="13" font-weight="500">0 open home ports • 0 public OCI :22 hosts • 13/13 live HTTP auth checks verified from OCI Mumbai (45–171ms TTFB)</text>

  <!-- Connectors (BEHIND boxes) -->
  <path d="M 272 148 L 376 148" stroke="#10b981" stroke-width="2.4" fill="none" marker-end="url(#zt_arrowEmerald)"/>
  <path d="M 272 228 L 376 228" stroke="#f59e0b" stroke-width="2.4" fill="none" marker-end="url(#zt_arrowAmber)"/>
  <path d="M 272 308 L 376 308" stroke="#38bdf8" stroke-width="2.4" fill="none" marker-end="url(#zt_arrowSky)"/>
  <path d="M 272 398 L 376 398" stroke="#818cf8" stroke-width="2.4" fill="none" marker-end="url(#zt_arrowIndigo)"/>
  <path d="M 272 480 L 376 480" stroke="#818cf8" stroke-width="2.4" fill="none" marker-end="url(#zt_arrowIndigo)"/>

  <path d="M 734 148 L 830 148" stroke="#10b981" stroke-width="2.4" fill="none" marker-end="url(#zt_arrowEmerald)"/>
  <path d="M 734 228 L 830 228" stroke="#f59e0b" stroke-width="2.4" fill="none" marker-end="url(#zt_arrowAmber)"/>
  <path d="M 734 308 L 830 308" stroke="#38bdf8" stroke-width="2.4" fill="none" marker-end="url(#zt_arrowSky)"/>
  <path d="M 734 398 L 830 398" stroke="#818cf8" stroke-width="2.4" fill="none" marker-end="url(#zt_arrowIndigo)"/>
  <path d="M 734 480 L 830 480" stroke="#818cf8" stroke-width="2.4" fill="none" marker-end="url(#zt_arrowIndigo)"/>

  <!-- Column Headers -->
  <text x="156" y="104" text-anchor="middle" fill="#e2e8f0" font-size="12" font-weight="700">ACTOR / SOURCE</text>
  <text x="555" y="104" text-anchor="middle" fill="#e2e8f0" font-size="12" font-weight="700">ENFORCEMENT GATE &amp; TRANSPORT</text>
  <text x="995" y="104" text-anchor="middle" fill="#e2e8f0" font-size="12" font-weight="700">ALLOWED TARGET</text>

  <!-- Row 1: Public Visitors -->
  <rect x="40" y="118" width="232" height="60" rx="8" fill="#162032" stroke="#10b981" stroke-width="1.8"/><text x="156" y="144" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="700">Public Visitors</text><text x="156" y="164" text-anchor="middle" fill="#a7f3d0" font-size="11.5">Unauthenticated HTTPS</text>
  <rect x="376" y="118" width="358" height="60" rx="8" fill="#062c22" stroke="#10b981" stroke-width="1.8"/><text x="555" y="144" text-anchor="middle" fill="#ecfdf5" font-size="12.5" font-weight="600">Cloudflare WAF • HSTS • CSP • Pages</text><text x="555" y="164" text-anchor="middle" fill="#a7f3d0" font-size="11.5">Read-only Data Diode (no cookies / trackers)</text>
  <rect x="830" y="118" width="330" height="60" rx="8" fill="#162032" stroke="#10b981" stroke-width="1.8"/><text x="995" y="144" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">platform • docs (200) • status (302)</text><text x="995" y="164" text-anchor="middle" fill="#cbd5e1" font-size="11.5">summary.json sanitized</text>

  <!-- Row 2: External Webhooks -->
  <rect x="40" y="198" width="232" height="60" rx="8" fill="#162032" stroke="#f59e0b" stroke-width="1.8"/><text x="156" y="224" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="700">External Webhooks</text><text x="156" y="244" text-anchor="middle" fill="#fde68a" font-size="11.5">POST callbacks</text>
  <rect x="376" y="198" width="358" height="60" rx="8" fill="#1e293b" stroke="#f59e0b" stroke-width="1.8"/><text x="555" y="224" text-anchor="middle" fill="#fef3c7" font-size="12.5" font-weight="600">Access Bypass (/webhook*) → QUIC</text><text x="555" y="244" text-anchor="middle" fill="#fde68a" font-size="11.5">Secret/HMAC check enforced inside n8n</text>
  <rect x="830" y="198" width="330" height="60" rx="8" fill="#162032" stroke="#f59e0b" stroke-width="1.8"/><text x="995" y="224" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">hooks.vijaysingh.cloud/webhook/*</text><text x="995" y="244" text-anchor="middle" fill="#cbd5e1" font-size="11.5">Probed: POST /auth-probe → 404 (not SSO)</text>

  <!-- Row 3: Operator Browser -->
  <rect x="40" y="278" width="232" height="60" rx="8" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/><text x="156" y="304" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="700">Operator Browser</text><text x="156" y="324" text-anchor="middle" fill="#bae6fd" font-size="11.5">Admin UI sessions</text>
  <rect x="376" y="278" width="358" height="60" rx="8" fill="#0c2d48" stroke="#38bdf8" stroke-width="1.8"/><text x="555" y="304" text-anchor="middle" fill="#e0f2fe" font-size="12.5" font-weight="600">Cloudflare Access SSO + MFA (Terraform)</text><text x="555" y="324" text-anchor="middle" fill="#bae6fd" font-size="11.5">0 MB RAM on Mini PC • 302 unauthenticated</text>
  <rect x="830" y="278" width="330" height="60" rx="8" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/><text x="995" y="304" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">hub • telemetry • ocr • books • rss • links</text><text x="995" y="324" text-anchor="middle" fill="#cbd5e1" font-size="11.5">+ health &amp; hooks UI (NetworkPolicy behind)</text>

  <!-- Row 4: Admin Laptop & Break-Glass -->
  <rect x="40" y="368" width="232" height="60" rx="8" fill="#162032" stroke="#818cf8" stroke-width="1.8"/><text x="156" y="394" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="700">Admin Laptop / SSH</text><text x="156" y="414" text-anchor="middle" fill="#c7d2fe" font-size="11.5">Direct CLI &amp; break-glass</text>
  <rect x="376" y="368" width="358" height="60" rx="8" fill="#1e293b" stroke="#818cf8" stroke-width="1.8"/><text x="555" y="394" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">Tailscale tag:infra + Bastion / GCP IAP</text><text x="555" y="414" text-anchor="middle" fill="#c7d2fe" font-size="11.5">Public OCI :22 blocked (NSG/SL + UFW)</text>
  <rect x="830" y="368" width="330" height="60" rx="8" fill="#162032" stroke="#818cf8" stroke-width="1.8"/><text x="995" y="394" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">pve • 3 K3s VMs • 3 OCI VMs • e2-micro</text><text x="995" y="414" text-anchor="middle" fill="#cbd5e1" font-size="11.5">GCP e2-micro is IPv6-only (no public IPv4)</text>

  <!-- Row 5: GitHub Actions -->
  <rect x="40" y="450" width="232" height="60" rx="8" fill="#162032" stroke="#818cf8" stroke-width="1.8"/><text x="156" y="476" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="700">GitHub Actions</text><text x="156" y="496" text-anchor="middle" fill="#c7d2fe" font-size="11.5">Nightly drift &amp; Pages</text>
  <rect x="376" y="450" width="358" height="60" rx="8" fill="#1e293b" stroke="#818cf8" stroke-width="1.8"/><text x="555" y="476" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">Keyless GCP WIF (0 static SA JSON keys)</text><text x="555" y="496" text-anchor="middle" fill="#c7d2fe" font-size="11.5">Read-only viewer + securityReviewer</text>
  <rect x="830" y="450" width="330" height="60" rx="8" fill="#162032" stroke="#818cf8" stroke-width="1.8"/><text x="995" y="476" text-anchor="middle" fill="#f8fafc" font-size="12.5" font-weight="600">GCS tfstate plan + Cloudflare Pages</text><text x="995" y="496" text-anchor="middle" fill="#cbd5e1" font-size="11.5">No cluster kubeconfig stored in CI</text>

  <!-- Bottom Honest Caveat Strip -->
  <rect x="40" y="528" width="1120" height="38" rx="6" fill="#1e293b" stroke="#64748b" stroke-width="1"/>
  <text x="58" y="551" fill="#e2e8f0" font-size="11.5" font-weight="500">Trade-off: pod-initiated egress uses direct home CGNAT (single-VPS egress relay skipped to avoid outbound SPOF; NetworkPolicy blocks LAN/pve access).</text>
</svg>
"""


DIAGRAMS = {
    "homelab-architecture.svg": build_architecture_svg,
    "homelab-traffic-flow.svg": build_traffic_flow_svg,
    "k3s-3vm-topology.svg": build_k3s_3vm_topology_svg,
    "gitops-sops-pipeline.svg": build_gitops_sops_pipeline_svg,
    "oci-observability-alerting.svg": build_oci_observability_svg,
    "backup-dr-pitr-flow.svg": build_backup_dr_flow_svg,
    "zero-trust-access-matrix.svg": build_zero_trust_access_matrix_svg,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate and validate Homelab-Ops vector SVGs")
    parser.add_argument("--sync-glance", action="store_true", help="Copy generated SVGs into infrastructure/oci/glance/assets/")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, builder in DIAGRAMS.items():
        svg_text = builder()
        ET.fromstring(svg_text)
        dest = OUT_DIR / name
        dest.write_text(svg_text, encoding="utf-8")
        print(f"OK: {name} ({dest.stat().st_size} bytes)")
        if args.sync_glance:
            GLANCE_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, GLANCE_ASSETS_DIR / name)
    if args.sync_glance:
        print(f"SYNCED {len(DIAGRAMS)} SVGs -> {GLANCE_ASSETS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
