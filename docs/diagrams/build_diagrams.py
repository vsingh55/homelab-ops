#!/usr/bin/env python3
"""Generate dark-themed vector architecture and animated traffic-flow SVGs.

Zero external dependencies (pure Python stdlib). Outputs:
  - docs/diagrams/homelab-architecture.svg
  - docs/diagrams/homelab-traffic-flow.svg  (4 active flows with <animateMotion>;
    omits deferred Media Dual-Path per Locked Decision #7)
"""

from __future__ import annotations

import pathlib

OUT_DIR = pathlib.Path(__file__).resolve().parent


def build_architecture_svg() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 700" font-family="Inter, ui-sans-serif, system-ui, sans-serif">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0b1120"/>
      <stop offset="100%" stop-color="#111827"/>
    </linearGradient>
    <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="3" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <marker id="arrowCyan" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#22d3ee"/>
    </marker>
    <marker id="arrowOrange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#fb923c"/>
    </marker>
    <marker id="arrowGreen" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#34d399"/>
    </marker>
    <marker id="arrowViolet" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 0 L 10 5 L 0 10 z" fill="#a78bfa"/>
    </marker>
  </defs>

  <rect width="1200" height="700" rx="16" fill="url(#bg)"/>
  <text x="40" y="48" fill="#f8fafc" font-size="24" font-weight="700">Homelab-Ops — Sovereign Hybrid-Cloud Architecture</text>
  <text x="40" y="72" fill="#94a3b8" font-size="13">Proxmox VE 9 • K3s • Flux CD v2 • Dual-Key SOPS (age + GCP KMS) • Off-Cluster OCI Observability • Zero Open Home Ports</text>

  <!-- Cloudflare Edge -->
  <rect x="40" y="108" width="320" height="190" rx="12" fill="#0f172a" stroke="#f97316" stroke-width="2"/>
  <text x="60" y="136" fill="#fb923c" font-size="14" font-weight="700">CLOUDFLARE ZERO TRUST EDGE</text>
  <rect x="60" y="152" width="280" height="36" rx="6" fill="#1e293b"/>
  <text x="72" y="175" fill="#e2e8f0" font-size="12">Access SSO (0 MB RAM) + Webhook Bypass</text>
  <rect x="60" y="198" width="280" height="36" rx="6" fill="#1e293b"/>
  <text x="72" y="221" fill="#e2e8f0" font-size="12">Anycast WAF + QUIC Tunnels (Mumbai PoP)</text>
  <rect x="60" y="244" width="280" height="36" rx="6" fill="#1e293b"/>
  <text x="72" y="267" fill="#e2e8f0" font-size="12">Cloudflare Pages: docs.vijaysingh.cloud</text>

  <!-- GitHub + GCP Control -->
  <rect x="410" y="108" width="340" height="190" rx="12" fill="#0f172a" stroke="#8b5cf6" stroke-width="2"/>
  <text x="430" y="136" fill="#a78bfa" font-size="14" font-weight="700">GITHUB ACTIONS &amp; GCP (us-east1)</text>
  <rect x="430" y="152" width="300" height="36" rx="6" fill="#1e293b"/>
  <text x="442" y="175" fill="#e2e8f0" font-size="12">SHA-pinned CI: validate, gitleaks, drift</text>
  <rect x="430" y="198" width="300" height="36" rx="6" fill="#1e293b"/>
  <text x="442" y="221" fill="#e2e8f0" font-size="12">GCP Cloud KMS (SOPS backup key) + WIF</text>
  <rect x="430" y="244" width="300" height="36" rx="6" fill="#1e293b"/>
  <text x="442" y="267" fill="#e2e8f0" font-size="12">GCS tfstate (5 GB free) • e2-micro IPv6-only</text>

  <!-- OCI Mumbai Off-Cluster Observability & DR -->
  <rect x="800" y="108" width="360" height="548" rx="12" fill="#0f172a" stroke="#06b6d4" stroke-width="2"/>
  <text x="820" y="136" fill="#22d3ee" font-size="14" font-weight="700">OCI MUMBAI (ap-mumbai-1 • Always-Free)</text>
  <text x="820" y="154" fill="#94a3b8" font-size="11">Observer survives complete home power / ISP outage</text>

  <rect x="820" y="172" width="320" height="190" rx="8" fill="#172554" stroke="#38bdf8" stroke-width="1"/>
  <text x="836" y="196" fill="#bae6fd" font-size="13" font-weight="700">oci-core-a1 (A1.Flex 2 OCPU / 12 GB)</text>
  <text x="836" y="218" fill="#e2e8f0" font-size="12">• Prometheus v3.2.1 (30d TSDB, Tailscale only)</text>
  <text x="836" y="240" fill="#e2e8f0" font-size="12">• Alertmanager v0.28.1 → Discord (3 channels)</text>
  <text x="836" y="262" fill="#e2e8f0" font-size="12">• Loki 3.4.2 (14d TSDB, all 12 namespaces)</text>
  <text x="836" y="284" fill="#e2e8f0" font-size="12">• Grafana 11.5.2 (telemetry.vijaysingh.cloud)</text>
  <text x="836" y="306" fill="#e2e8f0" font-size="12">• Glance + Data Diode (platform.vijaysingh.cloud)</text>
  <text x="836" y="328" fill="#e2e8f0" font-size="12">• cloudflared (host-mode connector)</text>
  <text x="836" y="348" fill="#7dd3fc" font-size="11">50 GB boot + 50 GB decoupled oci-data-obs (ext4)</text>

  <rect x="820" y="376" width="320" height="104" rx="8" fill="#1e293b" stroke="#22d3ee" stroke-width="1"/>
  <text x="836" y="400" fill="#67e8f9" font-size="13" font-weight="700">2 × E2.1.Micro (DMZ &amp; Witness • 4×50 GB)</text>
  <text x="836" y="422" fill="#e2e8f0" font-size="12">• oci-uptime-kuma: status.vijaysingh.cloud (DMZ)</text>
  <text x="836" y="444" fill="#e2e8f0" font-size="12">• oci-witness: Tailscale + 2m synthetic probes</text>
  <text x="836" y="466" fill="#7dd3fc" font-size="11">200 GB / 200 GB Always-Free Block Storage quota</text>

  <rect x="820" y="494" width="320" height="140" rx="8" fill="#064e3b" stroke="#34d399" stroke-width="1"/>
  <text x="836" y="518" fill="#6ee7b7" font-size="13" font-weight="700">OCI Object Storage (&lt; 20 GB Free Tier)</text>
  <text x="836" y="542" fill="#d1fae5" font-size="12">• homelab-cnpg-immutable (versioned + 14d rule)</text>
  <text x="836" y="564" fill="#d1fae5" font-size="12">  CNPG Barman WAL + daily backups (RTO 130s)</text>
  <text x="836" y="588" fill="#d1fae5" font-size="12">• homelab-backups (restic, 04:00 / 04:10 IST)</text>
  <text x="836" y="610" fill="#d1fae5" font-size="12">  PVE + 3 K3s nodes (04:00–04:20 IST, RTO 21s)</text>

  <!-- Sovereign Home Lab -->
  <rect x="40" y="346" width="710" height="310" rx="12" fill="#0f172a" stroke="#22c55e" stroke-width="2"/>
  <text x="60" y="374" fill="#4ade80" font-size="14" font-weight="700">ON-PREM SOVEREIGN MINI PC — PROXMOX VE 9 (16 GB DDR4 • LVM/ext4)</text>
  <text x="60" y="392" fill="#94a3b8" font-size="11">Host fencing (99-pve-fencing.conf) • Exporters bound strictly to Tailscale (:9100 / :9633 / :9221) • Zero inbound NAT</text>

  <rect x="60" y="410" width="320" height="224" rx="8" fill="#1e293b" stroke="#475569" stroke-width="1"/>
  <text x="76" y="434" fill="#f8fafc" font-size="13" font-weight="700">3-VM K3s Cluster (Flux CD v2 + SOPS)</text>
  <text x="76" y="458" fill="#cbd5e1" font-size="12">• cloudflared (2/2 HA) → Traefik (2/2 HA)</text>
  <text x="76" y="480" fill="#cbd5e1" font-size="12">• CNPG postgres-ha (2/2 • dedicated app DBs)</text>
  <text x="76" y="502" fill="#cbd5e1" font-size="12">• worker-01: Homepage, Miniflux, Linkding, Ryot</text>
  <text x="76" y="524" fill="#cbd5e1" font-size="12">• worker-02: n8n, Paperless OCR, BookOrbit</text>
  <text x="76" y="546" fill="#cbd5e1" font-size="12">• kwatch + Flux notification-controller</text>
  <text x="76" y="572" fill="#7dd3fc" font-size="12">• Lean agents: prom-agent + fluent-bit</text>
  <text x="76" y="594" fill="#94a3b8" font-size="11">  + kube-state-metrics + node-exporter</text>
  <text x="76" y="616" fill="#6ee7b7" font-size="11">Live: 1 CP (3G) + 2 Workers (4.75G ea) • bpg/proxmox</text>

  <rect x="404" y="410" width="326" height="106" rx="8" fill="#1e293b" stroke="#475569" stroke-width="1"/>
  <text x="420" y="434" fill="#f8fafc" font-size="13" font-weight="700">Tier 1: 256 GB NVMe (local-path • ALL PVCs)</text>
  <text x="420" y="458" fill="#cbd5e1" font-size="12">• Proxmox OS, K3s state, PostgreSQL data</text>
  <text x="420" y="480" fill="#cbd5e1" font-size="12">• All app PVCs (paperless, n8n, books, ryot, links)</text>
  <text x="420" y="502" fill="#6ee7b7" font-size="11">SMART: 18% wear • 100% spare • 0 media errors</text>

  <rect x="404" y="530" width="326" height="104" rx="8" fill="#1e293b" stroke="#f59e0b" stroke-width="1.5"/>
  <text x="420" y="554" fill="#fcd34d" font-size="13" font-weight="700">Tier 2: 1 TB SATA HDD (Local Cache Only)</text>
  <text x="420" y="578" fill="#cbd5e1" font-size="12">• vzdump cache (03:00 IST, zstd=1, keep-last=3)</text>
  <text x="420" y="600" fill="#cbd5e1" font-size="12">• Zero live app data (₹0.00 hardware budget)</text>
  <text x="420" y="620" fill="#fbbf24" font-size="11">Baseline SMART alerts (&gt;56 pending / &gt;7 uncorr)</text>

  <!-- Connectors -->
  <path d="M 200 298 L 200 410" stroke="#fb923c" stroke-width="2.5" fill="none" marker-end="url(#arrowOrange)" filter="url(#glow)"/>
  <text x="208" y="328" fill="#fb923c" font-size="11">QUIC Tunnel (HTTPS)</text>

  <path d="M 360 202 L 820 202" stroke="#fb923c" stroke-width="1.5" stroke-dasharray="6,4" fill="none" marker-end="url(#arrowOrange)"/>
  <text x="515" y="96" fill="#94a3b8" font-size="11">Tailscale WireGuard Mesh (private metrics, logs, admin)</text>

  <path d="M 580 298 L 320 410" stroke="#a78bfa" stroke-width="2" stroke-dasharray="6,4" fill="none" marker-end="url(#arrowViolet)"/>
  <text x="448" y="330" fill="#a78bfa" font-size="11">Flux Pull + SOPS</text>

  <path d="M 380 572 L 820 250" stroke="#22d3ee" stroke-width="2.5" fill="none" marker-end="url(#arrowCyan)" filter="url(#glow)"/>
  <text x="615" y="370" fill="#22d3ee" font-size="11">remote_write + Loki</text>

  <path d="M 730 578 L 820 564" stroke="#34d399" stroke-width="2.5" fill="none" marker-end="url(#arrowGreen)" filter="url(#glow)"/>
  <text x="742" y="554" fill="#34d399" font-size="11">WAL / restic</text>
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
      <feGaussianBlur stdDeviation="3.5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <rect width="1200" height="540" rx="16" fill="url(#bg2)"/>
  <text x="40" y="46" fill="#f8fafc" font-size="22" font-weight="700">Homelab-Ops — 4 Active Live Traffic &amp; Control Flows</text>
  <text x="40" y="68" fill="#94a3b8" font-size="12">Animated data-plane &amp; control-plane paths (deferred Media Dual-Path omitted per Decision #7)</text>

  <!-- Flow 1: Public HTTPS / Zero-Trust -->
  <text x="40" y="114" fill="#fb923c" font-size="13" font-weight="700">1. PUBLIC HTTPS / ZERO-TRUST INGRESS (Zero Open Home Ports)</text>
  <path id="f1" d="M 150 148 L 410 148 L 690 148 L 990 148" stroke="#fb923c" stroke-width="2" stroke-opacity="0.45" fill="none"/>
  <rect x="40" y="128" width="150" height="40" rx="8" fill="#1e293b" stroke="#fb923c"/><text x="115" y="153" text-anchor="middle" fill="#f8fafc" font-size="12">User / Webhook</text>
  <rect x="300" y="128" width="220" height="40" rx="8" fill="#1e293b" stroke="#fb923c"/><text x="410" y="153" text-anchor="middle" fill="#f8fafc" font-size="12">Cloudflare Access SSO / Bypass</text>
  <rect x="590" y="128" width="200" height="40" rx="8" fill="#1e293b" stroke="#fb923c"/><text x="690" y="153" text-anchor="middle" fill="#f8fafc" font-size="12">cloudflared + Traefik (2/2 HA)</text>
  <rect x="890" y="128" width="240" height="40" rx="8" fill="#1e293b" stroke="#fb923c"/><text x="1010" y="153" text-anchor="middle" fill="#f8fafc" font-size="12">App Pod (hub, ocr, hooks, rss…)</text>
  <circle r="5" fill="#fb923c" filter="url(#dotGlow)"><animateMotion dur="3.2s" repeatCount="indefinite"><mpath href="#f1"/></animateMotion></circle>
  <circle r="5" fill="#fdba74" filter="url(#dotGlow)"><animateMotion dur="3.2s" begin="1.6s" repeatCount="indefinite"><mpath href="#f1"/></animateMotion></circle>

  <!-- Flow 2: GitOps + Dual-Key SOPS -->
  <text x="40" y="218" fill="#a78bfa" font-size="13" font-weight="700">2. DECLARATIVE GITOPS &amp; DUAL-KEY SOPS (age + GCP Cloud KMS)</text>
  <path id="f2" d="M 150 252 L 410 252 L 690 252 L 990 252" stroke="#a78bfa" stroke-width="2" stroke-opacity="0.45" fill="none"/>
  <rect x="40" y="232" width="150" height="40" rx="8" fill="#1e293b" stroke="#a78bfa"/><text x="115" y="257" text-anchor="middle" fill="#f8fafc" font-size="12">Git Commit (SOPS)</text>
  <rect x="300" y="232" width="220" height="40" rx="8" fill="#1e293b" stroke="#a78bfa"/><text x="410" y="257" text-anchor="middle" fill="#f8fafc" font-size="12">GitHub CI (validate + gitleaks)</text>
  <rect x="590" y="232" width="200" height="40" rx="8" fill="#1e293b" stroke="#a78bfa"/><text x="690" y="257" text-anchor="middle" fill="#f8fafc" font-size="12">Flux CD v2 (in-memory age)</text>
  <rect x="890" y="232" width="240" height="40" rx="8" fill="#1e293b" stroke="#a78bfa"/><text x="1010" y="257" text-anchor="middle" fill="#f8fafc" font-size="12">K3s + Cloudflare Pages (docs)</text>
  <circle r="5" fill="#a78bfa" filter="url(#dotGlow)"><animateMotion dur="3.8s" repeatCount="indefinite"><mpath href="#f2"/></animateMotion></circle>

  <!-- Flow 3: Off-Cluster Telemetry & Alerting -->
  <text x="40" y="322" fill="#22d3ee" font-size="13" font-weight="700">3. OFF-CLUSTER TELEMETRY, LOGS &amp; ALERTING (Tailscale → OCI Mumbai)</text>
  <path id="f3" d="M 150 356 L 410 356 L 690 356 L 990 356" stroke="#22d3ee" stroke-width="2" stroke-opacity="0.45" fill="none"/>
  <rect x="40" y="336" width="180" height="40" rx="8" fill="#1e293b" stroke="#22d3ee"/><text x="130" y="361" text-anchor="middle" fill="#f8fafc" font-size="12">PVE Exporters + K3s Agents</text>
  <rect x="300" y="336" width="220" height="40" rx="8" fill="#1e293b" stroke="#22d3ee"/><text x="410" y="361" text-anchor="middle" fill="#f8fafc" font-size="12">Tailscale WireGuard Mesh</text>
  <rect x="590" y="336" width="200" height="40" rx="8" fill="#1e293b" stroke="#22d3ee"/><text x="690" y="361" text-anchor="middle" fill="#f8fafc" font-size="12">OCI Prom + Loki + Alertmanager</text>
  <rect x="890" y="336" width="240" height="40" rx="8" fill="#1e293b" stroke="#22d3ee"/><text x="1010" y="361" text-anchor="middle" fill="#f8fafc" font-size="12">Grafana + Discord (3 channels)</text>
  <circle r="5" fill="#22d3ee" filter="url(#dotGlow)"><animateMotion dur="2.8s" repeatCount="indefinite"><mpath href="#f3"/></animateMotion></circle>
  <circle r="5" fill="#67e8f9" filter="url(#dotGlow)"><animateMotion dur="2.8s" begin="1.4s" repeatCount="indefinite"><mpath href="#f3"/></animateMotion></circle>

  <!-- Flow 4: 3-2-1 Backups & CNPG PITR -->
  <text x="40" y="426" fill="#34d399" font-size="13" font-weight="700">4. 3-2-1 OFFSITE BACKUPS &amp; CNPG PITR (Measured RTO: 130s DB / 21s Files)</text>
  <path id="f4" d="M 150 460 L 410 460 L 690 460 L 990 460" stroke="#34d399" stroke-width="2" stroke-opacity="0.45" fill="none"/>
  <rect x="40" y="440" width="180" height="40" rx="8" fill="#1e293b" stroke="#34d399"/><text x="130" y="465" text-anchor="middle" fill="#f8fafc" font-size="12">CNPG WAL + Files / /etc</text>
  <rect x="300" y="440" width="220" height="40" rx="8" fill="#1e293b" stroke="#34d399"/><text x="410" y="465" text-anchor="middle" fill="#f8fafc" font-size="12">Barman + restic (04:00 IST)</text>
  <rect x="590" y="440" width="200" height="40" rx="8" fill="#1e293b" stroke="#34d399"/><text x="690" y="465" text-anchor="middle" fill="#f8fafc" font-size="12">OCI S3 (Versioned, &lt;20 GB)</text>
  <rect x="890" y="440" width="240" height="40" rx="8" fill="#1e293b" stroke="#34d399"/><text x="1010" y="465" text-anchor="middle" fill="#f8fafc" font-size="12">DR Drills (Parity + SHA-256)</text>
  <circle r="5" fill="#34d399" filter="url(#dotGlow)"><animateMotion dur="4.2s" repeatCount="indefinite"><mpath href="#f4"/></animateMotion></circle>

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
