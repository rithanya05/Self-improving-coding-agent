# modules/cluster — Kubernetes cluster that runs the agent.
# Provider-agnostic skeleton: replace with your cloud's managed
# Kubernetes resource (EKS / GKE / AKS) when you pick a cloud.
terraform {
  required_version = ">= 1.5"
}

# resource "<provider>_kubernetes_cluster" "agent" {
#   name       = "self-improving-agent-${var.environment}"
#   node_count = var.node_count
#   node_size  = var.node_size
# }
