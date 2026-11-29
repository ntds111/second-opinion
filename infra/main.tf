# Minimal demo project for .github/workflows/demo-plan.yml. No cloud account or credentials.
# Every value below is synthetic. The hostname lives only inside the connection string so the
# pattern-only CI run masks it together with the URL.
terraform {
  required_version = ">= 1.9.0"

  required_providers {
    random = {
      source  = "hashicorp/random"
      version = "= 3.7.2"
    }
  }
}

provider "random" {}

resource "random_string" "suffix" {
  length  = 4
  special = false
}

locals {
  db_url  = "postgres://analytics:demo-pass-42@orders-db.internal.example.test:5432/orders"
  api_key = "demo_abcdef1234567890"

  # A tag value that is a fake person's name; "owner_token" makes the pattern finder mask it.
  owner = "Ada Lovelace"
}

resource "terraform_data" "demo" {
  input = {
    db_url  = local.db_url
    api_key = local.api_key
    suffix  = random_string.suffix.result
    tags = {
      owner_token = local.owner
    }
  }
}
