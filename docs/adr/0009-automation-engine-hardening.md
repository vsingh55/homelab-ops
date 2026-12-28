# ADR-009: Hardening the Automation Engine (`n8n`)

- **Status:** Accepted
- **Date:** September 2026

## Context
Earlier versions of `n8n` ran with `hostNetwork: true`, a root `initContainer`, `child_process` enabled, and an SSH key mounted to run scripts on Proxmox with `StrictHostKeyChecking=no`. Because `n8n` receives public webhooks, any RCE inside a workflow risked compromising the hypervisor.

## Decision
Isolate `n8n` from host access and run it as an unprivileged pod:
- Remove `hostNetwork: true` and all mounted host SSH keys.
- Run non-root (`UID/GID 1000`, `fsGroup: 1000`, `allowPrivilegeEscalation: false`).
- Enforce Kubernetes `NetworkPolicy` allowing ingress only from Traefik and egress to CNPG (`cnpg.io/cluster: postgres-ha`) and DNS.
- Keep `hooks.vijaysingh.cloud` UI behind Cloudflare Access SSO, bypassing SSO only on `/webhook/*` and `/webhook-test/*` (protected by app-level secret/signature checks inside `n8n`).

## Alternatives Considered
- **Restricted `sudoers` over mounted SSH key:** Still leaves a private host key inside an internet-facing container.

## Consequences
- **Good:** Breaks the direct path from public webhook to bare-metal root.
- **Trade-offs & Limits:** Workflows cannot run arbitrary shell commands on the Proxmox host directly.

## Related
[ADR-006](0006-cloudflare-zero-trust-tunnels.md), [ADR-007](0007-flux-cd-gitops.md), [ADR-010](0010-cloudnativepg-ha.md)
