resource "oci_core_vcn" "homelab_vcn" {
  compartment_id = var.compartment_id
  cidr_blocks    = ["10.10.0.0/16"]
  display_name   = "homelab-mumbai-vcn"
  dns_label      = "homelaboci"

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "ManagedBy"   = "Terraform"
  }
}

resource "oci_core_internet_gateway" "homelab_igw" {
  compartment_id = var.compartment_id
  vcn_id         = oci_core_vcn.homelab_vcn.id
  display_name   = "homelab-internet-gateway"
  enabled        = true

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "ManagedBy"   = "Terraform"
  }
}

resource "oci_core_default_route_table" "homelab_default_route" {
  manage_default_resource_id = oci_core_vcn.homelab_vcn.default_route_table_id
  display_name               = "homelab-default-route-table"

  route_rules {
    destination       = "0.0.0.0/0"
    destination_type  = "CIDR_BLOCK"
    network_entity_id = oci_core_internet_gateway.homelab_igw.id
  }

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "ManagedBy"   = "Terraform"
  }
}

resource "oci_core_security_list" "homelab_public_security_list" {
  compartment_id = var.compartment_id
  vcn_id         = oci_core_vcn.homelab_vcn.id
  display_name   = "homelab-public-security-list"

  # Outbound: Allow all egress
  egress_security_rules {
    destination = "0.0.0.0/0"
    protocol    = "all"
    stateless   = false
  }

  # Inbound: SSH (Port 22) — restrict CIDR to Tailscale/admin IP once Tailscale is verified
  ingress_security_rules {
    protocol  = "6" # TCP
    source    = "0.0.0.0/0"
    stateless = false

    tcp_options {
      min = 22
      max = 22
    }
    description = "SSH administrative access (temporary until Tailscale + OCI Bastion active)"
  }

  # NOTE: Port 3001 (Uptime Kuma direct UI) removed — served exclusively via Caddy on :443.

  # Inbound: HTTP (Port 80)
  ingress_security_rules {
    protocol  = "6" # TCP
    source    = "0.0.0.0/0"
    stateless = false

    tcp_options {
      min = 80
      max = 80
    }
    description = "HTTP standard web access (for reverse proxy)"
  }

  # Inbound: HTTPS (Port 443)
  ingress_security_rules {
    protocol  = "6" # TCP
    source    = "0.0.0.0/0"
    stateless = false

    tcp_options {
      min = 443
      max = 443
    }
    description = "HTTPS secure web access for status page"
  }

  # Inbound: ICMP Ping
  ingress_security_rules {
    protocol  = "1" # ICMP
    source    = "0.0.0.0/0"
    stateless = false

    icmp_options {
      type = 8 # Echo request
      code = 0
    }
    description = "ICMP Ping"
  }

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "ManagedBy"   = "Terraform"
  }
}

resource "oci_core_subnet" "homelab_public_subnet" {
  compartment_id             = var.compartment_id
  vcn_id                     = oci_core_vcn.homelab_vcn.id
  cidr_block                 = "10.10.1.0/24"
  display_name               = "homelab-public-subnet"
  dns_label                  = "public"
  route_table_id             = oci_core_default_route_table.homelab_default_route.id
  security_list_ids          = [oci_core_security_list.homelab_public_security_list.id]
  prohibit_public_ip_on_vnic = false

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "ManagedBy"   = "Terraform"
  }
}

# ==============================================================================
# Core / Observability & Witness Plane (Isolated Subnet + Strict NSG)
# Zero public web/Prometheus/Alertmanager/Loki/Grafana ports — served solely
# over Tailscale mesh and outbound-only Cloudflare Tunnel.
# ==============================================================================

resource "oci_core_security_list" "homelab_core_security_list" {
  compartment_id = var.compartment_id
  vcn_id         = oci_core_vcn.homelab_vcn.id
  display_name   = "homelab-core-security-list"

  egress_security_rules {
    destination = "0.0.0.0/0"
    protocol    = "all"
    stateless   = false
  }

  # Allow intra-VCN traffic (DMZ <-> Core)
  ingress_security_rules {
    protocol    = "all"
    source      = "10.10.0.0/16"
    stateless   = false
    description = "Allow intra-VCN communication"
  }

  # Allow ICMP Path MTU discovery & ping
  ingress_security_rules {
    protocol  = "1"
    source    = "0.0.0.0/0"
    stateless = false
    icmp_options {
      type = 8
      code = 0
    }
    description = "ICMP Echo Request"
  }

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "Tier"        = "core"
    "ManagedBy"   = "Terraform"
  }
}

resource "oci_core_subnet" "homelab_core_subnet" {
  compartment_id             = var.compartment_id
  vcn_id                     = oci_core_vcn.homelab_vcn.id
  cidr_block                 = "10.10.2.0/24"
  display_name               = "homelab-core-subnet"
  dns_label                  = "core"
  route_table_id             = oci_core_default_route_table.homelab_default_route.id
  security_list_ids          = [oci_core_security_list.homelab_core_security_list.id]
  prohibit_public_ip_on_vnic = false

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "Tier"        = "core"
    "ManagedBy"   = "Terraform"
  }
}

resource "oci_core_network_security_group" "core_nsg" {
  compartment_id = var.compartment_id
  vcn_id         = oci_core_vcn.homelab_vcn.id
  display_name   = "homelab-core-nsg"

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "Tier"        = "core"
    "ManagedBy"   = "Terraform"
  }
}

resource "oci_core_network_security_group_security_rule" "core_ssh_in" {
  network_security_group_id = oci_core_network_security_group.core_nsg.id
  direction                 = "INGRESS"
  protocol                  = "6"
  source                    = var.admin_ssh_cidr
  source_type               = "CIDR_BLOCK"
  stateless                 = false
  description               = "Temporary SSH bootstrap access (tighten after Tailscale + OCI Bastion)"

  tcp_options {
    destination_port_range {
      min = 22
      max = 22
    }
  }
}

resource "oci_core_network_security_group_security_rule" "core_egress_all" {
  network_security_group_id = oci_core_network_security_group.core_nsg.id
  direction                 = "EGRESS"
  protocol                  = "all"
  destination               = "0.0.0.0/0"
  destination_type          = "CIDR_BLOCK"
  stateless                 = false
  description               = "Allow outbound internet (apt, container images, Tailscale, cloudflared)"
}
