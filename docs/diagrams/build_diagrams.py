#!/usr/bin/env python3
"""Generate dark-themed vector diagrams for Homelab-Ops (pure Python stdlib).

Outputs 7 XML-validated SVGs into docs/diagrams/ (and mirrors them into
infrastructure/oci/glance/assets/ when invoked with --sync-glance):
  1. homelab-architecture.svg        - High-level hybrid-cloud topology
  2. homelab-traffic-flow.svg        - 4 animated active traffic/control flows
  3. k3s-3vm-topology.svg            - Proxmox VE 9 RAM fencing, 3-VM K3s & storage
  4. gitops-sops-pipeline.svg        - PR Ruleset, node24 CI, Flux CD v2 & dual-key SOPS
  5. oci-observability-alerting.svg  - Lean collectors -> OCI Prom/Loki/AM/Grafana/Glance
  6. backup-dr-pitr-flow.svg         - 3-2-1 IST schedule, CNPG PITR (130s) & restic (21s)
  7. zero-trust-access-matrix.svg    - Edge SSO, QUIC tunnels, NSG/UFW, Tailscale & WIF

All connectors and animated dots are drawn BEFORE opaque boxes/pills so lines
never cut through text. Zero real IPs, tokens, or secrets appear in outputs.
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
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#94a3b8"/>
    </marker>
  </defs>"""


def build_architecture_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 740" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("a_")}
  <rect width="1240" height="740" rx="16" fill="url(#a_bg)"/>
  <text x="40" y="48" fill="#f1f5f9" font-size="24" font-weight="700">Homelab-Ops — Hybrid-Cloud Homelab Architecture</text>
  <text x="40" y="72" fill="#94a3b8" font-size="13">Proxmox VE 9 • 3-VM K3s • Flux CD v2 • Dual-Key SOPS (age + GCP KMS ~$0.06/mo) • Off-Cluster OCI Observability • Zero Open Home Ports</text>

  <!-- Connector Paths (drawn BEHIND labels and boxes) -->
  <path d="M 200 302 L 200 368" stroke="#38bdf8" stroke-width="2.5" fill="none" marker-end="url(#a_arrowSky)"/>
  <path d="M 590 302 L 590 330 L 310 330 L 310 368" stroke="#818cf8" stroke-width="2.2" stroke-dasharray="6,4" fill="none" marker-end="url(#a_arrowIndigo)"/>
  <path d="M 366 206 L 822 206" stroke="#64748b" stroke-width="1.6" stroke-dasharray="5,4" fill="none" marker-end="url(#a_arrowSlate)"/>
  <path d="M 780 480 L 822 480" stroke="#38bdf8" stroke-width="2.4" fill="none" marker-end="url(#a_arrowSky)"/>
  <path d="M 780 618 L 822 618" stroke="#34d399" stroke-width="2.4" fill="none" marker-end="url(#a_arrowEmerald)"/>

  <!-- Cloudflare Edge -->
  <rect x="40" y="108" width="326" height="194" rx="12" fill="#0f172a" stroke="#38bdf8" stroke-width="2"/>
  <text x="60" y="136" fill="#7dd3fc" font-size="13.5" font-weight="700">CLOUDFLARE ZERO TRUST EDGE</text>
  <rect x="60" y="152" width="286" height="38" rx="6" fill="#1e293b"/>
  <text x="74" y="176" fill="#e2e8f0" font-size="12">Access SSO (0 MB RAM) + /webhook* Bypass</text>
  <rect x="60" y="200" width="286" height="38" rx="6" fill="#1e293b"/>
  <text x="74" y="224" fill="#e2e8f0" font-size="12">WAF + HSTS/CSP + Outbound QUIC Tunnels</text>
  <rect x="60" y="248" width="286" height="38" rx="6" fill="#1e293b"/>
  <text x="74" y="272" fill="#e2e8f0" font-size="12">Cloudflare Pages: docs.vijaysingh.cloud</text>

  <!-- GitHub + GCP Control -->
  <rect x="418" y="108" width="362" height="194" rx="12" fill="#0f172a" stroke="#818cf8" stroke-width="2"/>
  <text x="438" y="136" fill="#a5b4fc" font-size="13.5" font-weight="700">GITHUB ACTIONS &amp; GCP (us-east1)</text>
  <rect x="438" y="152" width="322" height="38" rx="6" fill="#1e293b"/>
  <text x="452" y="176" fill="#e2e8f0" font-size="12">SHA-pinned node24 CI: validate, gitleaks, drift</text>
  <rect x="438" y="200" width="322" height="38" rx="6" fill="#1e293b"/>
  <text x="452" y="224" fill="#e2e8f0" font-size="12">GCP Cloud KMS (SOPS backup ~$0.06/mo) + WIF</text>
  <rect x="438" y="248" width="322" height="38" rx="6" fill="#1e293b"/>
  <text x="452" y="272" fill="#e2e8f0" font-size="12">GCS tfstate + archive • e2-micro IPv6 + IAP</text>

  <!-- Connector pill labels -->
  <rect x="122" y="320" width="156" height="22" rx="11" fill="#0b1120" stroke="#38bdf8" stroke-opacity="0.5"/>
  <text x="200" y="335" text-anchor="middle" fill="#7dd3fc" font-size="11">QUIC Tunnel (HTTPS)</text>

  <rect x="348" y="319" width="144" height="22" rx="11" fill="#0b1120" stroke="#818cf8" stroke-opacity="0.5"/>
  <text x="420" y="334" text-anchor="middle" fill="#c7d2fe" font-size="11">Flux Pull + SOPS</text>

  <rect x="466" y="84" width="308" height="19" rx="9" fill="#0b1120"/>
  <text x="620" y="97" text-anchor="middle" fill="#94a3b8" font-size="11">Tailscale WireGuard Mesh (private metrics, logs, admin)</text>

  <!-- OCI Mumbai Off-Cluster Observability & DR -->
  <rect x="822" y="108" width="378" height="592" rx="12" fill="#0f172a" stroke="#10b981" stroke-width="2"/>
  <text x="842" y="136" fill="#6ee7b7" font-size="13.5" font-weight="700">OCI MUMBAI (ap-mumbai-1 • Always-Free)</text>
  <text x="842" y="155" fill="#94a3b8" font-size="11">Stays up during home power / ISP outage • Public :22 closed</text>

  <rect x="842" y="174" width="338" height="218" rx="8" fill="#111c2d" stroke="#38bdf8" stroke-width="1"/>
  <text x="858" y="199" fill="#bae6fd" font-size="13" font-weight="700">oci-core-a1 (A1.Flex 2 OCPU / 12 GB)</text>
  <text x="858" y="223" fill="#e2e8f0" font-size="12">• Prometheus v3.2.1 (30d TSDB, Tailscale only)</text>
  <text x="858" y="246" fill="#e2e8f0" font-size="12">• Alertmanager v0.28.1 → Discord (3 channels)</text>
  <text x="858" y="269" fill="#e2e8f0" font-size="12">• Loki 3.4.2 (14d TSDB, filtered pod logs)</text>
  <text x="858" y="292" fill="#e2e8f0" font-size="12">• Grafana 11.5.2 (telemetry.vijaysingh.cloud)</text>
  <text x="858" y="315" fill="#e2e8f0" font-size="12">• Glance v0.8.8 + Data Diode (platform)</text>
  <text x="858" y="338" fill="#e2e8f0" font-size="12">• cloudflared (host-mode connector)</text>
  <text x="858" y="366" fill="#7dd3fc" font-size="11">50 GB boot + 50 GB decoupled oci-data-obs (ext4)</text>

  <rect x="842" y="408" width="338" height="114" rx="8" fill="#1e293b" stroke="#38bdf8" stroke-width="1" stroke-opacity="0.7"/>
  <text x="858" y="434" fill="#7dd3fc" font-size="13" font-weight="700">2 × E2.1.Micro (DMZ &amp; Witness • 4×50 GB)</text>
  <text x="858" y="458" fill="#e2e8f0" font-size="12">• oci-uptime-kuma: status.vijaysingh.cloud (DMZ)</text>
  <text x="858" y="481" fill="#e2e8f0" font-size="12">• oci-witness: Tailscale + synthetic checks</text>
  <text x="858" y="504" fill="#94a3b8" font-size="11">200 / 200 GB Free Block • OCI Bastion + Alarms</text>

  <rect x="842" y="538" width="338" height="142" rx="8" fill="#062c22" stroke="#10b981" stroke-width="1"/>
  <text x="858" y="564" fill="#6ee7b7" font-size="13" font-weight="700">OCI Object Storage (&lt; 20 GB Free Cap)</text>
  <text x="858" y="588" fill="#d1fae5" font-size="12">• homelab-cnpg-immutable (versioned + 14d)</text>
  <text x="858" y="611" fill="#d1fae5" font-size="12">  CNPG postgres-ha-v2 WAL + base (130s drill)</text>
  <text x="858" y="635" fill="#d1fae5" font-size="12">• homelab-backups (restic, AES-256)</text>
  <text x="858" y="658" fill="#d1fae5" font-size="12">  PVE + 3 K3s nodes (04:00–04:20 IST, 21s)</text>

  <!-- On-Prem Home Lab -->
  <rect x="40" y="368" width="740" height="332" rx="12" fill="#0f172a" stroke="#10b981" stroke-width="2"/>
  <text x="60" y="396" fill="#6ee7b7" font-size="13.5" font-weight="700">HOME MINI PC — PROXMOX VE 9.1.1 (15,869 MiB DDR4 • LVM/ext4)</text>
  <text x="60" y="416" fill="#94a3b8" font-size="11">Host fencing (99-pve-fencing.conf) • ACME TLS • Exporters on Tailscale only • Zero inbound NAT (single physical host)</text>

  <rect x="60" y="434" width="352" height="244" rx="8" fill="#1e293b" stroke="#475569" stroke-width="1"/>
  <text x="76" y="459" fill="#f8fafc" font-size="13" font-weight="700">3-VM K3s Cluster (Flux CD v2 + SOPS)</text>
  <text x="76" y="484" fill="#cbd5e1" font-size="12">• cloudflared (2/2 HA) → Traefik (2/2 HA)</text>
  <text x="76" y="507" fill="#cbd5e1" font-size="12">• CNPG postgres-ha (2/2 • isolated app DBs)</text>
  <text x="76" y="530" fill="#cbd5e1" font-size="12">• worker-01: Homepage, Miniflux, Linkding, Ryot</text>
  <text x="76" y="553" fill="#cbd5e1" font-size="12">• worker-02: n8n, Paperless OCR, Kavita</text>
  <text x="76" y="576" fill="#cbd5e1" font-size="12">• kwatch + Flux notification-controller</text>
  <text x="76" y="601" fill="#7dd3fc" font-size="12">• Lean agents: prom-agent + fluent-bit</text>
  <text x="76" y="623" fill="#94a3b8" font-size="11">  + kube-state-metrics + node-exporter</text>
  <text x="76" y="654" fill="#6ee7b7" font-size="11">1 CP (3G) + 2 Workers (4.75G ea) • bpg/proxmox</text>

  <rect x="430" y="434" width="330" height="114" rx="8" fill="#1e293b" stroke="#475569" stroke-width="1"/>
  <text x="446" y="459" fill="#f8fafc" font-size="13" font-weight="700">Tier 1: 256 GB NVMe (ALL live PVCs)</text>
  <text x="446" y="484" fill="#cbd5e1" font-size="12">• Proxmox OS, 3 VM thin disks (20.6% pool)</text>
  <text x="446" y="507" fill="#cbd5e1" font-size="12">• CNPG, paperless, n8n, books, ryot, links</text>
  <text x="446" y="531" fill="#6ee7b7" font-size="11">SMART: 18% wear • 47°C • 0 media errors</text>

  <rect x="430" y="564" width="330" height="114" rx="8" fill="#1e293b" stroke="#f59e0b" stroke-width="1.5"/>
  <text x="446" y="589" fill="#fcd34d" font-size="13" font-weight="700">Tier 2: 1 TB SATA HDD (Cache Only)</text>
  <text x="446" y="614" fill="#cbd5e1" font-size="12">• vzdump cache (03:00 IST, zstd=1, keep 3)</text>
  <text x="446" y="637" fill="#cbd5e1" font-size="12">• Aging Toshiba HDD • zero live app data</text>
  <text x="446" y="661" fill="#fbbf24" font-size="11">SMART watch (&gt;56 pend / &gt;7 uncorr)</text>

  <!-- Right-gutter link labels -->
  <rect x="758" y="452" width="88" height="28" rx="6" fill="#0b1120" stroke="#38bdf8" stroke-opacity="0.6"/>
  <text x="802" y="464" text-anchor="middle" fill="#7dd3fc" font-size="9.5" font-weight="600">remote_write</text>
  <text x="802" y="475" text-anchor="middle" fill="#7dd3fc" font-size="9.5">+ Loki push</text>

  <rect x="760" y="592" width="84" height="28" rx="6" fill="#0b1120" stroke="#10b981" stroke-opacity="0.6"/>
  <text x="802" y="604" text-anchor="middle" fill="#6ee7b7" font-size="9.5" font-weight="600">WAL +</text>
  <text x="802" y="615" text-anchor="middle" fill="#6ee7b7" font-size="9.5">restic S3</text>
