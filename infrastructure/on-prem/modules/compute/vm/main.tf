terraform {
  required_providers {
    proxmox = {
      source = "bpg/proxmox"
    }
  }
}

resource "proxmox_virtual_environment_vm" "vm" {
  node_name     = var.target_node
  name          = var.vm_name
  vm_id         = var.vmid
  on_boot       = var.onboot
  started       = var.onboot
  scsi_hardware = "virtio-scsi-pci"

  clone {
    vm_id = var.template_id
    full  = true
  }

  agent {
    enabled = var.agent_enabled
  }

  cpu {
    cores = var.cores
    type  = "host"
  }

  memory {
    dedicated = var.memory
    floating  = 0 # Disable ballooning to prevent OOM deadlocks under K3s pressure
  }

  vga {
    type = "std"
  }

  network_device {
    bridge = "vmbr0"
    model  = "virtio"
  }

  disk {
    datastore_id = var.storage_pool
    interface    = "scsi0"
    size         = var.disk_size_gb
    discard      = "on"
    ssd          = var.ssd
    replicate    = false
  }

  dynamic "disk" {
    for_each = var.data_disk_size_gb > 0 ? [1] : []
    content {
      datastore_id = var.data_disk_storage
      interface    = "scsi1"
      size         = var.data_disk_size_gb
      backup       = false
      replicate    = false
    }
  }

  initialization {
    datastore_id = var.storage_pool

    ip_config {
      ipv4 {
        address = "${var.ip_address}/24"
        gateway = var.gateway_ip
      }
    }

    user_account {
      username = var.ci_user
      keys     = [trimspace(var.ssh_key)]
    }
  }

  lifecycle {
    # Ignore `clone` (absent in Proxmox API after creation; otherwise forces replacement),
    # existing cloud-init metadata, and tags/description managed outside bpg/proxmox.
    ignore_changes = [
      tags,
      clone,
      description,
      initialization,
      vga,
      cpu[0].flags,
      cpu[0].units,
      network_device[0].disconnected,
      network_device[0].mac_address,
    ]
  }
}
