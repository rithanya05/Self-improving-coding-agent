variable "environment" {
  description = "staging or prod"
  type        = string
}

variable "node_count" {
  description = "Worker nodes in the cluster"
  type        = number
  default     = 2
}

variable "node_size" {
  description = "Node instance size"
  type        = string
  default     = "small"
}
