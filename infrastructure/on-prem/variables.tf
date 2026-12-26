# ==============================================
# Global Proxmox Settings
# ==============================================
variable "proxmox_api_url" {
  type        = string
  description = "The HTTPS endpoint for the Proxmox API (e.g. https://pve.vijaysingh.cloud:8006/)."
}

variable "proxmox_api_token_id" {
  type        = string
  description = "API Token ID (user@realm!tokenname)."
}

variable "proxmox_api_token_secret" {
  type        = string
  sensitive   = true
  description = "API Token Secret."
}

variable "target_node" {
  type        = string
  default     = "pve"
  description = "Target Proxmox Node Name."
}

# ==============================================
# Common Images & Auth
# ==============================================
variable "ci_user" {
  type    = string
  default = "devops"
}

variable "ssh_key" {
  type        = string
  description = "Public SSH Key for VM access (keep real keys in gitignored terraform.tfvars)."
}

variable "vm_template_id" {
  type        = number
  default     = 9000
  description = "Numeric VMID of the Ubuntu 24.04 cloud-init template on Proxmox."
}

variable "gateway_ip" {
  type        = string
  default     = "192.168.1.1"
  description = "Default LAN gateway IPv4 (override in gitignored terraform.tfvars)."
}

# ==============================================
# Resource Configurations
# ==============================================
variable "k3s_prod_config" {
  description = "Configuration for the existing single-node Production K3s VM (vmid 500)."
  type = object({
    vmid      = number
    ip        = string
    cores     = number
    memory    = number
    disk_size = string
    onboot    = bool
  })
}

variable "enable_multinode" {
  description = "Enable Phase 6.3 3-VM K3s rollout (k3s-control-01 + 2 workers)."
  type        = bool
  default     = false
}

variable "multinode_vms" {
  description = "Phase 6.3 3-VM K3s topology (IPs supplied via gitignored terraform.tfvars)."
  type = map(object({
    vmid         = number
    ip           = string
    cores        = number
    memory       = number
    disk_size_gb = number
  }))
  default = {}
}
