variable "environment" {
  description = "staging or prod"
  type        = string
}

variable "instance_size" {
  description = "Database instance size"
  type        = string
  default     = "small"
}

variable "storage_gb" {
  description = "Database storage in GB"
  type        = number
  default     = 20
}
