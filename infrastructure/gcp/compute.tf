# Always-Free e2-micro (us-east1) configured with EXTERNAL IPv6 ONLY (zero external IPv4 = $0.00/mo!)
# Managed strictly via IAP SSH (--tunnel-through-iap); no Cloud NAT, no static IPv4.
resource "google_compute_instance" "vpn_gateway" {
  name         = "vm-${local.base_name}-gateway"
  machine_type = "e2-micro"
  zone         = var.gcp_zone

  boot_disk {
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2204-lts"
      size  = 20
      type  = "pd-standard"
    }
  }

  network_interface {
    network    = google_compute_network.vpc.name
    subnetwork = google_compute_subnetwork.subnet.name
    stack_type = "IPV4_IPV6"

    ipv6_access_config {
      network_tier = "PREMIUM"
    }
  }

  metadata = {
    enable-oslogin = "TRUE"
  }

  scheduling {
    preemptible        = false
    automatic_restart  = false
    provisioning_model = "STANDARD"
  }

  tags = ["witness"]
}