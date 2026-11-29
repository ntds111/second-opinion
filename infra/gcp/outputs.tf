output "workload_identity_provider" {
  description = "Pass this to google-github-actions/auth as workload_identity_provider."
  value       = google_iam_workload_identity_pool_provider.github.name
}

output "service_account_email" {
  description = "Pass this to google-github-actions/auth as service_account."
  value       = google_service_account.ci.email
}

output "attribute_condition" {
  description = "The CEL expression restricting which GitHub tokens may enter the pool."
  value       = local.attribute_condition
}

output "secret_ids" {
  description = "Secret containers created by this module; populate them outside Terraform."
  value       = sort(var.secret_ids)
}
