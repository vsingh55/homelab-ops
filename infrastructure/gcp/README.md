# GCP Infrastructure (`us-east1`)

Terraform configuration for the Google Cloud side of `homelab-ops` (project `homelab-vijay`). The legacy `asia-south1` WireGuard VPN relay and static public IPv4 were retired ([ADR-003](../../docs/adr/0003-cloud-vm-wireguard-relay.md) → [ADR-006](../../docs/adr/0006-cloudflare-zero-trust-tunnels.md)).

## What Lives Here

| File | Purpose |
| :--- | :--- |
| `kms-and-state.tf` | Cloud KMS key for dual-key SOPS recovery (`~$0.06/mo`) + versioned GCS `homelab-vijay-tfstate` backend |
| `billing-relay.tf` | Billing Budget → Pub/Sub → private IAM-authenticated Cloud Run relay → Discord `#alerts-warning` + cold archive bucket `homelab-vijay-archive` |
| `gar-wif.tf` | Keyless Workload Identity Federation (WIF) for nightly GitHub Actions Terraform drift checks |
| `compute.tf` & `network.tf` | Always-Free `e2-micro` (`us-east1`, **external IPv6-only**, no public IPv4 / Cloud NAT) accessed via IAP SSH |
| `backend.tf` | Remote state stored in GCS (`homelab-vijay-tfstate`) |

## Usage

```bash
gcloud auth login
gcloud auth application-default login
cd infrastructure/gcp
terraform init
terraform plan
```

> Copy `terraform.tfvars.example` to gitignored `terraform.tfvars` before applying locally. Never commit real credentials or `*.tfstate*` files.
