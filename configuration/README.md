# Configuration Management (Ansible)

Day-2 host operations for `pve` (Proxmox VE `9.1.1`), the three K3s VMs (`k3s-control-01`, `k3s-worker-01`, `k3s-worker-02`), and OCI hosts — run directly from an operator laptop over Tailscale (no jump host).

## Directory Structure

```text
configuration/
├── ansible.cfg                  # Inventory and role paths
├── inventory/
│   ├── hosts.example.yml        # Sanitized example inventory
│   └── group_vars/              # Shared and host-group variables
├── playbooks/
│   ├── bootstrap.yml            # Initial Ubuntu VM packages and basics
│   ├── deploy_k3s_prod.yml      # K3s bootstrap reference
│   ├── deploy_traefik.yml       # Traefik helper reference
│   ├── deploy_uptime_kuma.yml   # OCI Uptime Kuma helper reference
│   └── sysadmin_maintenance.yml # Sequential patching, drain/uncordon, pruning, Discord report
└── roles/
    ├── certbot/                 # Legacy TLS role reference
    └── traefik/                 # Traefik config helpers
```

> Legacy `ops-center`, `minio`, `wireguard`, `velero`, and `manage_lab.yml` roles/playbooks were removed during modernization (see [ADR-015](../docs/adr/0015-retire-ops-center-vm.md) and [ADR-016](../docs/adr/0016-academy-lab-purge.md)).

## Common Commands

```bash
# Verify Tailscale SSH reachability
ansible -m ping all

# Run coordinated patching (unattended-upgrades covers daily security patches)
ansible-playbook -i inventory/hosts.yml playbooks/sysadmin_maintenance.yml
```
