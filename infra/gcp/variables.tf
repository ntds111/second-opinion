variable "project_id" {
  type        = string
  description = "GCP project that hosts the WIF pool, service account and secrets. No default: pass it in terraform.tfvars."
}

variable "github_owner" {
  type        = string
  default     = "ntds111"
  description = "GitHub owner allowed by the provider attribute condition."
}

variable "github_repository" {
  type        = string
  default     = "ntds111/second-opinion"
  description = "GitHub repository allowed by the provider attribute condition and the service account IAM binding."
}

variable "github_owner_id" {
  type        = string
  default     = null
  description = "Optional numeric GitHub owner ID. Preferred over the name: it cannot be reclaimed by a different account."
}

variable "github_repository_id" {
  type        = string
  default     = null
  description = "Optional numeric GitHub repository ID. Preferred over the name: it cannot be reclaimed by a different repository."
}

variable "allowed_event_names" {
  type        = list(string)
  default     = ["pull_request", "push"]
  description = "GitHub event_name claims accepted by the WIF provider. Empty list means no event restriction."
}

variable "pool_id" {
  type        = string
  default     = "github-actions"
  description = "Workload identity pool ID (4-32 chars, lowercase letters/digits/hyphens; the gcp- prefix is reserved)."
}

variable "provider_id" {
  type        = string
  default     = "second-opinion"
  description = "OIDC provider ID inside the pool (cannot be changed after creation)."
}

variable "service_account_id" {
  type        = string
  default     = "tofu-redact-ci"
  description = "Account ID of the dedicated CI service account that the federated identity may impersonate."
}

variable "secret_ids" {
  type        = list(string)
  default     = ["gemini-api-key", "vonage-api-key", "vonage-api-secret"]
  description = "Secret Manager secret containers to create. Secret values are added outside Terraform."
}
