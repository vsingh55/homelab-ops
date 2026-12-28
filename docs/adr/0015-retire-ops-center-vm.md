# ADR-015: Retire `ops-center` VM (Local MinIO & Jump Host)

- **Status:** Accepted (Completed)
- **Date:** September 2026

## Context
VM 900 (`ops-center`, `2 vCPU / 2 GiB RAM / 20 GB NVMe + 250 GB HDD`) existed only to run local MinIO for Terraform state, act as a Tailscale SSH jump host, and run a local Restic cron job. Storing state on the same physical Mini PC meant a host failure would lose state too, and Tailscale already connects the laptop directly to Proxmox and K3s.

## Decision
Delete `ops-center` completely:
1. Move on-prem and OCI Terraform state to **OCI Object Storage** (`homelab-terraform-state`, `ap-mumbai-1`). GCP state lives in **GCS** (`homelab-vijay-tfstate`, `us-east1`).
2. Run Ansible, Terraform, and `kubectl` directly from the operator workstation over Tailscale.
3. Send encrypted `restic` backups and CNPG WALs directly to OCI Object Storage ([ADR-011](0011-oci-observability-and-dr.md)).

## Consequences
- **Good:** Reclaimed `2 GiB` RAM, `2 vCPU`, and `270 GB` virtual disk while moving state off the Mini PC.
- **Trade-offs & Limits:** Running `terraform plan/apply` requires internet access to cloud state backends (running workloads are unaffected).

## Related
[ADR-001](0001-proxmox-virtualization.md), [ADR-005](0005-tailscale-mesh-overlay.md), [ADR-011](0011-oci-observability-and-dr.md)
