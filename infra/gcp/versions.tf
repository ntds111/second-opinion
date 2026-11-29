# Separate root module from ../main.tf so the demo Action stays credential-free.
terraform {
  required_version = ">= 1.9.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "= 8.12.0"
    }
  }
}

provider "google" {
  project = var.project_id
}
