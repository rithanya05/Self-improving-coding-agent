# environments/prod — production sizes.
# State must live in a remote backend with locking; never commit
# state files or real tfvars secrets.
terraform {
  required_version = ">= 1.5"
  # backend "s3" { key = "prod/terraform.tfstate" ... }
}

module "cluster" {
  source      = "../../modules/cluster"
  environment = "prod"
  node_count  = 3
  node_size   = "medium"
}

module "database" {
  source        = "../../modules/database"
  environment   = "prod"
  instance_size = "medium"
  storage_gb    = 100
}

module "registry" {
  source      = "../../modules/registry"
  environment = "prod"
}
