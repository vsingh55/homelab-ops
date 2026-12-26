# ==============================================================================
# Cloudflare Access Zero-Trust Edge SSO (Locked Decision #14 — 0 MB local RAM)
# Protects private UIs across BOTH home K3s and OCI (telemetry.vijaysingh.cloud).
# Keeps docs.vijaysingh.cloud, status.vijaysingh.cloud & platform.vijaysingh.cloud PUBLIC.
#
# Guardrails:
# 1. Explicit bypass on hooks.vijaysingh.cloud/webhook/* & /webhook-test/*
#    (validate webhook secret/HMAC inside n8n!).
# 2. Break-glass access stays independent of Cloudflare Access:
#    Tailscale SSH + OCI Bastion + offline Cloudflare 2FA recovery codes.
# 3. Internal K8s NetworkPolicy & RBAC remain enforced (defense-in-depth).
# ==============================================================================

locals {
  protected_apps = {
    hub       = { name = "Homelab Command Center (Homepage)", subdomain = "hub" }
    telemetry = { name = "Grafana Observability (OCI)", subdomain = "telemetry" }
    ocr       = { name = "Paperless-ngx OCR", subdomain = "ocr" }
    books     = { name = "Kavita (BookOrbit)", subdomain = "books" }
    rss       = { name = "Miniflux RSS", subdomain = "rss" }
    links     = { name = "Linkding Bookmarks", subdomain = "links" }
    health    = { name = "Ryot Health & Fitness", subdomain = "health" }
    hooks     = { name = "n8n Editor UI", subdomain = "hooks" }
  }
}

resource "cloudflare_zero_trust_access_application" "ui" {
  for_each                   = local.protected_apps
  account_id                 = var.cloudflare_account_id
  name                       = each.value.name
  domain                     = "${each.value.subdomain}.${var.domain}"
  type                       = "self_hosted"
  session_duration           = var.session_duration
  auto_redirect_to_identity  = true
  http_only_cookie_attribute = true
  enable_binding_cookie      = true
}

resource "cloudflare_zero_trust_access_policy" "admin_allow" {
  for_each       = cloudflare_zero_trust_access_application.ui
  account_id     = var.cloudflare_account_id
  application_id = each.value.id
  name           = "Allow Admin Email SSO"
  precedence     = 1
  decision       = "allow"

  include {
    email = var.allowed_admin_emails
  }
}

# Explicit bypass for n8n inbound webhooks (enforced via webhook signature/secret in n8n)
resource "cloudflare_zero_trust_access_application" "n8n_webhooks_bypass" {
  account_id       = var.cloudflare_account_id
  name             = "n8n Webhook Bypass"
  domain           = "hooks.${var.domain}/webhook*"
  type             = "self_hosted"
  session_duration = "1h"
}

resource "cloudflare_zero_trust_access_policy" "n8n_webhooks_public" {
  account_id     = var.cloudflare_account_id
  application_id = cloudflare_zero_trust_access_application.n8n_webhooks_bypass.id
  name           = "Bypass SSO for Webhook Callbacks"
  precedence     = 1
  decision       = "bypass"

  include {
    everyone = true
  }
}
