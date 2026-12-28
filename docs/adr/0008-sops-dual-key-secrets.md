# ADR-008: Dual-Key SOPS Secrets (`age` + GCP Cloud KMS)

- **Status:** Accepted
- **Date:** September 2026 (Updated December 2026)

## Context
GitOps needs Kubernetes `Secret` manifests in Git, but plaintext credentials cannot be committed. At the same time, losing a single `age` private key would make every encrypted secret permanently unrecoverable.

## Decision
Use **Mozilla SOPS** encrypting only `data` / `stringData` values in `*.enc.yaml` files with **two recipients** (`.sops.yaml`):
1. **Primary key (`age`):** Stored in-cluster (`flux-system/sops-age`) and offline on the operator's password manager. Flux decrypts purely in-memory with zero cloud calls at runtime.
2. **Recovery key (GCP Cloud KMS, `us-east1`):** Allows full recovery even if the local `age` key is lost (verified with `SOPS_AGE_KEY_FILE=/dev/null` across all **8/8** `*.enc.yaml` files). Costs **~$0.06/month** per active key version.

CI enforces encryption on every PR (each `*.enc.yaml` must carry a `sops:` block), paired with `Gitleaks v3.0.0`.

## Alternatives Considered
- **Bitnami Sealed Secrets:** Produces opaque blobs that break readable Git diffs and cannot be edited locally offline.
- **External Secrets Operator + Vault/Cloud:** Extra server RAM or continuous runtime dependency on a cloud secret API.

## Consequences
- **Good:** Readable YAML diffs, zero plaintext in Git, offline-safe runtime decryption, and cloud-backed key recovery.
- **Trade-offs & Limits:** Small recurring KMS cost (`~$0.06/mo`); operators must install `sops` / `age` locally to edit secrets.

## Related
[ADR-004](0004-in-memory-vault-hydration.md), [ADR-007](0007-flux-cd-gitops.md)
