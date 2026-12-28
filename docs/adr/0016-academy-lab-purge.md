# ADR-016: Purge Academy / Lab Zone Post-Certification

- **Status:** Accepted (Completed)
- **Date:** September 2026

## Context
During CKA and *Kubernetes The Hard Way* prep, five lab VMs/LXCs (`gateway`, `jumpbox`, `server`, `node-0`, `node-1`) consumed ~7.5 GiB of defined RAM and ~40 GB of NVMe, requiring a custom `manage_lab.yml` toggle script to avoid host OOM crashes.

## Decision
After passing certification, destroy all five lab guests, remove `module "gateway"`, `module "k8s_cluster"`, and `manage_lab.yml`, and dedicate the freed host RAM and NVMe exclusively to the K3s cluster (initially single VM 500, now the 3-VM cluster in [ADR-001](0001-proxmox-virtualization.md)).

## Consequences
- **Good:** Freed ~40 GB NVMe and removed dead Terraform/Ansible code and accidental OOM risk.
- **Trade-offs & Limits:** Future multi-node sandboxes must be re-provisioned from Git history or fresh IaC.

## Related
[ADR-001](0001-proxmox-virtualization.md), [ADR-015](0015-retire-ops-center-vm.md)
