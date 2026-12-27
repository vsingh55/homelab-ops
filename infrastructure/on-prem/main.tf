# ==============================================================================
# Homelab-Ops: On-Premises Production Infrastructure (bpg/proxmox, TLS verified)
# Live 3-VM K3s cluster (enable_multinode = true). Legacy single-node VM 500
# (k3s-prod) was retired after Phase 6.3 cutover & DR verification.
# ==============================================================================

# Locked Phase 6.3 RAM Split (15,360 MiB / 15,869 MiB usable host RAM):
#   - pve host:       ~3,069 MiB (99-pve-fencing.conf, zstd=1)
#   - k3s-control-01:  3,072 MiB (SQLite, NoSchedule taint)
#   - k3s-worker-01:   4,864 MiB (CNPG standby, cloudflared #1, traefik #1, light apps)
#   - k3s-worker-02:   4,864 MiB (CNPG primary, OCR, n8n, BookOrbit, cloudflared #2, traefik #2)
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
