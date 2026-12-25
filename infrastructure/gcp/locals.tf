locals {
  # Naming Convention: [resource]-[project]-[env]-[region]
  base_name    = "${var.project_name}-${var.environment}"
  region_short = "use1"
}