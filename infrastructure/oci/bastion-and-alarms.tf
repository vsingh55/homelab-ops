# ==============================================================================
# Phase 4.3 & 6.2: OCI Bastion (break-glass SSH) & Cloud Monitoring Alarm
# Both are opt-in (default = false) so `terraform apply` stays zero-surprise
# until alert email / CIDR allow-list are set in terraform.tfvars.
# ==============================================================================

variable "enable_bastion" {
  description = "Provision OCI Bastion service on the core subnet for break-glass SSH without public :22."
  type        = bool
  default     = false
}

variable "bastion_client_cidr_allow_list" {
  description = "CIDRs permitted to create OCI Bastion SSH sessions."
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "enable_oci_alarms" {
  description = "Provision Always-Free OCI Notifications topic + Cloud Monitoring Alarm for oci-core-a1."
  type        = bool
  default     = false
}

variable "oci_alarm_email" {
  description = "Email endpoint subscribed to OCI Monitoring Alarms (required when enable_oci_alarms = true)."
  type        = string
  default     = ""
}

resource "oci_bastion_bastion" "homelab_breakglass" {
  count                        = var.enable_bastion ? 1 : 0
  bastion_type                 = "STANDARD"
  compartment_id               = var.compartment_id
  target_subnet_id             = oci_core_subnet.homelab_core_subnet.id
  name                         = "homelab-breakglass-bastion"
  client_cidr_block_allow_list = var.bastion_client_cidr_allow_list
  max_session_ttl_in_seconds   = 3600

  freeform_tags = {
    "Environment" = var.environment
    "Project"     = "homelab-ops"
    "ManagedBy"   = "Terraform"
  }
}

resource "oci_ons_notification_topic" "infra_alarms" {
  count          = var.enable_oci_alarms ? 1 : 0
  compartment_id = var.compartment_id
  name           = "homelab-oci-infra-alarms"
  description    = "Always-Free OCI Cloud Monitoring watchdog alarms for oci-core-a1"
}

resource "oci_ons_subscription" "infra_alarms_email" {
  count          = var.enable_oci_alarms && var.oci_alarm_email != "" ? 1 : 0
  compartment_id = var.compartment_id
  endpoint       = var.oci_alarm_email
  protocol       = "EMAIL"
  topic_id       = oci_ons_notification_topic.infra_alarms[0].id
}

resource "oci_monitoring_alarm" "core_a1_memory_high" {
  count                 = var.enable_oci_alarms ? 1 : 0
  compartment_id        = var.compartment_id
  destinations          = [oci_ons_notification_topic.infra_alarms[0].id]
  display_name          = "oci-core-a1-memory-high"
  is_enabled            = true
  metric_compartment_id = var.compartment_id
  namespace             = "oci_computeagent"
  query                 = "MemoryUtilization[5m]{resourceDisplayName = \"oci-core-a1\"}.mean() > 90"
  severity              = "CRITICAL"
  pending_duration      = "PT5M"
  body                  = "oci-core-a1 mean MemoryUtilization exceeded 90% for 5 minutes."
}

resource "oci_monitoring_alarm" "core_a1_cpu_high" {
  count                 = var.enable_oci_alarms ? 1 : 0
  compartment_id        = var.compartment_id
  destinations          = [oci_ons_notification_topic.infra_alarms[0].id]
  display_name          = "oci-core-a1-cpu-high"
  is_enabled            = true
  metric_compartment_id = var.compartment_id
  namespace             = "oci_computeagent"
  query                 = "CpuUtilization[5m]{resourceDisplayName = \"oci-core-a1\"}.mean() > 85"
  severity              = "WARNING"
  pending_duration      = "PT10M"
  body                  = "oci-core-a1 mean CpuUtilization exceeded 85% for 10 minutes."
}
