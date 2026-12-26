variable "target_node" { type = string }
variable "vm_name" { type = string }
variable "vmid" { type = number }
variable "template_id" { type = number }
variable "cores" { type = number }
variable "memory" { type = number }
variable "disk_size_gb" { type = number }
variable "storage_pool" {
  type    = string
  default = "local-lvm"
}
variable "agent_enabled" {
  type    = bool
  default = true
}
variable "ci_user" { type = string }
variable "ssh_key" { type = string }
variable "ip_address" { type = string }
variable "gateway_ip" { type = string }
variable "onboot" {
  type    = bool
  default = true
}
variable "data_disk_size_gb" {
  description = "Secondary data disk size in GB (0 disables scsi1)."
  type        = number
  default     = 0
}
variable "data_disk_storage" {
  description = "Proxmox Storage ID for the secondary disk."
  type        = string
  default     = "local-lvm"
}
variable "ssd" {
  description = "Expose scsi0 with SSD emulation flag."
  type        = bool
  default     = false
}