</svg>
"""


def build_traffic_flow_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 540" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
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

  <rect width="1200" height="540" rx="16" fill="url(#tf_bg)"/>
  <text x="40" y="46" fill="#f1f5f9" font-size="22" font-weight="700">Homelab-Ops — 4 Active Traffic &amp; Control Flows</text>
  <text x="40" y="68" fill="#94a3b8" font-size="12">Animated data-plane &amp; control-plane paths (dots pass behind boxes • measured 45–171ms TTFB from OCI Mumbai)</text>

  <!-- Paths & Animated Dots (BEHIND node boxes) -->
  <path id="f1" d="M 190 148 L 890 148" stroke="#38bdf8" stroke-width="2.2" stroke-opacity="0.55" fill="none"/>
  <circle r="5" fill="#38bdf8" filter="url(#dotGlow)"><animateMotion dur="3.4s" repeatCount="indefinite"><mpath href="#f1"/></animateMotion></circle>
  <circle r="5" fill="#7dd3fc" filter="url(#dotGlow)"><animateMotion dur="3.4s" begin="1.7s" repeatCount="indefinite"><mpath href="#f1"/></animateMotion></circle>

  <path id="f2" d="M 190 252 L 890 252" stroke="#818cf8" stroke-width="2.2" stroke-opacity="0.55" fill="none"/>
  <circle r="5" fill="#818cf8" filter="url(#dotGlow)"><animateMotion dur="3.8s" repeatCount="indefinite"><mpath href="#f2"/></animateMotion></circle>

  <path id="f3" d="M 220 356 L 890 356" stroke="#22d3ee" stroke-width="2.2" stroke-opacity="0.55" fill="none"/>
  <circle r="5" fill="#22d3ee" filter="url(#dotGlow)"><animateMotion dur="2.9s" repeatCount="indefinite"><mpath href="#f3"/></animateMotion></circle>
  <circle r="5" fill="#67e8f9" filter="url(#dotGlow)"><animateMotion dur="2.9s" begin="1.45s" repeatCount="indefinite"><mpath href="#f3"/></animateMotion></circle>

  <path id="f4" d="M 220 460 L 890 460" stroke="#10b981" stroke-width="2.2" stroke-opacity="0.55" fill="none"/>
  <circle r="5" fill="#10b981" filter="url(#dotGlow)"><animateMotion dur="4.1s" repeatCount="indefinite"><mpath href="#f4"/></animateMotion></circle>

  <!-- Opaque Node Boxes (ON TOP) -->
  <text x="40" y="114" fill="#7dd3fc" font-size="13" font-weight="700">1. PUBLIC HTTPS / ZERO-TRUST INGRESS (Zero Open Home Ports)</text>
  <rect x="40" y="128" width="150" height="40" rx="8" fill="#162032" stroke="#38bdf8"/><text x="115" y="153" text-anchor="middle" fill="#f1f5f9" font-size="12">User / Webhook</text>
  <rect x="290" y="128" width="230" height="40" rx="8" fill="#162032" stroke="#38bdf8"/><text x="405" y="153" text-anchor="middle" fill="#f1f5f9" font-size="12">Cloudflare Access SSO / Bypass</text>
  <rect x="590" y="128" width="210" height="40" rx="8" fill="#162032" stroke="#38bdf8"/><text x="695" y="153" text-anchor="middle" fill="#f1f5f9" font-size="12">cloudflared + Traefik (2/2 HA)</text>
  <rect x="890" y="128" width="260" height="40" rx="8" fill="#162032" stroke="#38bdf8"/><text x="1020" y="153" text-anchor="middle" fill="#f1f5f9" font-size="12">App Pod (hub, ocr, hooks, rss…)</text>

  <text x="40" y="218" fill="#a5b4fc" font-size="13" font-weight="700">2. DECLARATIVE GITOPS &amp; DUAL-KEY SOPS (age + GCP Cloud KMS)</text>
  <rect x="40" y="232" width="150" height="40" rx="8" fill="#162032" stroke="#818cf8"/><text x="115" y="257" text-anchor="middle" fill="#f1f5f9" font-size="12">PR (SOPS *.enc)</text>
  <rect x="290" y="232" width="230" height="40" rx="8" fill="#162032" stroke="#818cf8"/><text x="405" y="257" text-anchor="middle" fill="#f1f5f9" font-size="12">GitHub CI (validate + gitleaks)</text>
  <rect x="590" y="232" width="210" height="40" rx="8" fill="#162032" stroke="#818cf8"/><text x="695" y="257" text-anchor="middle" fill="#f1f5f9" font-size="12">Flux CD v2 (in-memory age)</text>
  <rect x="890" y="232" width="260" height="40" rx="8" fill="#162032" stroke="#818cf8"/><text x="1020" y="257" text-anchor="middle" fill="#f1f5f9" font-size="12">K3s + Cloudflare Pages (docs)</text>

  <text x="40" y="322" fill="#67e8f9" font-size="13" font-weight="700">3. OFF-CLUSTER TELEMETRY, LOGS &amp; ALERTING (Tailscale → OCI Mumbai)</text>
  <rect x="40" y="336" width="180" height="40" rx="8" fill="#162032" stroke="#22d3ee"/><text x="130" y="361" text-anchor="middle" fill="#f1f5f9" font-size="12">PVE Exporters + K3s Agents</text>
  <rect x="290" y="336" width="230" height="40" rx="8" fill="#162032" stroke="#22d3ee"/><text x="405" y="361" text-anchor="middle" fill="#f1f5f9" font-size="12">Tailscale WireGuard Mesh</text>
  <rect x="590" y="336" width="210" height="40" rx="8" fill="#162032" stroke="#22d3ee"/><text x="695" y="361" text-anchor="middle" fill="#f1f5f9" font-size="12">OCI Prom + Loki + Alertmanager</text>
  <rect x="890" y="336" width="260" height="40" rx="8" fill="#162032" stroke="#22d3ee"/><text x="1020" y="361" text-anchor="middle" fill="#f1f5f9" font-size="12">Grafana + Discord (3 channels)</text>

  <text x="40" y="426" fill="#6ee7b7" font-size="13" font-weight="700">4. 3-2-1 OFFSITE BACKUPS &amp; CNPG PITR (Measured Drills: 130s DB / 21s Files)</text>
  <rect x="40" y="440" width="180" height="40" rx="8" fill="#162032" stroke="#10b981"/><text x="130" y="465" text-anchor="middle" fill="#f1f5f9" font-size="12">CNPG WAL + Files / /etc</text>
  <rect x="290" y="440" width="230" height="40" rx="8" fill="#162032" stroke="#10b981"/><text x="405" y="465" text-anchor="middle" fill="#f1f5f9" font-size="12">Barman + restic (04:00–04:20 IST)</text>
  <rect x="590" y="440" width="210" height="40" rx="8" fill="#162032" stroke="#10b981"/><text x="695" y="465" text-anchor="middle" fill="#f1f5f9" font-size="12">OCI S3 (Versioned, &lt;20 GB)</text>
  <rect x="890" y="440" width="260" height="40" rx="8" fill="#162032" stroke="#10b981"/><text x="1020" y="465" text-anchor="middle" fill="#f1f5f9" font-size="12">DR Drills (Parity + SHA-256)</text>

  <text x="40" y="514" fill="#64748b" font-size="11">Generated by docs/diagrams/build_diagrams.py — zero external assets, safe for GitHub README &amp; Cloudflare Pages.</text>
</svg>
"""


