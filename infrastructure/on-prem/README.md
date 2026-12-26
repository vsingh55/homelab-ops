# On-Premise Infrastructure as Code (Terraform)

Declarative Proxmox VE 9 VM definitions using **OCI Object Storage** (S3-compatible) as the remote state backend (`homelab-terraform-state`).

## Structure
* **`main.tf`** — Provisioned VM definitions on Proxmox VE 9 (`k3s-prod`, transitioning to 3-VM `1 CP + 2 Workers` in Phase 6).
* **`modules/compute/vm/`** — Reusable QEMU VM module.
* **`provider.tf`** — Proxmox provider configuration (`Telmate/proxmox` currently; migrating to `bpg/proxmox` with verified TLS in Phase 6.1).
* **`backend.tf`** — Remote S3 backend pointing to OCI Object Storage (no static creds in Git).
* **`variables.tf` / `outputs.tf`** — Input variable declarations and outputs.
* **`Taskfile.yaml`** — Wrapper tasks that handle ephemeral decrypted tfvars safely (`trap ... EXIT`).
* **`backend.conf.example` / `terraform.tfvars.example`** — Templates for gitignored local configs (`backend.conf`, `terraform.tfvars`).

## Workflows
```bash
terraform init -backend-config=backend.conf
terraform plan -var-file="terraform.tfvars"
terraform apply -var-file="terraform.tfvars"
```

## State Lock Recovery
State is versioned in the private OCI Object Storage bucket `homelab-terraform-state`. If a lock is ever left behind by an interrupted run:
```bash
terraform force-unlock <LOCK_ID>
```
