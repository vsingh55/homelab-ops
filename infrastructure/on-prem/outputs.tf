output "k3s_multinode_ips" {
  description = "Live 3-VM multi-node K3s IPv4 map"
  value       = { for name, m in module.k3s_multinode : name => m.ipv4_address }
}
