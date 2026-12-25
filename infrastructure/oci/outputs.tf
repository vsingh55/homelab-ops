output "instance_id" {
  description = "The OCID of the provisioned Uptime Kuma instance."
  value       = oci_core_instance.uptime_kuma.id
}

output "instance_public_ip" {
  description = "The public IPv4 address of the Uptime Kuma instance."
  value       = oci_core_instance.uptime_kuma.public_ip
}

output "instance_private_ip" {
  description = "The private IPv4 address within the VCN."
  value       = oci_core_instance.uptime_kuma.private_ip
}

output "uptime_kuma_dashboard_url" {
  description = "HTTPS URL for Uptime Kuma served through Caddy (raw port 3001 is closed)."
  value       = "https://status.vijaysingh.cloud"
}

output "ssh_command" {
  description = "Convenience SSH command to connect to the OCI DMZ/Uptime Kuma instance."
  value       = "ssh ubuntu@${oci_core_instance.uptime_kuma.public_ip}"
}

output "core_a1_id" {
  description = "OCID of oci-core-a1 observability host."
  value       = try(oci_core_instance.core_a1[0].id, null)
}

output "core_a1_public_ip" {
  description = "Public IPv4 of oci-core-a1 (SSH bootstrap only; zero public telemetry ports)."
  value       = try(oci_core_instance.core_a1[0].public_ip, null)
}

output "core_a1_private_ip" {
  description = "Private VCN IPv4 of oci-core-a1."
  value       = try(oci_core_instance.core_a1[0].private_ip, null)
}

output "data_obs_volume_id" {
  description = "OCID of the decoupled 50 GB oci-data-obs Block Volume."
  value       = try(oci_core_volume.data_obs[0].id, null)
}

output "witness_public_ip" {
  description = "Public IPv4 of oci-witness (2nd E2.1.Micro)."
  value       = try(oci_core_instance.witness[0].public_ip, null)
}

output "witness_private_ip" {
  description = "Private VCN IPv4 of oci-witness."
  value       = try(oci_core_instance.witness[0].private_ip, null)
}
