data "oci_identity_availability_domains" "ads" {
  compartment_id = var.compartment_id
}

data "oci_core_images" "ubuntu" {
  compartment_id   = var.compartment_id
  operating_system = "Canonical Ubuntu"
  shape            = var.instance_shape
  sort_by          = "TIMECREATED"
  sort_order       = "DESC"
}

resource "oci_core_instance" "uptime_kuma" {
  availability_domain = data.oci_identity_availability_domains.ads.availability_domains[0].name
  compartment_id      = var.compartment_id
  display_name        = "oci-uptime-kuma"
  shape               = var.instance_shape

  dynamic "shape_config" {
    for_each = length(regexall(".*Flex.*", var.instance_shape)) > 0 ? [1] : []
    content {
      ocpus         = var.ocpus
      memory_in_gbs = var.memory_in_gbs
    }
  }

  create_vnic_details {
    subnet_id        = oci_core_subnet.homelab_public_subnet.id
    display_name     = "uptime-kuma-vnic"
    assign_public_ip = true
    hostname_label   = "uptime-kuma"
  }

  source_details {
    source_type             = "image"
    source_id               = data.oci_core_images.ubuntu.images[0].id
    boot_volume_size_in_gbs = var.boot_volume_size_in_gbs
  }

  metadata = {
    ssh_authorized_keys = file(pathexpand(var.ssh_public_key_path))
    user_data = base64encode(<<-EOF
      #!/usr/bin/env bash
      set -euo pipefail
      echo "Bootstrapping OCI Uptime Kuma instance..."
      apt-get update
      apt-get install -y ca-certificates curl gnupg ufw python3-apt
      ufw allow 22/tcp
      ufw allow 3001/tcp
      ufw --force enable
    EOF
    )
  }

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "Role"        = "monitoring"
    "ManagedBy"   = "Terraform"
  }

  lifecycle {
    ignore_changes = [
      source_details[0].source_id
    ]
  }
}

# ==============================================================================
# Full Always-Free Allocation (4 x 50 GB = 200 GB Block Storage exact, ₹0.00):
# - oci-uptime-kuma (existing E2.1.Micro #1, 50 GB boot) -> DMZ / Edge
# - oci-core-a1     (A1.Flex 2 OCPU / 12 GB, 50 GB boot + 50 GB oci-data-obs)
# - oci-witness     (E2.1.Micro #2, 50 GB boot) -> Witness / Secondary Probe
# ==============================================================================

data "oci_core_images" "ubuntu_a1" {
  compartment_id           = var.compartment_id
  operating_system         = "Canonical Ubuntu"
  operating_system_version = "24.04"
  shape                    = "VM.Standard.A1.Flex"
  sort_by                  = "TIMECREATED"
  sort_order               = "DESC"
}

data "oci_core_images" "ubuntu_micro" {
  compartment_id           = var.compartment_id
  operating_system         = "Canonical Ubuntu"
  operating_system_version = "24.04"
  shape                    = "VM.Standard.E2.1.Micro"
  sort_by                  = "TIMECREATED"
  sort_order               = "DESC"
}

locals {
  core_bootstrap_user_data = base64encode(<<-EOF
    #!/usr/bin/env bash
    set -euo pipefail
    export DEBIAN_FRONTEND=noninteractive
    apt-get update
    apt-get install -y ca-certificates curl gnupg ufw unattended-upgrades apt-listchanges python3-apt
    cat <<'CFG' > /etc/apt/apt.conf.d/52unattended-upgrades-local
    Unattended-Upgrade::Automatic-Reboot "false";
    Unattended-Upgrade::Remove-Unused-Dependencies "true";
    CFG
    ufw default deny incoming
    ufw default allow outgoing
    ufw allow 22/tcp
    ufw allow in on tailscale0 || true
    ufw --force enable
    curl -fsSL https://tailscale.com/install.sh | sh
  EOF
  )
}

resource "oci_core_instance" "core_a1" {
  count               = var.enable_core_a1 ? 1 : 0
  availability_domain = data.oci_identity_availability_domains.ads.availability_domains[0].name
  compartment_id      = var.compartment_id
  display_name        = "oci-core-a1"
  shape               = "VM.Standard.A1.Flex"

  shape_config {
    ocpus         = var.core_a1_ocpus
    memory_in_gbs = var.core_a1_memory_in_gbs
  }

  create_vnic_details {
    subnet_id        = oci_core_subnet.homelab_core_subnet.id
    nsg_ids          = [oci_core_network_security_group.core_nsg.id]
    display_name     = "core-a1-vnic"
    assign_public_ip = true
    hostname_label   = "oci-core-a1"
  }

  source_details {
    source_type             = "image"
    source_id               = data.oci_core_images.ubuntu_a1.images[0].id
    boot_volume_size_in_gbs = var.core_a1_boot_volume_gb
  }

  metadata = {
    ssh_authorized_keys = file(pathexpand(var.ssh_public_key_path))
    user_data           = local.core_bootstrap_user_data
  }

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "Role"        = "observability-core"
    "ManagedBy"   = "Terraform"
  }

  lifecycle {
    ignore_changes = [
      source_details[0].source_id,
      metadata["user_data"],
    ]
  }
}

resource "oci_core_volume" "data_obs" {
  count               = var.enable_core_a1 ? 1 : 0
  availability_domain = data.oci_identity_availability_domains.ads.availability_domains[0].name
  compartment_id      = var.compartment_id
  display_name        = "oci-data-obs"
  size_in_gbs         = var.data_obs_volume_gb
  vpus_per_gb         = 10

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "Role"        = "observability-storage"
    "ManagedBy"   = "Terraform"
  }
}

resource "oci_core_volume_attachment" "data_obs_attach" {
  count           = var.enable_core_a1 ? 1 : 0
  attachment_type = "paravirtualized"
  instance_id     = oci_core_instance.core_a1[0].id
  volume_id       = oci_core_volume.data_obs[0].id
  device          = "/dev/oracleoci/oraclevdb"
  display_name    = "oci-data-obs-attach"
}

resource "oci_core_instance" "witness" {
  count               = var.enable_witness ? 1 : 0
  availability_domain = data.oci_identity_availability_domains.ads.availability_domains[0].name
  compartment_id      = var.compartment_id
  display_name        = "oci-witness"
  shape               = "VM.Standard.E2.1.Micro"

  create_vnic_details {
    subnet_id        = oci_core_subnet.homelab_core_subnet.id
    nsg_ids          = [oci_core_network_security_group.core_nsg.id]
    display_name     = "witness-vnic"
    assign_public_ip = true
    hostname_label   = "oci-witness"
  }

  source_details {
    source_type             = "image"
    source_id               = data.oci_core_images.ubuntu_micro.images[0].id
    boot_volume_size_in_gbs = var.witness_boot_volume_gb
  }

  metadata = {
    ssh_authorized_keys = file(pathexpand(var.ssh_public_key_path))
    user_data           = local.core_bootstrap_user_data
  }

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "Role"        = "witness"
    "ManagedBy"   = "Terraform"
  }

  lifecycle {
    ignore_changes = [
      source_details[0].source_id,
      metadata["user_data"],
    ]
  }
}
