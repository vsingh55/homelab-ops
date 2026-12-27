#!/usr/bin/env python3
"""Generate dark-themed vector architecture and animated traffic-flow SVGs.

Zero external dependencies (pure Python stdlib). Outputs:
  - docs/diagrams/homelab-architecture.svg
  - docs/diagrams/homelab-traffic-flow.svg  (4 active flows with <animateMotion>;
    animated dots are drawn BEFORE node rects/labels so they pass cleanly behind
    boxes; omits deferred Media Dual-Path per Locked Decision #7)
"""

from __future__ import annotations

import pathlib

OUT_DIR = pathlib.Path(__file__).resolve().parent


def build_architecture_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 740" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0b1120"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
    <marker id="arrowCyan" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#38bdf8"/>
    </marker>
    <marker id="arrowIndigo" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#818cf8"/>
    </marker>
    <marker id="arrowGreen" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#34d399"/>
    </marker>
    <marker id="arrowSlate" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#94a3b8"/>
    </marker>
  </defs>

  <rect width="1240" height="740" rx="16" fill="url(#bg)"/>
  <text x="40" y="48" fill="#f1f5f9" font-size="24" font-weight="700">Homelab-Ops — Sovereign Hybrid-Cloud Architecture</text>
  <text x="40" y="72" fill="#94a3b8" font-size="13">Proxmox VE 9 • 3-VM K3s • Flux CD v2 • Dual-Key SOPS (age + GCP KMS) • Off-Cluster OCI Observability • Zero Open Home Ports</text>

  <!-- Connector Paths (drawn BEHIND labels and boxes where crossing) -->
  <path d="M 200 302 L 200 368" stroke="#38bdf8" stroke-width="2.5" fill="none" marker-end="url(#arrowCyan)"/>
  <path d="M 590 302 L 590 330 L 310 330 L 310 368" stroke="#818cf8" stroke-width="2.2" stroke-dasharray="6,4" fill="none" marker-end="url(#arrowIndigo)"/>
  <path d="M 366 206 L 822 206" stroke="#64748b" stroke-width="1.6" stroke-dasharray="5,4" fill="none" marker-end="url(#arrowSlate)"/>
  <path d="M 780 480 L 822 480" stroke="#38bdf8" stroke-width="2.4" fill="none" marker-end="url(#arrowCyan)"/>
  <path d="M 780 618 L 822 618" stroke="#34d399" stroke-width="2.4" fill="none" marker-end="url(#arrowGreen)"/>

  <!-- Cloudflare Edge (cool sky/slate border — distinct from orange themes) -->
  <rect x="40" y="108" width="326" height="194" rx="12" fill="#0f172a" stroke="#38bdf8" stroke-width="2"/>
  <text x="60" y="136" fill="#7dd3fc" font-size="13.5" font-weight="700">CLOUDFLARE ZERO TRUST EDGE</text>
  <rect x="60" y="152" width="286" height="38" rx="6" fill="#1e293b"/>
  <text x="74" y="176" fill="#e2e8f0" font-size="12">Access SSO (0 MB RAM) + Webhook Bypass</text>
  <rect x="60" y="200" width="286" height="38" rx="6" fill="#1e293b"/>
  <text x="74" y="224" fill="#e2e8f0" font-size="12">Anycast WAF + HSTS/CSP + QUIC Tunnels</text>
  <rect x="60" y="248" width="286" height="38" rx="6" fill="#1e293b"/>
  <text x="74" y="272" fill="#e2e8f0" font-size="12">Cloudflare Pages: docs.vijaysingh.cloud</text>

  <!-- GitHub + GCP Control -->
  <rect x="418" y="108" width="362" height="194" rx="12" fill="#0f172a" stroke="#818cf8" stroke-width="2"/>
  <text x="438" y="136" fill="#a5b4fc" font-size="13.5" font-weight="700">GITHUB ACTIONS &amp; GCP (us-east1)</text>
  <rect x="438" y="152" width="322" height="38" rx="6" fill="#1e293b"/>
  <text x="452" y="176" fill="#e2e8f0" font-size="12">SHA-pinned node24 CI: validate, gitleaks, drift</text>
  <rect x="438" y="200" width="322" height="38" rx="6" fill="#1e293b"/>
  <text x="452" y="224" fill="#e2e8f0" font-size="12">GCP Cloud KMS (SOPS backup key) + WIF</text>
  <rect x="438" y="248" width="322" height="38" rx="6" fill="#1e293b"/>
  <text x="452" y="272" fill="#e2e8f0" font-size="12">GCS tfstate (5 GB free) • e2-micro IPv6 + IAP</text>

  <!-- Connector pill labels (clean dark background so lines never bleed through text) -->
  <rect x="122" y="320" width="156" height="22" rx="11" fill="#0b1120" stroke="#38bdf8" stroke-opacity="0.5"/>
  <text x="200" y="335" text-anchor="middle" fill="#7dd3fc" font-size="11">QUIC Tunnel (HTTPS)</text>

  <rect x="348" y="319" width="144" height="22" rx="11" fill="#0b1120" stroke="#818cf8" stroke-opacity="0.5"/>
  <text x="420" y="334" text-anchor="middle" fill="#c7d2fe" font-size="11">Flux Pull + SOPS</text>

  <rect x="466" y="84" width="308" height="19" rx="9" fill="#0b1120"/>
  <text x="620" y="97" text-anchor="middle" fill="#94a3b8" font-size="11">Tailscale WireGuard Mesh (private metrics, logs, admin)</text>

  <!-- OCI Mumbai Off-Cluster Observability & DR -->
  <rect x="822" y="108" width="378" height="592" rx="12" fill="#0f172a" stroke="#10b981" stroke-width="2"/>
  <text x="842" y="136" fill="#6ee7b7" font-size="13.5" font-weight="700">OCI MUMBAI (ap-mumbai-1 • Always-Free)</text>
  <text x="842" y="155" fill="#94a3b8" font-size="11">Observer survives complete home power / ISP outage • :22 closed</text>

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
  <text x="858" y="481" fill="#e2e8f0" font-size="12">• oci-witness: Tailscale + 2m synthetic probes</text>
  <text x="858" y="504" fill="#94a3b8" font-size="11">200 / 200 GB Free Block • OCI Bastion + Alarms</text>

  <rect x="842" y="538" width="338" height="142" rx="8" fill="#062c22" stroke="#10b981" stroke-width="1"/>
  <text x="858" y="564" fill="#6ee7b7" font-size="13" font-weight="700">OCI Object Storage (&lt; 20 GB Free Tier)</text>
  <text x="858" y="588" fill="#d1fae5" font-size="12">• homelab-cnpg-immutable (versioned + 14d)</text>
  <text x="858" y="611" fill="#d1fae5" font-size="12">  CNPG Barman WAL + daily base (RTO 130s)</text>
  <text x="858" y="635" fill="#d1fae5" font-size="12">• homelab-backups (restic, AES-256)</text>
  <text x="858" y="658" fill="#d1fae5" font-size="12">  PVE + 3 K3s nodes (04:00–04:20 IST, 21s)</text>

  <!-- Sovereign Home Lab -->
  <rect x="40" y="368" width="740" height="332" rx="12" fill="#0f172a" stroke="#10b981" stroke-width="2"/>
  <text x="60" y="396" fill="#6ee7b7" font-size="13.5" font-weight="700">ON-PREM SOVEREIGN MINI PC — PROXMOX VE 9 (16 GB DDR4 • LVM/ext4)</text>
  <text x="60" y="416" fill="#94a3b8" font-size="11">Host fencing (99-pve-fencing.conf) • ACME TLS • Exporters on Tailscale only • Zero inbound NAT</text>

  <rect x="60" y="434" width="352" height="244" rx="8" fill="#1e293b" stroke="#475569" stroke-width="1"/>
  <text x="76" y="459" fill="#f8fafc" font-size="13" font-weight="700">3-VM K3s Cluster (Flux CD v2 + SOPS)</text>
  <text x="76" y="484" fill="#cbd5e1" font-size="12">• cloudflared (2/2 HA) → Traefik (2/2 HA)</text>
  <text x="76" y="507" fill="#cbd5e1" font-size="12">• CNPG postgres-ha (2/2 • isolated app DBs)</text>
  <text x="76" y="530" fill="#cbd5e1" font-size="12">• worker-01: Homepage, Miniflux, Linkding, Ryot</text>
  <text x="76" y="553" fill="#cbd5e1" font-size="12">• worker-02: n8n, Paperless OCR, Kavita</text>
  <text x="76" y="576" fill="#cbd5e1" font-size="12">• kwatch + Flux notification-controller</text>
  <text x="76" y="601" fill="#7dd3fc" font-size="12">• Lean agents: prom-agent + fluent-bit</text>
  <text x="76" y="623" fill="#94a3b8" font-size="11">  + kube-state-metrics + node-exporter</text>
  <text x="76" y="654" fill="#6ee7b7" font-size="11">Live: 1 CP (3G) + 2 Workers (4.75G ea) • bpg/proxmox</text>

  <rect x="430" y="434" width="330" height="114" rx="8" fill="#1e293b" stroke="#475569" stroke-width="1"/>
  <text x="446" y="459" fill="#f8fafc" font-size="13" font-weight="700">Tier 1: 256 GB NVMe (ALL live PVCs)</text>
  <text x="446" y="484" fill="#cbd5e1" font-size="12">• Proxmox OS, 3 VM thin disks (21% used)</text>
  <text x="446" y="507" fill="#cbd5e1" font-size="12">• CNPG, paperless, n8n, books, ryot, links</text>
  <text x="446" y="531" fill="#6ee7b7" font-size="11">SMART: 18% wear • 47°C • 0 media errors</text>

  <rect x="430" y="564" width="330" height="114" rx="8" fill="#1e293b" stroke="#f59e0b" stroke-width="1.5"/>
  <text x="446" y="589" fill="#fcd34d" font-size="13" font-weight="700">Tier 2: 1 TB SATA HDD (Cache Only)</text>
  <text x="446" y="614" fill="#cbd5e1" font-size="12">• vzdump cache (03:00 IST, zstd=1, keep 3)</text>
  <text x="446" y="637" fill="#cbd5e1" font-size="12">• Zero live app data (₹0.00 HW budget)</text>
  <text x="446" y="661" fill="#fbbf24" font-size="11">SMART baseline (&gt;56 pend / &gt;7 uncorr)</text>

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
    <linearGradient id="bg2" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0b1120"/>
      <stop offset="100%" stop-color="#0f172a"/>
    </linearGradient>
    <filter id="dotGlow" x="-100%" y="-100%" width="300%" height="300%">
      <feGaussianBlur stdDeviation="3" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <rect width="1200" height="540" rx="16" fill="url(#bg2)"/>
  <text x="40" y="46" fill="#f1f5f9" font-size="22" font-weight="700">Homelab-Ops — 4 Active Live Traffic &amp; Control Flows</text>
  <text x="40" y="68" fill="#94a3b8" font-size="12">Animated data-plane &amp; control-plane paths (dots travel cleanly behind nodes • Media Dual-Path deferred per #7)</text>

  <!-- Layer 1: Paths & Animated Dots (BEHIND all node boxes and labels!) -->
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

  <!-- Layer 2: Flow Headers & Opaque Node Boxes (ON TOP of paths/dots) -->
  <text x="40" y="114" fill="#7dd3fc" font-size="13" font-weight="700">1. PUBLIC HTTPS / ZERO-TRUST INGRESS (Zero Open Home Ports)</text>
  <rect x="40" y="128" width="150" height="40" rx="8" fill="#162032" stroke="#38bdf8"/><text x="115" y="153" text-anchor="middle" fill="#f1f5f9" font-size="12">User / Webhook</text>
  <rect x="290" y="128" width="230" height="40" rx="8" fill="#162032" stroke="#38bdf8"/><text x="405" y="153" text-anchor="middle" fill="#f1f5f9" font-size="12">Cloudflare Access SSO / Bypass</text>
  <rect x="590" y="128" width="210" height="40" rx="8" fill="#162032" stroke="#38bdf8"/><text x="695" y="153" text-anchor="middle" fill="#f1f5f9" font-size="12">cloudflared + Traefik (2/2 HA)</text>
  <rect x="890" y="128" width="260" height="40" rx="8" fill="#162032" stroke="#38bdf8"/><text x="1020" y="153" text-anchor="middle" fill="#f1f5f9" font-size="12">App Pod (hub, ocr, hooks, rss…)</text>

  <text x="40" y="218" fill="#a5b4fc" font-size="13" font-weight="700">2. DECLARATIVE GITOPS &amp; DUAL-KEY SOPS (age + GCP Cloud KMS)</text>
  <rect x="40" y="232" width="150" height="40" rx="8" fill="#162032" stroke="#818cf8"/><text x="115" y="257" text-anchor="middle" fill="#f1f5f9" font-size="12">Git Commit (SOPS)</text>
  <rect x="290" y="232" width="230" height="40" rx="8" fill="#162032" stroke="#818cf8"/><text x="405" y="257" text-anchor="middle" fill="#f1f5f9" font-size="12">GitHub CI (validate + gitleaks)</text>
  <rect x="590" y="232" width="210" height="40" rx="8" fill="#162032" stroke="#818cf8"/><text x="695" y="257" text-anchor="middle" fill="#f1f5f9" font-size="12">Flux CD v2 (in-memory age)</text>
  <rect x="890" y="232" width="260" height="40" rx="8" fill="#162032" stroke="#818cf8"/><text x="1020" y="257" text-anchor="middle" fill="#f1f5f9" font-size="12">K3s + Cloudflare Pages (docs)</text>

  <text x="40" y="322" fill="#67e8f9" font-size="13" font-weight="700">3. OFF-CLUSTER TELEMETRY, LOGS &amp; ALERTING (Tailscale → OCI Mumbai)</text>
  <rect x="40" y="336" width="180" height="40" rx="8" fill="#162032" stroke="#22d3ee"/><text x="130" y="361" text-anchor="middle" fill="#f1f5f9" font-size="12">PVE Exporters + K3s Agents</text>
  <rect x="290" y="336" width="230" height="40" rx="8" fill="#162032" stroke="#22d3ee"/><text x="405" y="361" text-anchor="middle" fill="#f1f5f9" font-size="12">Tailscale WireGuard Mesh</text>
  <rect x="590" y="336" width="210" height="40" rx="8" fill="#162032" stroke="#22d3ee"/><text x="695" y="361" text-anchor="middle" fill="#f1f5f9" font-size="12">OCI Prom + Loki + Alertmanager</text>
  <rect x="890" y="336" width="260" height="40" rx="8" fill="#162032" stroke="#22d3ee"/><text x="1020" y="361" text-anchor="middle" fill="#f1f5f9" font-size="12">Grafana + Discord (3 channels)</text>

  <text x="40" y="426" fill="#6ee7b7" font-size="13" font-weight="700">4. 3-2-1 OFFSITE BACKUPS &amp; CNPG PITR (Measured RTO: 130s DB / 21s Files)</text>
  <rect x="40" y="440" width="180" height="40" rx="8" fill="#162032" stroke="#10b981"/><text x="130" y="465" text-anchor="middle" fill="#f1f5f9" font-size="12">CNPG WAL + Files / /etc</text>
  <rect x="290" y="440" width="230" height="40" rx="8" fill="#162032" stroke="#10b981"/><text x="405" y="465" text-anchor="middle" fill="#f1f5f9" font-size="12">Barman + restic (04:00–04:20 IST)</text>
  <rect x="590" y="440" width="210" height="40" rx="8" fill="#162032" stroke="#10b981"/><text x="695" y="465" text-anchor="middle" fill="#f1f5f9" font-size="12">OCI S3 (Versioned, &lt;20 GB)</text>
  <rect x="890" y="440" width="260" height="40" rx="8" fill="#162032" stroke="#10b981"/><text x="1020" y="465" text-anchor="middle" fill="#f1f5f9" font-size="12">DR Drills (Parity + SHA-256)</text>

  <text x="40" y="514" fill="#64748b" font-size="11">Generated deterministically by docs/diagrams/build_diagrams.py — zero external assets, safe for GitHub README &amp; Cloudflare Pages.</text>
</svg>
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    arch = OUT_DIR / "homelab-architecture.svg"
    flow = OUT_DIR / "homelab-traffic-flow.svg"
    arch.write_text(build_architecture_svg(), encoding="utf-8")
    flow.write_text(build_traffic_flow_svg(), encoding="utf-8")
    print(f"OK: generated {arch.name} ({arch.stat().st_size} bytes) and {flow.name} ({flow.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
