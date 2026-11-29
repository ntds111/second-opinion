data "google_project" "this" {
  project_id = var.project_id

  depends_on = [google_project_service.required]
}

locals {
  owner_claim = var.github_owner_id != null ? (
    "assertion.repository_owner_id == '${var.github_owner_id}'"
    ) : (
    "assertion.repository_owner == '${var.github_owner}'"
  )

  repository_claim = var.github_repository_id != null ? (
    "assertion.repository_id == '${var.github_repository_id}'"
    ) : (
    "assertion.repository == '${var.github_repository}'"
  )

  event_claim = length(var.allowed_event_names) > 0 ? (
    "assertion.event_name in [${join(", ", [for event in var.allowed_event_names : "'${event}'"])}]"
  ) : null

  attribute_condition = join(" && ", compact([local.owner_claim, local.repository_claim, local.event_claim]))

  # The project number, not the project ID, is required in federated principal identifiers.
  federated_principal = "principalSet://iam.googleapis.com/projects/${data.google_project.this.number}/locations/global/workloadIdentityPools/${google_iam_workload_identity_pool.github.workload_identity_pool_id}/attribute.repository/${var.github_repository}"
}

resource "google_project_service" "required" {
  for_each = toset([
    "cloudresourcemanager.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "secretmanager.googleapis.com",
    "sts.googleapis.com",
  ])

  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = var.pool_id
  display_name              = "GitHub Actions"
  description               = "Short-lived CI credentials for ntds111/second-opinion"

  depends_on = [google_project_service.required]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = var.provider_id
  display_name                       = "second-opinion"
  description                        = "GitHub Actions OIDC for ntds111/second-opinion"

  attribute_mapping = {
    "google.subject"             = "assertion.sub"
    "attribute.actor"            = "assertion.actor"
    "attribute.aud"              = "assertion.aud"
    "attribute.repository"       = "assertion.repository"
    "attribute.repository_owner" = "assertion.repository_owner"
  }

  attribute_condition = local.attribute_condition

  # No allowed_audiences: the auth action's default audience is this provider's
  # canonical resource name, which is also Google's default expectation.
  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }

  depends_on = [google_project_service.required]
}

resource "google_service_account" "ci" {
  account_id   = var.service_account_id
  display_name = "tofu-redact CI"
  description  = "Impersonated by GitHub Actions to read CI secrets; no keys are created"

  depends_on = [google_project_service.required]
}

resource "google_service_account_iam_member" "wif_impersonation" {
  service_account_id = google_service_account.ci.name
  role               = "roles/iam.workloadIdentityUser"
  member             = local.federated_principal
}

# Containers only. No google_secret_manager_secret_version resource: putting a
# secret payload here would write it to Terraform state and to this repository's
# history. Add versions with gcloud after apply (see README.md).
resource "google_secret_manager_secret" "keys" {
  for_each = toset(var.secret_ids)

  secret_id = each.value

  replication {
    auto {}
  }

  deletion_protection = true

  depends_on = [google_project_service.required]
}

resource "google_secret_manager_secret_iam_member" "ci_access" {
  for_each = google_secret_manager_secret.keys

  secret_id = each.value.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.ci.email}"
}