def build_k3s_3vm_topology_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 660" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("k3_")}
  <rect width="1200" height="660" rx="16" fill="url(#k3_bg)"/>
  <text x="40" y="46" fill="#f1f5f9" font-size="22" font-weight="700">Proxmox VE 9 — 3-VM K3s Topology, Memory Fencing &amp; Storage</text>
  <text x="40" y="68" fill="#94a3b8" font-size="12">Single Intel Core i5 Mini PC (4C/8T • 15,869 MiB usable DDR4) • Legacy VM 500 retired • All live PVCs on healthy NVMe</text>

  <!-- Outer Host Box -->
  <rect x="40" y="96" width="1120" height="534" rx="14" fill="#0f172a" stroke="#475569" stroke-width="2"/>
  <text x="64" y="124" fill="#cbd5e1" font-size="13" font-weight="700">HOST: pve (Proxmox VE 9.1.1 • Kernel 6.17.2 • LVM/ext4 • ACME TLS pve.vijaysingh.cloud)</text>
  <text x="64" y="143" fill="#94a3b8" font-size="11">99-pve-fencing.conf (swappiness=10, dirty_ratio=10, overcommit=0) • unattended-upgrades • Tailscale-only exporters (:9100 / :9633 / :9221)</text>

  <!-- RAM Budget Bar (15,869 MiB total) -->
  <text x="64" y="176" fill="#94a3b8" font-size="11.5" font-weight="600">RAM ALLOCATION — 15,869 MiB USABLE (12,800 MiB VMs • 3,069 MiB Proxmox host + QEMU overhead)</text>
  <rect x="64" y="186" width="1072" height="28" rx="6" fill="#1e293b"/>
  <rect x="64" y="186" width="208" height="28" rx="6" fill="#6366f1"/>
  <rect x="272" y="186" width="328" height="28" fill="#0284c7"/>
  <rect x="600" y="186" width="328" height="28" fill="#0ea5e9"/>
  <rect x="928" y="186" width="208" height="28" rx="6" fill="#334155"/>
  <text x="168" y="205" text-anchor="middle" fill="#ffffff" font-size="11" font-weight="600">control-01 · 3,072 MiB</text>
  <text x="436" y="205" text-anchor="middle" fill="#ffffff" font-size="11" font-weight="600">worker-01 · 4,864 MiB</text>
  <text x="764" y="205" text-anchor="middle" fill="#ffffff" font-size="11" font-weight="600">worker-02 · 4,864 MiB</text>
  <text x="1032" y="205" text-anchor="middle" fill="#cbd5e1" font-size="11" font-weight="600">PVE + QEMU · ~3.0 GiB</text>

  <!-- Connector lines (BEHIND VM boxes) -->
  <path d="M 380 345 L 418 345" stroke="#38bdf8" stroke-width="2" stroke-dasharray="4,3" fill="none" marker-end="url(#k3_arrowSky)"/>
  <path d="M 754 345 L 792 345" stroke="#10b981" stroke-width="2" stroke-dasharray="4,3" fill="none" marker-start="url(#k3_arrowEmerald)" marker-end="url(#k3_arrowEmerald)"/>
  <path d="M 222 456 L 222 496" stroke="#818cf8" stroke-width="2" fill="none" marker-end="url(#k3_arrowIndigo)"/>
  <path d="M 586 456 L 586 496" stroke="#38bdf8" stroke-width="2" fill="none" marker-end="url(#k3_arrowSky)"/>
  <path d="M 964 456 L 964 496" stroke="#38bdf8" stroke-width="2" fill="none" marker-end="url(#k3_arrowSky)"/>

  <!-- VM 501: Control Plane -->
  <rect x="64" y="238" width="316" height="218" rx="10" fill="#162032" stroke="#818cf8" stroke-width="1.8"/>
  <text x="82" y="264" fill="#a5b4fc" font-size="13.5" font-weight="700">k3s-control-01 (VM 501)</text>
  <text x="82" y="283" fill="#94a3b8" font-size="11">2 vCPU • 3,072 MiB • 20 GB thin NVMe</text>
  <rect x="82" y="296" width="280" height="24" rx="5" fill="#1e293b"/>
  <text x="94" y="312" fill="#e2e8f0" font-size="11">K3s v1.33.6 · Embedded SQLite (no etcd)</text>
  <rect x="82" y="328" width="280" height="24" rx="5" fill="#1e293b"/>
  <text x="94" y="344" fill="#e2e8f0" font-size="11">Taint: CriticalAddonsOnly=true:NoSchedule</text>
  <rect x="82" y="360" width="280" height="24" rx="5" fill="#1e293b"/>
  <text x="94" y="376" fill="#e2e8f0" font-size="11">Flux CD v2 • CoreDNS • metrics-server</text>
  <rect x="82" y="392" width="280" height="24" rx="5" fill="#1e293b"/>
  <text x="94" y="408" fill="#cbd5e1" font-size="11">eviction-hard=memory.available&lt;250Mi</text>
  <text x="82" y="438" fill="#a5b4fc" font-size="10.5">restic 04:20 IST: atomic sqlite3 .backup + TLS</text>

  <!-- VM 502: Worker 01 -->
  <rect x="418" y="238" width="336" height="218" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/>
  <text x="436" y="264" fill="#7dd3fc" font-size="13.5" font-weight="700">k3s-worker-01 (VM 502)</text>
  <text x="436" y="283" fill="#94a3b8" font-size="11">2 vCPU • 4,864 MiB • 30 GB thin NVMe</text>
  <rect x="436" y="296" width="300" height="24" rx="5" fill="#0c2d48"/>
  <text x="448" y="312" fill="#bae6fd" font-size="11">HA: cloudflared #1 • Traefik #1 (anti-affinity)</text>
  <rect x="436" y="328" width="300" height="24" rx="5" fill="#062c22"/>
  <text x="448" y="344" fill="#6ee7b7" font-size="11">DB: CNPG postgres-ha peer (NVMe local-path)</text>
  <rect x="436" y="360" width="300" height="24" rx="5" fill="#1e293b"/>
  <text x="448" y="376" fill="#e2e8f0" font-size="11">Apps: Homepage, Miniflux, Linkding, Ryot</text>
  <rect x="436" y="392" width="300" height="24" rx="5" fill="#1e293b"/>
  <text x="448" y="408" fill="#cbd5e1" font-size="11">Agents: prom-agent • fluent-bit • kwatch</text>
  <text x="436" y="438" fill="#7dd3fc" font-size="10.5">restic 04:15 IST: ryot/linkding + /etc/rancher/k3s</text>

  <!-- VM 503: Worker 02 -->
  <rect x="792" y="238" width="344" height="218" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/>
  <text x="810" y="264" fill="#7dd3fc" font-size="13.5" font-weight="700">k3s-worker-02 (VM 503)</text>
  <text x="810" y="283" fill="#94a3b8" font-size="11">2 vCPU • 4,864 MiB • 30 GB thin NVMe</text>
  <rect x="810" y="296" width="308" height="24" rx="5" fill="#0c2d48"/>
  <text x="822" y="312" fill="#bae6fd" font-size="11">HA: cloudflared #2 • Traefik #2 (anti-affinity)</text>
  <rect x="810" y="328" width="308" height="24" rx="5" fill="#062c22"/>
  <text x="822" y="344" fill="#6ee7b7" font-size="11">DB: CNPG postgres-ha peer (NVMe local-path)</text>
  <rect x="810" y="360" width="308" height="24" rx="5" fill="#1e293b"/>
  <text x="822" y="376" fill="#e2e8f0" font-size="11">Apps: n8n, Paperless OCR + Redis, Kavita</text>
  <rect x="810" y="392" width="308" height="24" rx="5" fill="#1e293b"/>
  <text x="822" y="408" fill="#cbd5e1" font-size="11">Agents: fluent-bit • node-exporter (DS)</text>
  <text x="810" y="438" fill="#7dd3fc" font-size="10.5">restic 04:10 IST: paperless/n8n/kavita + k3s cfg</text>

  <!-- Pill on CNPG replication line -->
  <rect x="752" y="330" width="42" height="16" rx="4" fill="#0b1120"/>
  <text x="773" y="341" text-anchor="middle" fill="#6ee7b7" font-size="8.5" font-weight="600">WAL</text>

  <!-- Bottom Storage Row -->
  <rect x="64" y="496" width="690" height="110" rx="10" fill="#062c22" stroke="#10b981" stroke-width="1.8"/>
  <text x="84" y="523" fill="#6ee7b7" font-size="13.5" font-weight="700">TIER 1 — 256 GB M.2 NVMe SSD (/dev/nvme0n1 • local-lvm thin pool)</text>
  <text x="84" y="547" fill="#d1fae5" font-size="12">• Proxmox root OS + 3 VM disks (20G + 30G + 30G thin, discard=on, ~20.55% used, ~112 GB free)</text>
  <text x="84" y="570" fill="#d1fae5" font-size="12">• ALL live Kubernetes PVCs use local-path on healthy NVMe (no live data on SATA HDD)</text>
  <text x="84" y="593" fill="#6ee7b7" font-size="11">SMART: 18% wear • 47°C • 0 media errors — Note: single host (no Rook-Ceph/Longhorn without 3 physical nodes)</text>

  <rect x="776" y="496" width="360" height="110" rx="10" fill="#1e293b" stroke="#f59e0b" stroke-width="1.8"/>
  <text x="796" y="523" fill="#fcd34d" font-size="13.5" font-weight="700">TIER 2 — 1 TB SATA HDD (Cache Only)</text>
  <text x="796" y="547" fill="#e2e8f0" font-size="12">• /mnt/hdd/dump: vzdump zstd:1 (03:00 IST)</text>
  <text x="796" y="570" fill="#e2e8f0" font-size="12">• keep-last=3 • regenerable local cache only</text>
  <text x="796" y="593" fill="#fbbf24" font-size="11">Toshiba MQ01ABD100: 56 pend / 7 uncorr watch</text>
