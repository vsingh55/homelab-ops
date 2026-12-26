# ==============================================================================
# GCP Cold Archive Bucket & Billing Relay IAM (Phase 5/6.2 IaC Codification)
# Declares the live resources created via gcloud so Git matches cloud state.
# NOTE: Secret payload for `discord-warning-webhook` is NEVER stored in Git.
#
# Import existing live resources BEFORE first `terraform apply`:
#   terraform -chdir=infrastructure/gcp import google_storage_bucket.cold_archive homelab-vijay-archive
#   terraform -chdir=infrastructure/gcp import google_service_account.billing_alert projects/homelab-vijay/serviceAccounts/billing-alert-sa@homelab-vijay.iam.gserviceaccount.com
#   terraform -chdir=infrastructure/gcp import google_secret_manager_secret.discord_warning_webhook projects/homelab-vijay/secrets/discord-warning-webhook
# ==============================================================================

resource "google_project_service" "billing_relay_apis" {
  for_each = toset([
    "iam.googleapis.com",
    "secretmanager.googleapis.com",
    "cloudfunctions.googleapis.com",
    "cloudbuild.googleapis.com",
    "eventarc.googleapis.com",
    "run.googleapis.com",
  ])
  project            = var.gcp_project_id
  service            = each.value
  disable_on_destroy = false
}

# Single-region us-east1 STANDARD stays 100% inside GCP 5 GB Always-Free cap
resource "google_storage_bucket" "cold_archive" {
  name                        = "${var.gcp_project_id}-archive"
  project                     = var.gcp_project_id
  location                    = "US-EAST1"
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
}

resource "google_service_account" "billing_alert" {
  project      = var.gcp_project_id
  account_id   = "billing-alert-sa"
  display_name = "GCP Billing Alert to Discord Relay"
  depends_on   = [google_project_service.billing_relay_apis]
}

resource "google_secret_manager_secret" "discord_warning_webhook" {
  project   = var.gcp_project_id
  secret_id = "discord-warning-webhook"

  replication {
    auto {}
  }

  depends_on = [google_project_service.billing_relay_apis]
}

resource "google_secret_manager_secret_iam_member" "billing_alert_secret_access" {
  project   = var.gcp_project_id
  secret_id = google_secret_manager_secret.discord_warning_webhook.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.billing_alert.email}"
}

resource "google_project_iam_member" "billing_alert_eventarc" {
  project = var.gcp_project_id
  role    = "roles/eventarc.eventReceiver"
  member  = "serviceAccount:${google_service_account.billing_alert.email}"
}

# Required so Pub/Sub's service agent can mint OIDC tokens for private Gen2 Cloud Run push
resource "google_service_account_iam_member" "pubsub_token_creator" {
  service_account_id = google_service_account.billing_alert.name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-pubsub.iam.gserviceaccount.com"
}

data "google_project" "current" {
  project_id = var.gcp_project_id
}
