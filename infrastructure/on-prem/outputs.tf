output "k3s_prod_ip" {
  description = "Production Cluster VM IPv4"
  value       = module.k3s_prod.ipv4_address
}

output "k3s_multinode_ips" {
  description = "Phase 6.3 multi-node VM IPv4 map (empty until enable_multinode = true)"
  value       = { for name, m in module.k3s_multinode : name => m.ipv4_address }
}