</svg>
"""


def build_gitops_sops_pipeline_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 560" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("go_")}
  <rect width="1200" height="560" rx="16" fill="url(#go_bg)"/>
  <text x="40" y="46" fill="#f1f5f9" font-size="22" font-weight="700">GitOps Delivery, CI Gates &amp; Dual-Key SOPS Pipeline</text>
  <text x="40" y="68" fill="#94a3b8" font-size="12">Pull-based Flux CD v2 • SHA-pinned node24 GitHub Actions • protect-main Ruleset • age + GCP Cloud KMS recovery</text>

  <!-- Main horizontal pipeline connectors (BEHIND boxes) -->
  <path d="M 228 196 L 268 196" stroke="#818cf8" stroke-width="2.4" fill="none" marker-end="url(#go_arrowIndigo)"/>
  <path d="M 556 196 L 596 196" stroke="#38bdf8" stroke-width="2.4" fill="none" marker-end="url(#go_arrowSky)"/>
  <path d="M 884 196 L 924 196" stroke="#10b981" stroke-width="2.4" fill="none" marker-end="url(#go_arrowEmerald)"/>

  <!-- Secondary branches downward -->
  <path d="M 740 282 L 740 342" stroke="#38bdf8" stroke-width="2" fill="none" marker-end="url(#go_arrowSky)"/>
  <path d="M 1038 282 L 1038 342" stroke="#10b981" stroke-width="2" fill="none" marker-end="url(#go_arrowEmerald)"/>
  <path d="M 134 342 L 134 282" stroke="#f59e0b" stroke-width="2" stroke-dasharray="5,4" fill="none" marker-end="url(#go_arrowAmber)"/>
  <path d="M 412 342 L 412 282" stroke="#818cf8" stroke-width="2" stroke-dasharray="5,4" fill="none" marker-end="url(#go_arrowIndigo)"/>

  <!-- Stage 1: PR -->
  <rect x="40" y="110" width="188" height="172" rx="10" fill="#162032" stroke="#818cf8" stroke-width="1.8"/>
  <text x="58" y="138" fill="#a5b4fc" font-size="12.5" font-weight="700">1. PULL REQUEST</text>
  <text x="58" y="164" fill="#e2e8f0" font-size="11.5">• Feature branch</text>
  <text x="58" y="186" fill="#e2e8f0" font-size="11.5">• .githooks/pre-commit</text>
  <text x="58" y="208" fill="#e2e8f0" font-size="11.5">• *.enc.yaml encrypted</text>
  <text x="58" y="230" fill="#e2e8f0" font-size="11.5">• Digest-pinned images</text>
  <text x="58" y="260" fill="#94a3b8" font-size="10.5">No direct push to main</text>

  <!-- Stage 2: Ruleset CI -->
  <rect x="268" y="110" width="288" height="172" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/>
  <text x="286" y="138" fill="#7dd3fc" font-size="12.5" font-weight="700">2. protect-main RULESET (CI)</text>
  <text x="286" y="164" fill="#e2e8f0" font-size="11.5">• Gitleaks v3.0.0 secret scan</text>
  <text x="286" y="186" fill="#e2e8f0" font-size="11.5">• Kustomize + kubeconform</text>
  <text x="286" y="208" fill="#e2e8f0" font-size="11.5">• terraform fmt/validate + promtool</text>
  <text x="286" y="230" fill="#e2e8f0" font-size="11.5">• yamllint + auto-docs --check</text>
  <text x="286" y="260" fill="#7dd3fc" font-size="10.5">All 6 GitHub Actions SHA-pinned (node24)</text>

  <!-- Stage 3: main -->
  <rect x="596" y="110" width="288" height="172" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/>
  <text x="614" y="138" fill="#7dd3fc" font-size="12.5" font-weight="700">3. MERGE → origin/main</text>
  <text x="614" y="164" fill="#e2e8f0" font-size="11.5">• GitRepository poll: 1m</text>
  <text x="614" y="186" fill="#e2e8f0" font-size="11.5">• Kustomization apply: 10m</text>
  <text x="614" y="208" fill="#e2e8f0" font-size="11.5">• Public HTTPS clone (no SSH key)</text>
  <text x="614" y="230" fill="#e2e8f0" font-size="11.5">• Nightly WIF Terraform drift CI</text>
  <text x="614" y="260" fill="#94a3b8" font-size="10.5">Rollback: git revert + push</text>

  <!-- Stage 4: Flux -->
  <rect x="924" y="110" width="236" height="172" rx="10" fill="#062c22" stroke="#10b981" stroke-width="1.8"/>
  <text x="942" y="138" fill="#6ee7b7" font-size="12.5" font-weight="700">4. FLUX CD v2 ORDER</text>
  <text x="942" y="166" fill="#d1fae5" font-size="12" font-weight="600">flux-system</text>
  <text x="942" y="188" fill="#d1fae5" font-size="12" font-weight="600">  ↳ platform (CNPG, CF, Traefik)</text>
  <text x="942" y="210" fill="#d1fae5" font-size="12" font-weight="600">      ↳ apps (7 workloads)</text>
  <text x="942" y="236" fill="#6ee7b7" font-size="11">prune: true • wait healthChecks</text>
  <text x="942" y="260" fill="#94a3b8" font-size="10.5">Discord alerts via #ops-info</text>

  <!-- Bottom Row: Renovate, Dual-Key SOPS, Cloudflare Pages, Drift -->
  <rect x="40" y="342" width="248" height="156" rx="10" fill="#1e293b" stroke="#f59e0b" stroke-width="1.6"/>
  <text x="58" y="370" fill="#fcd34d" font-size="12.5" font-weight="700">RENOVATE GUARDRAILS</text>
  <text x="58" y="396" fill="#e2e8f0" font-size="11.5">• 3-day release quarantine</text>
  <text x="58" y="418" fill="#e2e8f0" font-size="11.5">• Weekly patch batch PRs</text>
  <text x="58" y="440" fill="#e2e8f0" font-size="11.5">• Minor PRs isolated for review</text>
  <text x="58" y="462" fill="#e2e8f0" font-size="11.5">• Postgres / CNPG major frozen</text>
  <text x="58" y="484" fill="#fbbf24" font-size="10.5">Tracks Docker, Helm, Actions, TF</text>

  <rect x="312" y="342" width="286" height="156" rx="10" fill="#1e293b" stroke="#818cf8" stroke-width="1.6"/>
  <text x="330" y="370" fill="#a5b4fc" font-size="12.5" font-weight="700">DUAL-KEY SOPS (8 / 8 FILES)</text>
  <text x="330" y="396" fill="#e2e8f0" font-size="11.5">• Key 1: age (in-cluster Flux RAM)</text>
  <text x="330" y="418" fill="#e2e8f0" font-size="11.5">  No cloud call needed at runtime</text>
  <text x="330" y="440" fill="#e2e8f0" font-size="11.5">• Key 2: GCP Cloud KMS (us-east1)</text>
  <text x="330" y="462" fill="#e2e8f0" font-size="11.5">  Tested w/ SOPS_AGE_KEY_FILE=/dev/null</text>
  <text x="330" y="484" fill="#a5b4fc" font-size="10.5">Encrypted data/stringData only (~$0.06/mo)</text>

  <rect x="622" y="342" width="256" height="156" rx="10" fill="#1e293b" stroke="#38bdf8" stroke-width="1.6"/>
  <text x="640" y="370" fill="#7dd3fc" font-size="12.5" font-weight="700">CLOUDFLARE PAGES (DOCS)</text>
  <text x="640" y="396" fill="#e2e8f0" font-size="11.5">• docs-pages.yml on push to main</text>
  <text x="640" y="418" fill="#e2e8f0" font-size="11.5">• Builds MkDocs Material static site</text>
  <text x="640" y="440" fill="#e2e8f0" font-size="11.5">• No KUBECONFIG in GitHub CI</text>
  <text x="640" y="462" fill="#e2e8f0" font-size="11.5">• Stays up if home lab goes down</text>
  <text x="640" y="484" fill="#7dd3fc" font-size="10.5">docs.vijaysingh.cloud</text>

  <rect x="902" y="342" width="258" height="156" rx="10" fill="#1e293b" stroke="#10b981" stroke-width="1.6"/>
  <text x="920" y="370" fill="#6ee7b7" font-size="12.5" font-weight="700">LIVE CLUSTER ENFORCEMENT</text>
  <text x="920" y="396" fill="#e2e8f0" font-size="11.5">• Manual kubectl drift reverted</text>
  <text x="920" y="418" fill="#e2e8f0" font-size="11.5">• Suspend parent + child before</text>
  <text x="920" y="440" fill="#e2e8f0" font-size="11.5">  any emergency live patch</text>
  <text x="920" y="462" fill="#e2e8f0" font-size="11.5">• kwatch posts pod crash logs</text>
  <text x="920" y="484" fill="#6ee7b7" font-size="10.5">flux-system / platform / apps: Ready</text>

  <text x="40" y="532" fill="#64748b" font-size="11">Generated by docs/diagrams/build_diagrams.py — zero secrets or private keys stored in Git.</text>
</svg>
"""


