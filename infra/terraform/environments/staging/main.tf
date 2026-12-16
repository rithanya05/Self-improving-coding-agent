# environments/staging — small sizes, dress rehearsal for prod.
# State must live in a remote backend with locking; never commit
# state files or real tfvars secrets.
terraform {
  required_version = ">= 1.5"
  # backend "s3" { key = "staging/terraform.tfstate" ... }
}

module "cluster" {
  source      = "../../modules/cluster"
  environment = "staging"
  node_count  = 1
  node_size   = "small"
}

module "database" {
  source        = "../../modules/database"
  environment   = "staging"
  instance_size = "small"
  storage_gb    = 20
}

module "registry" {
  source      = "../../modules/registry"
  environment = "staging"
}
