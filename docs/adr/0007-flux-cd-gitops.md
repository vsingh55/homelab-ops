# ADR-007: Pull-Based GitOps with Flux CD v2

- **Status:** Accepted
- **Date:** September 2026 (Updated December 2026)

## Context
Manual `kubectl apply` edits and push-only scripts caused live cluster drift and startup ordering bugs between platform operators and apps.

## Decision
Use **Flux CD v2** with a trunk-based repo layout (`main` protected by the `protect-main` GitHub Ruleset requiring `Gitleaks v3` + `validate` CI checks):
- `kubernetes/bootstrap/` — root sync definitions (public HTTPS `GitRepository`, **1m** poll; `Kustomization` apply every **10m**, `prune: true`).
- `kubernetes/platform/` — core services (`cloudflared`, `traefik`, `postgres-operator`, `homepage`, `monitoring-agent`, `flux-notifications`, `kwatch`).
- `kubernetes/apps/` — user workloads (`n8n`, `paperless`, `bookorbit`, `miniflux`, `linkding`, `ryot`), ordered with `dependsOn: [platform]`.
- All GitHub Actions are SHA-pinned to `node24` releases; container images are pinned by tag + SHA digest and updated via Renovate (`3-day` quarantine, DB majors frozen).

## Alternatives Considered
- **ArgoCD:** Richer UI, but uses ~600 MiB–1 GiB more RAM than Flux's controllers on a 16 GB host.
- **Push-based Ansible only:** Cannot continuously revert drift when nobody runs a playbook.

## Consequences
- **Good:** Git stays the single source of truth, rollbacks are `git revert`, and Flux uses ~120–150 MiB RAM.
- **Trade-offs & Limits:** Emergency live patches fight Flux unless **both** parent `flux-system` and child `platform`/`apps` Kustomizations are suspended first.

## Related
[ADR-008](0008-sops-dual-key-secrets.md), [ADR-014](0014-progressive-delivery-scoping.md)