def build_oci_observability_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 600" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("ob_")}
  <rect width="1240" height="600" rx="16" fill="url(#ob_bg)"/>
  <text x="40" y="46" fill="#f1f5f9" font-size="22" font-weight="700">Off-Cluster Observability, Alerting &amp; Public Data Diode</text>
  <text x="40" y="68" fill="#94a3b8" font-size="12">Observer/observed separation: Prometheus, Loki, Alertmanager, Grafana &amp; Glance run on OCI Mumbai (survive home outages)</text>

  <!-- Connector Paths (BEHIND boxes) -->
  <path d="M 300 218 L 414 218" stroke="#38bdf8" stroke-width="2.2" fill="none" marker-end="url(#ob_arrowSky)"/>
  <path d="M 300 412 L 414 412" stroke="#22d3ee" stroke-width="2.2" fill="none" marker-end="url(#ob_arrowSky)"/>
  <path d="M 792 222 L 870 222" stroke="#f59e0b" stroke-width="2.2" fill="none" marker-end="url(#ob_arrowAmber)"/>
  <path d="M 792 344 L 870 344" stroke="#38bdf8" stroke-width="2.2" fill="none" marker-end="url(#ob_arrowSky)"/>
  <path d="M 792 466 L 870 466" stroke="#10b981" stroke-width="2.2" fill="none" marker-end="url(#ob_arrowEmerald)"/>

  <!-- Home Collectors Column -->
  <rect x="40" y="110" width="260" height="214" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/>
  <text x="58" y="138" fill="#7dd3fc" font-size="13" font-weight="700">PROXMOX HOST EXPORTERS</text>
  <text x="58" y="160" fill="#94a3b8" font-size="11">Bound strictly to Tailscale IP</text>
  <rect x="58" y="176" width="224" height="32" rx="6" fill="#1e293b"/><text x="72" y="196" fill="#e2e8f0" font-size="11.5">node_exporter (:9100)</text>
  <rect x="58" y="218" width="224" height="32" rx="6" fill="#1e293b"/><text x="72" y="238" fill="#e2e8f0" font-size="11.5">smartctl_exporter (:9633)</text>
  <rect x="58" y="260" width="224" height="32" rx="6" fill="#1e293b"/><text x="72" y="280" fill="#e2e8f0" font-size="11.5">pve-exporter (:9221, read-only)</text>

  <rect x="40" y="346" width="260" height="196" rx="10" fill="#162032" stroke="#22d3ee" stroke-width="1.8"/>
  <text x="58" y="374" fill="#67e8f9" font-size="13" font-weight="700">K3S LEAN AGENTS</text>
  <text x="58" y="396" fill="#94a3b8" font-size="11">Frees ~1.5 GiB RAM on Mini PC</text>
  <rect x="58" y="412" width="224" height="30" rx="6" fill="#1e293b"/><text x="72" y="431" fill="#e2e8f0" font-size="11.5">Prometheus Agent (remote_write)</text>
  <rect x="58" y="450" width="224" height="30" rx="6" fill="#1e293b"/><text x="72" y="469" fill="#e2e8f0" font-size="11.5">kube-state-metrics + node-exp</text>
  <rect x="58" y="488" width="224" height="30" rx="6" fill="#1e293b"/><text x="72" y="507" fill="#e2e8f0" font-size="11.5">Fluent Bit (drops /healthz noise)</text>

  <!-- Tailscale pill labels -->
  <rect x="314" y="206" width="84" height="24" rx="10" fill="#0b1120" stroke="#38bdf8" stroke-opacity="0.6"/>
  <text x="356" y="222" text-anchor="middle" fill="#7dd3fc" font-size="10">Scrape</text>
  <rect x="314" y="400" width="84" height="24" rx="10" fill="#0b1120" stroke="#22d3ee" stroke-opacity="0.6"/>
  <text x="356" y="416" text-anchor="middle" fill="#67e8f9" font-size="10">Push / WAL</text>
  <text x="356" y="316" text-anchor="middle" fill="#94a3b8" font-size="10">Tailscale WireGuard</text>

  <!-- Center OCI Core A1 Box -->
  <rect x="414" y="110" width="378" height="432" rx="12" fill="#0f172a" stroke="#10b981" stroke-width="2"/>
  <text x="434" y="138" fill="#6ee7b7" font-size="13.5" font-weight="700">oci-core-a1 (OCI Mumbai • 2 OCPU / 12 GB)</text>
  <text x="434" y="157" fill="#94a3b8" font-size="11">Decoupled 50 GB ext4 oci-data-obs • Ports bound to Tailscale / loopback</text>

  <rect x="434" y="176" width="338" height="90" rx="8" fill="#162032" stroke="#38bdf8" stroke-width="1"/>
  <text x="452" y="201" fill="#bae6fd" font-size="12.5" font-weight="700">Alertmanager v0.28.1 (14 PromQL rules)</text>
  <text x="452" y="223" fill="#cbd5e1" font-size="11">HomelabMetricsMissing • K3sRemoteWriteMissing</text>
  <text x="452" y="242" fill="#cbd5e1" font-size="11">CnpgContinuousArchivingFailing • SMART baseline</text>

  <rect x="434" y="282" width="338" height="106" rx="8" fill="#162032" stroke="#38bdf8" stroke-width="1"/>
  <text x="452" y="307" fill="#bae6fd" font-size="12.5" font-weight="700">Prometheus v3.2.1 + Loki 3.4.2 + Grafana 11.5.2</text>
  <text x="452" y="329" fill="#cbd5e1" font-size="11">• Prom TSDB: 30d retention (5/5 targets scraped)</text>
  <text x="452" y="348" fill="#cbd5e1" font-size="11">• Loki TSDB: 14d logs (SilentNodeLogs &gt; 30m)</text>
  <text x="452" y="367" fill="#cbd5e1" font-size="11">• Grafana: telemetry.vijaysingh.cloud (SSO gated)</text>

  <rect x="434" y="404" width="338" height="118" rx="8" fill="#062c22" stroke="#10b981" stroke-width="1"/>
  <text x="452" y="429" fill="#6ee7b7" font-size="12.5" font-weight="700">Data Diode (60s timer) → Glance v0.8.8</text>
  <text x="452" y="451" fill="#d1fae5" font-size="11">• Strict field allow-list + deny-regex sanitizer</text>
  <text x="452" y="470" fill="#d1fae5" font-size="11">• Atomic write into dir mount ./assets:/app/assets</text>
  <text x="452" y="489" fill="#d1fae5" font-size="11">• Guarded epoch=0 backup age • 6h sparklines</text>
  <text x="452" y="508" fill="#6ee7b7" font-size="10.5">Public read-only: platform.vijaysingh.cloud</text>

  <!-- Right Outputs Column -->
  <rect x="870" y="146" width="330" height="130" rx="10" fill="#162032" stroke="#f59e0b" stroke-width="1.8"/>
  <text x="888" y="174" fill="#fcd34d" font-size="13" font-weight="700">DISCORD (3 SEVERITY CHANNELS)</text>
  <text x="888" y="199" fill="#fecaca" font-size="11.5">• #alerts-critical (outages, WAL fail)</text>
  <text x="888" y="222" fill="#fde68a" font-size="11.5">• #alerts-warning (temp, disk, GCP bill)</text>
  <text x="888" y="245" fill="#bae6fd" font-size="11.5">• #ops-info (Flux sync, kwatch, drift)</text>

  <rect x="870" y="294" width="330" height="112" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/>
  <text x="888" y="322" fill="#7dd3fc" font-size="13" font-weight="700">OUT-OF-BAND SELF-CHECKS</text>
  <text x="888" y="346" fill="#e2e8f0" font-size="11.5">• Watchdog push every 2m → Uptime Kuma</text>
  <text x="888" y="368" fill="#e2e8f0" font-size="11.5">• oci-witness synthetic probes</text>
  <text x="888" y="390" fill="#e2e8f0" font-size="11.5">• OCI Cloud Monitoring Alarms (CPU/RAM)</text>

  <rect x="870" y="424" width="330" height="112" rx="10" fill="#162032" stroke="#10b981" stroke-width="1.8"/>
  <text x="888" y="452" fill="#6ee7b7" font-size="13" font-weight="700">PUBLIC STATUS &amp; SHOWCASE</text>
  <text x="888" y="476" fill="#e2e8f0" font-size="11.5">• platform.vijaysingh.cloud (Glance)</text>
  <text x="888" y="498" fill="#e2e8f0" font-size="11.5">• status.vijaysingh.cloud (Uptime Kuma)</text>
  <text x="888" y="520" fill="#94a3b8" font-size="10.5">No cookies • no trackers • HSTS + CSP</text>

  <text x="40" y="572" fill="#64748b" font-size="11">Generated by docs/diagrams/build_diagrams.py — OCI internal ports (:9090, :9093, :3100) are blocked from the public internet.</text>
