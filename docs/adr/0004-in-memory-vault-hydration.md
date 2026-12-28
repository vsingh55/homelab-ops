# ADR-004: Encrypted Terraform Variables via Vault / Taskfile Wrapper

- **Status:** Accepted (Updated in v4.0 — `.j2` templates replaced)
- **Date:** December 2025 (Updated December 2026)

## Context
Terraform needs API tokens and credentials at plan/apply time, but plaintext `terraform.tfvars` files must never be committed to Git. Hosting HashiCorp Vault on a 16 GB Mini PC wastes >1 GiB RAM and adds unseal upkeep.

## Decision
Keep secrets encrypted at rest and never commit plaintext `terraform.tfvars`:
- **Historical (v1–v2):** Ansible Vault + `hydrate_infra.yml` rendered `terraform.tfvars.j2` just-in-time.
- **Current (v4.0):** Replaced `.j2` templates and `hydrate_infra.yml` with static `terraform.tfvars.example` templates, gitignored local `terraform.tfvars`, and an `infrastructure/on-prem/Taskfile.yaml` wrapper that writes ephemeral decrypted files cleaned up on exit. All Kubernetes secrets moved to SOPS ([ADR-008](0008-sops-dual-key-secrets.md)).

## Consequences
- **Good:** Zero extra server RAM and no plaintext credentials in Git history.
- **Trade-offs & Limits:** Operators need local secret access (Vault pass / SOPS key / KMS) to apply Terraform from a workstation. Nightly CI drift checks use keyless GCP WIF instead of static keys.

## Related
[ADR-008](0008-sops-dual-key-secrets.md)
