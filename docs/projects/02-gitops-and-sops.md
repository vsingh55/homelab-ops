# Case Study: GitOps Delivery & Dual-Key SOPS Secrets

- **Related ADRs:** [ADR-004](../adr/0004-in-memory-vault-hydration.md), [ADR-007](../adr/0007-flux-cd-gitops.md), [ADR-008](../adr/0008-sops-dual-key-secrets.md)
- **Code paths:** `kubernetes/bootstrap/`, `.sops.yaml`, `.github/workflows/`, `.github/renovate.json5`

![GitOps Delivery, CI Gates & Dual-Key SOPS Pipeline](../diagrams/gitops-sops-pipeline.svg)

---

## Problem
Running `kubectl apply` directly from a laptop creates drift between Git and live state, while self-hosting HashiCorp Vault eats >1 GiB RAM on a 16 GB Mini PC. On the flip side, relying on one local `age` private key leaves zero recovery path if that key is lost.

## What Runs Now
1. **Flux CD v2 (`1m` poll / `10m` apply):** Pulls the public repo over HTTPS (no SSH deploy key needed) and applies `flux-system` → `platform` → `apps` with `prune: true` and `dependsOn` ordering.
2. **PR enforcement (`protect-main` Ruleset):** Direct pushes to `main` are blocked. Required CI checks run SHA-pinned `node24` GitHub Actions:
   - `Gitleaks v3.0.0` secret scanning
   - `validate.yml`: encrypted `*.enc.yaml` verification, `kustomize` + `kubeconform`, `terraform fmt/validate`, `promtool check rules`, `yamllint`, `test_data_diode.py`, and `generate-repo-docs.py --check`
3. **Dual-key SOPS (`8/8` files):** `.sops.yaml` encrypts only `data` / `stringData` values to both:
   - **`age`** (in-cluster `flux-system/sops-age`, zero runtime cloud dependency)
   - **GCP Cloud KMS (`us-east1`, `~$0.06/mo`)** for disaster recovery if the local `age` key is lost
4. **Nightly drift detection:** Keyless GCP Workload Identity Federation (WIF) runs a read-only Terraform plan against versioned GCS state (`homelab-vijay-tfstate`) with zero static service-account JSON keys.
5. **Renovate guardrails:** `3-day` minimum release age quarantine, weekly grouped patch PRs, isolated minor PRs, SHA-pinned digests across Docker/Helm/Actions/Terraform, and major version freezes on Postgres/CNPG.

---

## Verified Checks & Lesson Learned
- **KMS-only decryption test:** All **`8/8`** `*.enc.yaml` files decrypted cleanly with `SOPS_AGE_KEY_FILE=/dev/null`.
- **Parent-reconcile race caught in practice:** During a temporary CNPG backup test, suspending only child `platform` let parent `flux-system` re-apply `bootstrap/platform.yaml`, clearing `suspend: true` and reverting a live patch mid-backup. Lesson: always suspend **both** parent `flux-system` and child `platform`/`apps` before temporary live debugging.