</svg>
"""


def build_backup_dr_flow_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 580" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("dr_")}
  <rect width="1200" height="580" rx="16" fill="url(#dr_bg)"/>
  <text x="40" y="46" fill="#f1f5f9" font-size="22" font-weight="700">3-2-1 Backup Schedule (IST), CNPG PITR &amp; Offsite DR Drills</text>
  <text x="40" y="68" fill="#94a3b8" font-size="12">All OCI Object Storage kept &lt;20 GB Always-Free cap • Full vzdump VM images stay strictly local (never uploaded to OCI)</text>

  <!-- Connector Paths (BEHIND boxes) -->
  <path d="M 332 162 L 420 162" stroke="#f59e0b" stroke-width="2.2" fill="none" marker-end="url(#dr_arrowAmber)"/>
  <path d="M 332 282 L 420 282" stroke="#10b981" stroke-width="2.2" fill="none" marker-end="url(#dr_arrowEmerald)"/>
  <path d="M 332 406 L 420 406" stroke="#38bdf8" stroke-width="2.2" fill="none" marker-end="url(#dr_arrowSky)"/>
  <path d="M 792 282 L 870 282" stroke="#10b981" stroke-width="2.2" fill="none" marker-end="url(#dr_arrowEmerald)"/>
  <path d="M 792 406 L 870 406" stroke="#38bdf8" stroke-width="2.2" fill="none" marker-end="url(#dr_arrowSky)"/>

  <!-- Column 1: Sources & IST Schedule -->
  <rect x="40" y="106" width="292" height="106" rx="10" fill="#162032" stroke="#f59e0b" stroke-width="1.6"/>
  <text x="58" y="133" fill="#fcd34d" font-size="12.5" font-weight="700">03:00 IST · PROXMOX vzdump</text>
  <text x="58" y="157" fill="#e2e8f0" font-size="11.5">• VMs 501, 502, 503 snapshots</text>
  <text x="58" y="179" fill="#e2e8f0" font-size="11.5">• zstd --threads=1 • keep-last=3</text>
  <text x="58" y="200" fill="#fbbf24" font-size="10.5">Protects host RAM while compressing</text>

  <rect x="40" y="228" width="292" height="108" rx="10" fill="#162032" stroke="#10b981" stroke-width="1.6"/>
  <text x="58" y="255" fill="#6ee7b7" font-size="12.5" font-weight="700">CONT. + 03:00 IST · CNPG PITR</text>
  <text x="58" y="279" fill="#e2e8f0" font-size="11.5">• serverName: postgres-ha-v2</text>
  <text x="58" y="301" fill="#e2e8f0" font-size="11.5">• Dedicated DBs: n8n, paperless,</text>
  <text x="58" y="321" fill="#e2e8f0" font-size="11.5">  miniflux, ryot (isolated roles)</text>

  <rect x="40" y="352" width="292" height="134" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="1.6"/>
  <text x="58" y="379" fill="#7dd3fc" font-size="12.5" font-weight="700">04:00–04:20 IST · RESTIC (AES-256)</text>
  <text x="58" y="403" fill="#e2e8f0" font-size="11.5">• 04:00 pve (/etc/pve, sysctl, jobs)</text>
  <text x="58" y="424" fill="#e2e8f0" font-size="11.5">• 04:10 worker-02 (paperless/n8n/kavita)</text>
  <text x="58" y="445" fill="#e2e8f0" font-size="11.5">• 04:15 worker-01 (ryot/linkding + k3s)</text>
  <text x="58" y="466" fill="#e2e8f0" font-size="11.5">• 04:20 control-01 (sqlite3 .backup + TLS)</text>

  <!-- Column 2: Destinations -->
  <rect x="420" y="106" width="372" height="106" rx="10" fill="#1e293b" stroke="#f59e0b" stroke-width="1.6"/>
  <text x="438" y="133" fill="#fcd34d" font-size="12.5" font-weight="700">LOCAL CACHE: /mnt/hdd/dump (SATA HDD)</text>
  <text x="438" y="157" fill="#e2e8f0" font-size="11.5">• Fast local VM restore if NVMe VM disk corrupts</text>
  <text x="438" y="179" fill="#e2e8f0" font-size="11.5">• Regenerable only — zero unique app data</text>
  <text x="438" y="200" fill="#fbbf24" font-size="10.5">Toshiba HDD baseline SMART alerts active</text>

  <rect x="420" y="228" width="372" height="108" rx="10" fill="#062c22" stroke="#10b981" stroke-width="1.8"/>
  <text x="438" y="255" fill="#6ee7b7" font-size="12.5" font-weight="700">OCI: homelab-cnpg-immutable (S3)</text>
  <text x="438" y="279" fill="#d1fae5" font-size="11.5">• Versioned bucket + 14-day lifecycle rule</text>
  <text x="438" y="301" fill="#d1fae5" font-size="11.5">• Prefix postgres-ha-v2/ isolates from old VM 500</text>
  <text x="438" y="322" fill="#6ee7b7" font-size="10.5">Alerts: CnpgContinuousArchivingFailing &amp; BackupStale</text>

  <rect x="420" y="352" width="372" height="134" rx="10" fill="#0c2d48" stroke="#38bdf8" stroke-width="1.8"/>
  <text x="438" y="379" fill="#bae6fd" font-size="12.5" font-weight="700">OCI: homelab-backups (S3, restic)</text>
  <text x="438" y="403" fill="#e2e8f0" font-size="11.5">• Client-side AES-256 encryption before upload</text>
  <text x="438" y="425" fill="#e2e8f0" font-size="11.5">• Policy: --keep-daily 7 --keep-weekly 4 --prune</text>
  <text x="438" y="447" fill="#e2e8f0" font-size="11.5">• Offline password kept outside Git</text>
  <text x="438" y="470" fill="#7dd3fc" font-size="10.5">All 4 staggered node jobs exit 0</text>

  <!-- Column 3: Verified Drills -->
  <rect x="870" y="228" width="290" height="108" rx="10" fill="#162032" stroke="#10b981" stroke-width="1.8"/>
  <text x="888" y="255" fill="#6ee7b7" font-size="12.5" font-weight="700">CNPG DR DRILL: 130s</text>
  <text x="888" y="279" fill="#e2e8f0" font-size="11.5">• scripts/dr-drill-cnpg.sh</text>
  <text x="888" y="301" fill="#e2e8f0" font-size="11.5">• Isolated dr-drill-cnpg restore</text>
  <text x="888" y="322" fill="#6ee7b7" font-size="10.5">postgres-ha-v2-verified (WAL 72→73)</text>

  <rect x="870" y="352" width="290" height="134" rx="10" fill="#162032" stroke="#38bdf8" stroke-width="1.8"/>
  <text x="888" y="379" fill="#7dd3fc" font-size="12.5" font-weight="700">RESTIC DR DRILL: 21s</text>
  <text x="888" y="403" fill="#e2e8f0" font-size="11.5">• scripts/dr-drill-restic.sh</text>
  <text x="888" y="425" fill="#e2e8f0" font-size="11.5">• check --read-data-subset=5%</text>
  <text x="888" y="447" fill="#e2e8f0" font-size="11.5">• Sample restore + SHA-256 parity</text>
  <text x="888" y="470" fill="#7dd3fc" font-size="10.5">Auto-cleans /var/tmp/dr-drill</text>

  <!-- Bottom State & Cold Archive Strip -->
  <rect x="40" y="506" width="1120" height="44" rx="8" fill="#1e293b" stroke="#475569" stroke-width="1"/>
  <text x="64" y="533" fill="#cbd5e1" font-size="11.5"><tspan fill="#a5b4fc" font-weight="700">State &amp; Cold Archives:</tspan>  OCI <tspan fill="#e2e8f0">homelab-terraform-state</tspan> (on-prem/oci)  •  GCP GCS <tspan fill="#e2e8f0">homelab-vijay-tfstate</tspan> (versioned, WIF drift)  •  GCP GCS <tspan fill="#e2e8f0">homelab-vijay-archive</tspan> (old Prom TSDB)</text>
</svg>
"""


