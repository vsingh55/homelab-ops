# 01. System Overview

This page explains how the pieces of `homelab-ops` fit together across one home Mini PC, Oracle Cloud Mumbai (`ap-mumbai-1`), Google Cloud (`us-east1`), and Cloudflare.

- **Tagline:** A self-hosted hybrid-cloud homelab built with production habits.
- **Availability:** Best-effort residential ISP uptime for home apps; observability, status, and docs stay online independently on OCI and Cloudflare Pages.
- **Measured drills:** **`130s`** CNPG database restore (`postgres-ha-v2-verified`), **`21s`** `restic` offsite file restore check.
- **Measured latency:** **`45–171 ms`** HTTPS TTFB probed from OCI Mumbai across live routes.

---

## Topology

![Homelab-Ops Hybrid-Cloud Architecture](../diagrams/homelab-architecture.svg)

![Four active traffic and control flows](../diagrams/homelab-traffic-flow.svg)

---

## Failure Domains

| Domain | Where It Runs | Role | Boundary |
| :--- | :--- | :--- | :--- |
| **Edge** | Cloudflare Anycast | DNS, WAF, TLS, Access SSO + MFA, HSTS/CSP, Pages docs | Public HTTPS; zero open home ports |
| **Off-Cloud Observer & DR** | OCI Mumbai (`ap-mumbai-1`) | Prometheus, Alertmanager, Loki, Grafana, Glance Data Diode, Uptime Kuma, Witness, S3 backups & state | Separate DMZ/Core VCN subnets; public `:22` closed |
| **Key Recovery & Drift CI** | GCP (`us-east1`) + GitHub | Cloud KMS recovery key (`~$0.06/mo`), GCS `tfstate` + archive, IPv6-only `e2-micro`, Billing → Discord relay, keyless WIF | IAM-only; zero static SA JSON keys |
| **Management Mesh** | Tailscale (`tag:infra`) | Private WireGuard access for SSH, Proxmox exporters, Prometheus `remote_write`, and Loki push | Non-expiring machine keys + OCI Bastion break-glass |
| **Home Compute** | Proxmox VE `9.1.1` (1 Mini PC) | 3-VM K3s cluster (`control-01`, `worker-01`, `worker-02`) reconciled by Flux CD v2 | Single physical host; outbound QUIC tunnels only |

---

## Main Trade-Offs

| Choice | What I Picked | What I Skipped | Why |
| :--- | :--- | :--- | :--- |
| **Home hardware** | Single Intel Core i5 Mini PC (~15W idle) | 3-node physical rack | Keeps power, heat, noise, and cost low; durability comes from offsite OCI backups instead of local RAID. |
| **Public ingress** | Cloudflare outbound QUIC tunnels | GCP `us-east1` WireGuard VM ([ADR-003](../adr/0003-cloud-vm-wireguard-relay.md)) | Cut ~500 ms trans-Atlantic hop and recurring static IPv4 charges; trade-off is relying on Cloudflare's edge. |
| **Observability** | Off-cluster on OCI Mumbai | In-cluster `kube-prometheus-stack` | Freed ~1.5 GiB RAM on the Mini PC and keeps alerts firing when home power or ISP drops. |
| **Secrets** | Dual-key SOPS (`age` + GCP KMS) | Self-hosted HashiCorp Vault | Saves >1 GiB RAM and unseal upkeep; `~$0.06/mo` KMS covers lost-key recovery. |
| **Edge Auth** | Cloudflare Access SSO (Terraform) | Self-hosted Keycloak | Uses 0 MB RAM on the Mini PC and stops unauthenticated traffic before the home tunnel. |

---

## Honest Limits

1. **Single physical home host:** A motherboard or PSU failure takes down every K3s VM until hardware is replaced or rebuilt ([DR Scenario 04](../runbooks/dr-scenarios/04-proxmox-nvme-rebuild.md)).
2. **Aging SATA HDD:** Used strictly as regenerable local `vzdump` cache; all live PVCs live on healthy NVMe.
3. **Not literally zero-cost:** GCP Cloud KMS costs `~$0.06/month`, alongside domain renewal, electricity, and owned hardware.
4. **Outbound egress:** Pod-initiated outbound traffic exits via residential CGNAT rather than a single-VPS egress proxy ([ADR-006](../adr/0006-cloudflare-zero-trust-tunnels.md)).
