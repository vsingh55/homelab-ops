output "witness_external_ipv6" {
  description = "External IPv6 address of the free e2-micro witness VM (zero external IPv4)."
  value       = try(google_compute_instance.vpn_gateway.network_interface[0].ipv6_access_config[0].external_ipv6, null)
}

output "witness_internal_ip" {
  description = "Internal VPC IPv4 of the e2-micro witness VM (reachable via IAP SSH)."
  value       = google_compute_instance.vpn_gateway.network_interface[0].network_ip
}

# Outputs needed for GitHub Actions YAML
output "wif_provider_name" {
  value       = google_iam_workload_identity_pool_provider.github_provider.name
  description = "Add this to GitHub Secrets as WIF_PROVIDER"
}

output "service_account_email" {
  value       = google_service_account.github_actions_sa.email
  description = "Add this to GitHub Secrets as GCP_SA_EMAIL"
}