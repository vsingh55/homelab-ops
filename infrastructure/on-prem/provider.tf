terraform {
  required_version = ">= 1.5.0"
  required_providers {
    proxmox = {
      source  = "bpg/proxmox"
      version = "~> 0.127"
    }
  }
}

provider "proxmox" {
  endpoint  = var.proxmox_api_url
  api_token = "${var.proxmox_api_token_id}=${var.proxmox_api_token_secret}"

  # Verified TLS enforced (Phase 6.1): use ACME cert on pve.vijaysingh.cloud or set
  # SSL_CERT_FILE=/path/to/pve-root-ca.pem locally. Never bypass TLS verification.
  insecure = false
}
