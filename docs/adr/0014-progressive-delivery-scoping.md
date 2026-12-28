# ADR-014: Skip Canary Controllers (Flagger) for Small Workloads

- **Status:** Accepted
- **Date:** September 2026

## Context
Most apps in this homelab run 1 replica (`n8n`, `paperless`, `bookorbit`, `miniflux`, `linkding`, `ryot`), while HA infrastructure (`cloudflared`, `traefik`, `postgres-ha`) runs 2 replicas with rolling updates and readiness probes. Adding Flagger would add controller overhead and duplicated canary pods with little benefit.

## Decision
Defer Flagger canary delivery:
- Use standard Kubernetes `RollingUpdate` with readiness/liveness probes (`cloudflared` and `traefik` use `maxUnavailable: 1, maxSurge: 0` across 2 workers).
- Roll back bad changes via `git revert` + Flux reconciliation.
- Revisit canary tooling only if a service grows to ≥3 replicas with high external traffic.

## Consequences
- **Good:** Saves ~300 MiB RAM and keeps manifests easy to read and debug.
- **Trade-offs & Limits:** Single-replica app rollouts do not do percentage-based traffic shifting.

## Related
[ADR-007](0007-flux-cd-gitops.md)
