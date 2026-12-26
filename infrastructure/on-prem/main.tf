# ==============================================================================
# Homelab-Ops: On-Premises Production Infrastructure (bpg/proxmox, TLS verified)
# Single-node k3s-prod stays active by default (enable_multinode = false).
# Flip enable_multinode = true during the Phase 6.3 cutover window (see runbook
# docs/runbooks/04-phase-6-multinode-cutover.md).
# ==============================================================================

module "k3s_prod" {
  source = "./modules/compute/vm"

  target_node = var.target_node
  vm_name     = "k3s-prod"
  vmid        = var.k3s_prod_config.vmid
  template_id = var.vm_template_id

  cores             = var.k3s_prod_config.cores
  memory            = var.k3s_prod_config.memory
  disk_size_gb      = tonumber(replace(var.k3s_prod_config.disk_size, "G", ""))
  data_disk_size_gb = 500
  data_disk_storage = "backup-hdd"

  agent_enabled = true
  onboot        = var.k3s_prod_config.onboot

  ci_user    = var.ci_user
  ssh_key    = var.ssh_key
  ip_address = var.k3s_prod_config.ip
  gateway_ip = var.gateway_ip
}

# Locked Phase 6.3 RAM Split (15,360 MiB / 15,869 MiB usable host RAM):
#   - pve host:       2,560 MiB (99-pve-fencing.conf, zstd=1)
#   - k3s-control-01: 3,072 MiB (SQLite, NoSchedule taint)
#   - k3s-worker-01:  4,864 MiB (CNPG Primary, monitoring-agent, cloudflared #1, light apps)
#   - k3s-worker-02:  4,864 MiB (Paperless OCR, n8n, CNPG Standby, BookOrbit, cloudflared #2)
module "k3s_multinode" {
  for_each = var.enable_multinode ? var.multinode_vms : {}
  source   = "./modules/compute/vm"

  target_node = var.target_node
  vm_name     = each.key
  vmid        = each.value.vmid
  template_id = var.vm_template_id

  cores             = each.value.cores
  memory            = each.value.memory
  disk_size_gb      = each.value.disk_size_gb
  data_disk_size_gb = 0

  agent_enabled = true
  onboot        = true

  ci_user    = var.ci_user
  ssh_key    = var.ssh_key
  ip_address = each.value.ip
  gateway_ip = var.gateway_ip
}
