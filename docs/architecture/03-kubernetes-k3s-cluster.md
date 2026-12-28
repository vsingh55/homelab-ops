# 03. K3s Cluster Architecture

The cluster runs **K3s `v1.33.6+k3s1`** across three Ubuntu 24.04 VMs on Proxmox VE 9, managed declaratively by **Flux CD v2** (public HTTPS `GitRepository` polled every `1m`, `Kustomization` reconciled every `10m`, `prune: true`).

![Proxmox VE 9 3-VM K3s topology](../diagrams/k3s-3vm-topology.svg)

---

## Node Roles

| Node | VM | Spec | Key Traits |
| :--- | :--- | :--- | :--- |
| **`k3s-control-01`** | VM 501 | `2 vCPU`, `3,072 MiB`, `20 GB` thin NVMe | Embedded SQLite (saves ~500 MiB vs etcd), tainted `CriticalAddonsOnly=true:NoSchedule`, `eviction-hard=memory.available<250Mi` |
| **`k3s-worker-01`** | VM 502 | `2 vCPU`, `4,864 MiB`, `30 GB` thin NVMe | Runs `cloudflared #1`, `traefik #1`, `postgres-ha` peer, `homepage`, `miniflux`, `linkding`, `ryot`, `prom-agent`, `kwatch` |
| **`k3s-worker-02`** | VM 503 | `2 vCPU`, `4,864 MiB`, `30 GB` thin NVMe | Runs `cloudflared #2`, `traefik #2`, `postgres-ha` peer, `n8n`, `paperless-ngx` + Redis, `bookorbit` (Kavita) |

> **Why HA pods matter even on one physical box:** `cloudflared` (`2/2`), `traefik` (`2/2`), and `postgres-ha` (`2/2`) use `required` `podAntiAffinity` across both workers with `maxUnavailable: 1, maxSurge: 0` (for ingress) so draining one worker for Ubuntu kernel updates keeps web apps and Postgres online without downtime. They do **not** protect against losing the physical Mini PC.

---

## Core Components

- **CNI:** Flannel (default K3s overlay).
- **Ingress:** Traefik (`2/2` workers only, `dashboard: false`, `persistence: false`) receiving internal HTTP `:80` from `cloudflared` (`2/2`).
- **Database:** CloudNativePG (`chart 0.29.2`, operator `1.30.2`) running `postgres-ha` (`2/2`) with dedicated DBs/roles for `n8n`, `paperless`, `miniflux`, and `ryot`.
- **Storage:** Rancher `local-path` on healthy NVMe for every active PVC.
- **Monitoring agents:** Lean `prometheus-agent` (`remote_write`), `kube-state-metrics`, `node-exporter`, and `fluent-bit` (drops `/healthz` and `/ready`) shipping over Tailscale to OCI Mumbai.
- **Notifications:** `flux-notifications` + `kwatch` post sync and pod-crash events to Discord `#ops-info` / `#alerts-critical`.
- **Docs:** Moved off K3s to Cloudflare Pages (`docs-pages.yml`), removing `KUBECONFIG` secrets from GitHub Actions.

---

## GitOps Delivery Flow

![GitOps Delivery, CI Gates & Dual-Key SOPS Pipeline](../diagrams/gitops-sops-pipeline.svg)

---

## Workload Fleet (Auto-Generated)

<!-- BEGIN_AUTO:APP_FLEET -->
| Component | Namespace | Pinned Image | Public Hostname | StorageClass |
| :--- | :--- | :--- | :--- | :--- |
| `apps/audiobookshelf` | `media` | `ghcr.io/advplyr/audiobookshelf:3.0.1@sha256:75bb72d40f0b…` | `audio.vijaysingh.cloud` | `local-path` |
| `apps/bookorbit` | `media` | `docker.io/jvmilazz0/kavita:0.9.1@sha256:31181a32f0dd…` | `books.vijaysingh.cloud` | `local-path` |
| `apps/jellyfin` | `media` | `docker.io/jellyfin/jellyfin:12.4@sha256:fea863d0cd9e…` | `media.vijaysingh.cloud` | `local-path`, `static-nfs` |
| `apps/linkding` | `productivity` | `docker.io/sissbruecker/linkding:1.47.0@sha256:e35cb50e0581…` | `links.vijaysingh.cloud` | `local-path` |
| `apps/miniflux` | `productivity` | `docker.io/miniflux/miniflux:2.3.7@sha256:7dee4a95e5b8…` | `rss.vijaysingh.cloud` | — |
| `apps/n8n` | `automation` | `docker.io/n8nio/n8n:2.41.6@sha256:87e0bab2c931…` | `hooks.vijaysingh.cloud` | `local-path` |
| `apps/paperless` | `documents` | `docker.io/library/redis:7.4.11-alpine@sha256:858f009f9709…`<br>`ghcr.io/paperless-ngx/paperless-ngx:3.5.1@sha256:8508853b8a0f…` | `ocr.vijaysingh.cloud` | `local-path` |
| `apps/ryot` | `health` | `ghcr.io/ignisda/ryot:v10.7.1@sha256:9c3fd6f34fe3…` | `health.vijaysingh.cloud` | `local-path` |
| `platform/cloudflared` | `cloudflared` | `docker.io/cloudflare/cloudflared:2026.12.2@sha256:1984c699f486…` | — | — |
| `platform/flux-notifications` | `cnpg-system`, `flux-system` | *(Helm/CRD)* | — | — |
| `platform/homepage` | `platform` | `ghcr.io/gethomepage/homepage:v2.9.1@sha256:62d91aa40aaa…` | `hub.vijaysingh.cloud` | — |
| `platform/kwatch` | `kwatch` | `ghcr.io/abahmed/kwatch:v0.10.5@sha256:99db6a2cd103…` | — | — |
| `platform/monitoring-agent` | `monitoring-agent` | `cr.fluentbit.io/fluent/fluent-bit:3.2.8`<br>`prom/node-exporter:v1.9.0` | — | — |
| `platform/postgres-operator` | `database`, `flux-system` | *(Helm/CRD)* | — | — |
<!-- END_AUTO:APP_FLEET -->
