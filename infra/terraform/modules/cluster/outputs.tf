output "cluster_name" {
  description = "Name of the agent cluster"
  value       = "self-improving-agent-${var.environment}"
}

# Add cluster endpoint / kubeconfig outputs once the provider
# resource exists. Never output credentials in plain text.
