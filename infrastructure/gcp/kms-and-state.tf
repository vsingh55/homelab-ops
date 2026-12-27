# ==============================================================================
# Dual-Key SOPS (GCP Cloud KMS), Off-OCI Terraform State (5 GB US GCS),
# Billing Budget Alert Pub/Sub Topic, and Read-Only WIF Drift IAM
# Locked Decisions: #4 (GCP KMS ~$0.06/mo) & #17 (keep 5 GB GCS + budget alarm)
# ==============================================================================

resource "google_project_service" "kms" {
  service            = "cloudkms.googleapis.com"
  disable_on_destroy = false
}

resource "google_project_service" "pubsub" {
  service            = "pubsub.googleapis.com"
  disable_on_destroy = false
}

resource "google_project_service" "billingbudgets" {
  service            = "billingbudgets.googleapis.com"
  disable_on_destroy = false
}

# 5 GB Always-Free US regional GCS bucket for separated Terraform remote state
resource "google_storage_bucket" "tfstate" {
  name                        = "${var.gcp_project_id}-tfstate"
  location                    = var.gcp_region # us-east1 (Always-Free eligible)
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  versioning {
    enabled = true
  }

  lifecycle_rule {
    condition {
      num_newer_versions = 5
    }
    action {
      type = "Delete"
    }
  }
}

# Dual-Key SOPS Cloud KMS KeyRing & CryptoKey (~$0.06/mo per active version)
resource "google_kms_key_ring" "sops" {
  name     = "homelab-sops"
  location = var.gcp_region

  depends_on = [google_project_service.kms]
}

resource "google_kms_crypto_key" "sops_key" {
  name            = "sops-master"
  key_ring        = google_kms_key_ring.sops.id
  rotation_period = "7776000s" # 90 days automatic rotation
  purpose         = "ENCRYPT_DECRYPT"

  lifecycle {
    prevent_destroy = true
  }
}

# Pub/Sub topic for GCP Cloud Billing Budget alerts (wired to Discord relay)
resource "google_pubsub_topic" "billing_alerts" {
  name       = "homelab-billing-alerts"
  depends_on = [google_project_service.pubsub]
}

# Minimal read-only IAM for GitHub Actions nightly terraform-drift.yml via WIF
resource "google_project_iam_member" "ci_viewer" {
  project = var.gcp_project_id
  role    = "roles/viewer"
  member  = "serviceAccount:${google_service_account.github_actions_sa.email}"
}

# Read-only IAM visibility so `terraform plan` can refresh bucket/SA/secret IAM bindings
resource "google_project_iam_member" "ci_security_reviewer" {
  project = var.gcp_project_id
  role    = "roles/iam.securityReviewer"
  member  = "serviceAccount:${google_service_account.github_actions_sa.email}"
}

resource "google_storage_bucket_iam_member" "ci_tfstate_reader" {
  bucket = google_storage_bucket.tfstate.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.github_actions_sa.email}"
}

output "sops_kms_resource_id" {
  description = "GCP Cloud KMS resource ID for .sops.yaml gcp_kms recipient."
  value       = google_kms_crypto_key.sops_key.id
}

output "tfstate_bucket_name" {
  description = "5 GB Always-Free US GCS bucket for Terraform remote state."
  value       = google_storage_bucket.tfstate.name
}

output "billing_alerts_topic" {
  description = "Pub/Sub topic receiving GCP Billing Budget notifications."
  value       = google_pubsub_topic.billing_alerts.id
}
