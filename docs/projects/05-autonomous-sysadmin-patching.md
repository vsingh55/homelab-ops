# Case Study: Automated OS Patching & Renovate Guardrails

- **Related ADRs:** [ADR-001](../adr/0001-proxmox-virtualization.md), [ADR-007](../adr/0007-flux-cd-gitops.md), [ADR-010](../adr/0010-cloudnativepg-ha.md)
- **Code paths:** `configuration/playbooks/sysadmin_maintenance.yml`, `.github/renovate.json5`, `.github/workflows/renovate.yaml`

![GitOps Delivery, CI Gates & Dual-Key SOPS Pipeline](../diagrams/gitops-sops-pipeline.svg)

---

## Problem
Updating everything blindly with `:latest` tags or automatic reboots breaks apps when upstream releases have Day-0 bugs or one-way database migrations (`Paperless`, `Miniflux`, `Linkding`). Skipping updates entirely leaves known CVEs unpatched.

## Two-Part Approach

### 1. Host OS Patching (`unattended-upgrades` + Ansible)
- **`unattended-upgrades`:** Enabled on Proxmox, the three K3s VMs, and OCI hosts for security updates with **`Automatic-Reboot "false"`** so kernel reboots stay planned.
- **`configuration/playbooks/sysadmin_maintenance.yml`:** Used for coordinated maintenance windows:
  - Asserts root disk headroom before downloading packages
  - Runs non-interactive `apt` with `force-confdef,force-confold` so dpkg never hangs waiting for stdin
  - Checks `/var/run/reboot-required`, sequentially drains workers **without `--force`** (keeping `cloudflared 2/2`, `traefik 2/2`, and `postgres-ha 2/2` serving on the peer worker), handles `k3s-control-01` explicitly, reboots, uncordons, and verifies pod health
  - Prunes unused container images (`crictl rmi --prune`) and vacuums old systemd journal logs
  - Sends a summary embed to Discord `#ops-info`

### 2. Application & IaC Updates (Renovate + CI)
All container images, Helm charts, GitHub Actions (`node24`), and Terraform providers are pinned by version + SHA digest and updated via PRs:
- **3-day release quarantine (`minimumReleaseAge: "3 days"`):** Buffers Day-0 regressions and yanked tags.
- **SemVer grouping:** Patch bumps batch into a weekly PR; minor bumps open isolated review PRs; major bumps carry a `breaking-change` label.
- **Database major freeze:** PostgreSQL / Redis / CloudNativePG majors stay frozen (`major: { enabled: false }`) so schema/storage upgrades remain deliberate manual tasks.
- **CI gates:** Every Renovate PR must pass `Gitleaks v3.0.0`, `kubeconform`, `terraform fmt/validate`, `promtool`, `yamllint`, and auto-docs checks before merge.

---

## Honest Limits
- Single-replica apps (`n8n`, `paperless`, `bookorbit`, `miniflux`, `linkding`, `ryot`) still experience a brief restart while moving or upgrading during maintenance.
- `sysadmin_maintenance.yml` requires running from an operator workstation over Tailscale; it does not auto-reboot hosts unattended.
