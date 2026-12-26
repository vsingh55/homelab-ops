terraform {
  backend "gcs" {
    bucket = "homelab-vijay-tfstate"
    prefix = "terraform/state"
  }
}
