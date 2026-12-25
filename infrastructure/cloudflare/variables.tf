variable "cloudflare_api_token" {
  description = "Scoped Cloudflare API token (Access: Apps and Policies Edit, Zone Read)."
  type        = string
  sensitive   = true
}

variable "cloudflare_account_id" {
  description = "Cloudflare Account ID."
  type        = string
}

variable "cloudflare_zone_id" {
  description = "Cloudflare Zone ID for vijaysingh.cloud."
  type        = string
}

variable "domain" {
  description = "Base domain name."
  type        = string
  default     = "vijaysingh.cloud"
}

variable "allowed_admin_emails" {
  description = "Email addresses allowed through Cloudflare Access SSO."
  type        = list(string)
}

variable "session_duration" {
  description = "SSO session duration."
  type        = string
  default     = "24h"
}
