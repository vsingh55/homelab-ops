# ==============================================================================
# OCI Object Storage (Phase 3 / Phase 6.2 IaC Codification)
# Declares the 3 private Always-Free buckets (< 20 GB combined) & 14d lifecycle
# rules so live state matches Git 100%.
#
# Existing live buckets — run `terraform import` BEFORE first `terraform apply`:
#   NS=$(oci os ns get --query data --raw-output)
#   terraform -chdir=infrastructure/oci import oci_objectstorage_bucket.homelab_backups        "n/${NS}/b/homelab-backups"
#   terraform -chdir=infrastructure/oci import oci_objectstorage_bucket.homelab_cnpg_immutable "n/${NS}/b/homelab-cnpg-immutable"
#   terraform -chdir=infrastructure/oci import oci_objectstorage_bucket.homelab_terraform_state "n/${NS}/b/homelab-terraform-state"
# ==============================================================================

data "oci_objectstorage_namespace" "tenancy" {}

locals {
  backup_lifecycle_buckets = {
    homelab_backups        = "homelab-backups"
    homelab_cnpg_immutable = "homelab-cnpg-immutable"
  }
}

resource "oci_objectstorage_bucket" "homelab_backups" {
  compartment_id = var.compartment_id
  namespace      = data.oci_objectstorage_namespace.tenancy.namespace
  name           = "homelab-backups"
  access_type    = "NoPublicAccess"
  storage_tier   = "Standard"
  versioning     = "Enabled"
}

resource "oci_objectstorage_bucket" "homelab_cnpg_immutable" {
  compartment_id = var.compartment_id
  namespace      = data.oci_objectstorage_namespace.tenancy.namespace
  name           = "homelab-cnpg-immutable"
  access_type    = "NoPublicAccess"
  storage_tier   = "Standard"
  versioning     = "Enabled"
}

resource "oci_objectstorage_bucket" "homelab_terraform_state" {
  compartment_id = var.compartment_id
  namespace      = data.oci_objectstorage_namespace.tenancy.namespace
  name           = "homelab-terraform-state"
  access_type    = "NoPublicAccess"
  storage_tier   = "Standard"
  versioning     = "Enabled"
}

resource "oci_objectstorage_object_lifecycle_policy" "backup_retention" {
  for_each  = local.backup_lifecycle_buckets
  namespace = data.oci_objectstorage_namespace.tenancy.namespace
  bucket    = each.value

  rules {
    name        = "expire-previous-versions-14d"
    action      = "DELETE"
    is_enabled  = true
    target      = "previous-object-versions"
    time_amount = 14
    time_unit   = "DAYS"
  }

  depends_on = [
    oci_objectstorage_bucket.homelab_backups,
    oci_objectstorage_bucket.homelab_cnpg_immutable,
  ]
}
