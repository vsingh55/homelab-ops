# Traefik Ingress Controller

Traefik runs as **`2/2` HA replicas** pinned strictly across `k3s-worker-01` and `k3s-worker-02` (`required` `podAntiAffinity`, `maxUnavailable: 1, maxSurge: 0`, `dashboard: false`, `persistence: false`) via `helm-chart-config.yaml` in `kube-system`.

| Setting | Value |
| :--- | :--- |
| **Namespace** | `kube-system` |
| **Entrypoint** | Internal `web` (`:80`) — TLS terminates at Cloudflare edge |
| **Service** | `traefik.kube-system.svc.cluster.local:80` |
| **Upstream** | `cloudflared` (`2/2` HA in `cloudflared` ns) |

Traffic flows: `Client → Cloudflare Edge (TLS/WAF/Access SSO) → outbound QUIC tunnel → cloudflared (2/2) → traefik (2/2) → App Pod`.

> `docs.vijaysingh.cloud` is hosted on Cloudflare Pages rather than inside K3s.
