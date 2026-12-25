resource "google_compute_network" "vpc" {
  name                     = "vpc-${local.base_name}"
  auto_create_subnetworks  = false
  enable_ula_internal_ipv6 = true
}

resource "google_compute_subnetwork" "subnet" {
  name             = "sb-${local.base_name}-${local.region_short}"
  ip_cidr_range    = var.subnet_cidr
  region           = var.gcp_region
  network          = google_compute_network.vpc.id
  stack_type       = "IPV4_IPV6"
  ipv6_access_type = "EXTERNAL"
}

# Allow SSH strictly via Google Cloud Identity-Aware Proxy (IAP) — zero public TCP/22 exposure
resource "google_compute_firewall" "allow_iap_ssh" {
  name    = "fw-${local.base_name}-allow-iap-ssh"
  network = google_compute_network.vpc.name

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }

  source_ranges = ["35.235.240.0/20"]
  target_tags   = ["witness"]
}