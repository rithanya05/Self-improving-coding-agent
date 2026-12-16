# modules/registry — container registry for api/worker/dashboard.
# Default: GitHub Container Registry (release.yml pushes there),
# so this module is only needed for a cloud registry instead.
terraform {
  required_version = ">= 1.5"
}

# resource "<provider>_container_registry" "agent" {
#   name = "self-improving-agent-${var.environment}"
# }