def build_zero_trust_access_matrix_svg() -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 580" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
{_defs("zt_")}
  <rect width="1200" height="580" rx="16" fill="url(#zt_bg)"/>
  <text x="40" y="46" fill="#f1f5f9" font-size="22" font-weight="700">Zero-Trust Access Matrix &amp; Network Boundaries</text>
  <text x="40" y="68" fill="#94a3b8" font-size="12">0 open home ports • 0 public OCI :22 hosts • 13/13 live HTTP auth checks verified from OCI Mumbai (45–171ms TTFB)</text>

  <!-- Connectors (BEHIND boxes) -->
  <path d="M 272 144 L 380 144" stroke="#10b981" stroke-width="2" fill="none" marker-end="url(#zt_arrowEmerald)"/>
  <path d="M 272 224 L 380 224" stroke="#f59e0b" stroke-width="2" fill="none" marker-end="url(#zt_arrowAmber)"/>
  <path d="M 272 304 L 380 304" stroke="#38bdf8" stroke-width="2" fill="none" marker-end="url(#zt_arrowSky)"/>
  <path d="M 272 396 L 380 396" stroke="#818cf8" stroke-width="2" fill="none" marker-end="url(#zt_arrowIndigo)"/>
  <path d="M 272 478 L 380 478" stroke="#818cf8" stroke-width="2" fill="none" marker-end="url(#zt_arrowIndigo)"/>

  <path d="M 730 144 L 830 144" stroke="#10b981" stroke-width="2" fill="none" marker-end="url(#zt_arrowEmerald)"/>
  <path d="M 730 224 L 830 224" stroke="#f59e0b" stroke-width="2" fill="none" marker-end="url(#zt_arrowAmber)"/>
  <path d="M 730 304 L 830 304" stroke="#38bdf8" stroke-width="2" fill="none" marker-end="url(#zt_arrowSky)"/>
  <path d="M 730 396 L 830 396" stroke="#818cf8" stroke-width="2" fill="none" marker-end="url(#zt_arrowIndigo)"/>
  <path d="M 730 478 L 830 478" stroke="#818cf8" stroke-width="2" fill="none" marker-end="url(#zt_arrowIndigo)"/>

  <!-- Column Headers -->
  <text x="156" y="102" text-anchor="middle" fill="#94a3b8" font-size="11.5" font-weight="700">ACTOR / SOURCE</text>
  <text x="555" y="102" text-anchor="middle" fill="#94a3b8" font-size="11.5" font-weight="700">ENFORCEMENT GATE &amp; TRANSPORT</text>
  <text x="995" y="102" text-anchor="middle" fill="#94a3b8" font-size="11.5" font-weight="700">ALLOWED TARGET</text>

  <!-- Row 1: Public Visitors -->
  <rect x="40" y="116" width="232" height="56" rx="8" fill="#162032" stroke="#10b981"/><text x="156" y="141" text-anchor="middle" fill="#f1f5f9" font-size="12.5" font-weight="600">Public Visitors</text><text x="156" y="159" text-anchor="middle" fill="#6ee7b7" font-size="10.5">Unauthenticated HTTPS</text>
  <rect x="380" y="116" width="350" height="56" rx="8" fill="#062c22" stroke="#10b981"/><text x="555" y="141" text-anchor="middle" fill="#d1fae5" font-size="12">Cloudflare WAF • HSTS • CSP • Pages</text><text x="555" y="159" text-anchor="middle" fill="#6ee7b7" font-size="10.5">Read-only Data Diode (no cookies / trackers)</text>
  <rect x="830" y="116" width="330" height="56" rx="8" fill="#162032" stroke="#10b981"/><text x="995" y="141" text-anchor="middle" fill="#f1f5f9" font-size="12">platform • docs (200) • status (302)</text><text x="995" y="159" text-anchor="middle" fill="#94a3b8" font-size="10.5">summary.json sanitized</text>

  <!-- Row 2: External Webhooks -->
  <rect x="40" y="196" width="232" height="56" rx="8" fill="#162032" stroke="#f59e0b"/><text x="156" y="221" text-anchor="middle" fill="#f1f5f9" font-size="12.5" font-weight="600">External Webhooks</text><text x="156" y="239" text-anchor="middle" fill="#fbbf24" font-size="10.5">POST callbacks</text>
  <rect x="380" y="196" width="350" height="56" rx="8" fill="#1e293b" stroke="#f59e0b"/><text x="555" y="221" text-anchor="middle" fill="#fde68a" font-size="12">Access Bypass (/webhook*) → QUIC</text><text x="555" y="239" text-anchor="middle" fill="#fbbf24" font-size="10.5">Secret/HMAC check enforced inside n8n</text>
  <rect x="830" y="196" width="330" height="56" rx="8" fill="#162032" stroke="#f59e0b"/><text x="995" y="221" text-anchor="middle" fill="#f1f5f9" font-size="12">hooks.vijaysingh.cloud/webhook/*</text><text x="995" y="239" text-anchor="middle" fill="#94a3b8" font-size="10.5">Probed: POST /auth-probe → 404 (not SSO)</text>

  <!-- Row 3: Operator Browser -->
  <rect x="40" y="276" width="232" height="56" rx="8" fill="#162032" stroke="#38bdf8"/><text x="156" y="301" text-anchor="middle" fill="#f1f5f9" font-size="12.5" font-weight="600">Operator Browser</text><text x="156" y="319" text-anchor="middle" fill="#7dd3fc" font-size="10.5">Admin UI sessions</text>
  <rect x="380" y="276" width="350" height="56" rx="8" fill="#0c2d48" stroke="#38bdf8"/><text x="555" y="301" text-anchor="middle" fill="#bae6fd" font-size="12">Cloudflare Access SSO + MFA (Terraform)</text><text x="555" y="319" text-anchor="middle" fill="#7dd3fc" font-size="10.5">0 MB RAM on Mini PC • 302 unauthenticated</text>
  <rect x="830" y="276" width="330" height="56" rx="8" fill="#162032" stroke="#38bdf8"/><text x="995" y="301" text-anchor="middle" fill="#f1f5f9" font-size="12">hub • telemetry • ocr • books • rss • links • health</text><text x="995" y="319" text-anchor="middle" fill="#94a3b8" font-size="10.5">+ hooks UI root (NetworkPolicy behind)</text>

  <!-- Row 4: Admin Laptop & Break-Glass -->
  <rect x="40" y="368" width="232" height="56" rx="8" fill="#162032" stroke="#818cf8"/><text x="156" y="393" text-anchor="middle" fill="#f1f5f9" font-size="12.5" font-weight="600">Admin Laptop / SSH</text><text x="156" y="411" text-anchor="middle" fill="#a5b4fc" font-size="10.5">Direct CLI &amp; break-glass</text>
  <rect x="380" y="368" width="350" height="56" rx="8" fill="#1e293b" stroke="#818cf8"/><text x="555" y="393" text-anchor="middle" fill="#e2e8f0" font-size="12">Tailscale tag:infra + OCI Bastion / GCP IAP</text><text x="555" y="411" text-anchor="middle" fill="#a5b4fc" font-size="10.5">Public OCI :22 blocked (NSG/SL + UFW)</text>
  <rect x="830" y="368" width="330" height="56" rx="8" fill="#162032" stroke="#818cf8"/><text x="995" y="393" text-anchor="middle" fill="#f1f5f9" font-size="12">pve • 3 K3s VMs • 3 OCI VMs • e2-micro</text><text x="995" y="411" text-anchor="middle" fill="#94a3b8" font-size="10.5">GCP e2-micro is IPv6-only (no public IPv4)</text>

  <!-- Row 5: GitHub Actions -->
  <rect x="40" y="450" width="232" height="56" rx="8" fill="#162032" stroke="#818cf8"/><text x="156" y="475" text-anchor="middle" fill="#f1f5f9" font-size="12.5" font-weight="600">GitHub Actions</text><text x="156" y="493" text-anchor="middle" fill="#a5b4fc" font-size="10.5">Nightly drift &amp; Pages</text>
  <rect x="380" y="450" width="350" height="56" rx="8" fill="#1e293b" stroke="#818cf8"/><text x="555" y="475" text-anchor="middle" fill="#e2e8f0" font-size="12">Keyless GCP WIF (0 static SA JSON keys)</text><text x="555" y="493" text-anchor="middle" fill="#a5b4fc" font-size="10.5">Read-only viewer + securityReviewer</text>
  <rect x="830" y="450" width="330" height="56" rx="8" fill="#162032" stroke="#818cf8"/><text x="995" y="475" text-anchor="middle" fill="#f1f5f9" font-size="12">GCS tfstate plan + Cloudflare Pages</text><text x="995" y="493" text-anchor="middle" fill="#94a3b8" font-size="10.5">No cluster kubeconfig stored in CI</text>

  <!-- Bottom Honest Caveat Strip -->
  <rect x="40" y="524" width="1120" height="34" rx="6" fill="#1e293b"/>
  <text x="60" y="545" fill="#94a3b8" font-size="11">Honest trade-off: pod-initiated outbound egress uses direct residential CGNAT (single-VPS egress relay skipped to avoid outbound SPOF; NetworkPolicy blocks LAN/pve lateral access).</text>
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
        # Fail fast if any SVG has malformed XML (unescaped &, <, etc.)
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
