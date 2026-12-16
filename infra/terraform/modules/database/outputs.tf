output "database_name" {
  description = "Name of the agent database"
  value       = "self-improving-agent-${var.environment}"
}

# Add host/port outputs once the provider resource exists.
# The full DATABASE_URL (with password) goes in the agent-secrets
# Kubernetes Secret / CI secret — never in Terraform output.
