# GCP draft for issue #33 (not applied)

**Status: draft IaC only.** This is a separate OpenTofu root module from `infra/main.tf`,
so the merged redacted-plan Action stays credential-free and offline. Nothing here has been
applied, no GCP resources have been created, and no API key has been changed. Issue #33 is
assigned to Shashwat; he (or Nurgul) owns applying it and wiring the workflow.

## What this module creates

- Required APIs: Cloud Resource Manager, IAM, IAM Credentials, Secret Manager, STS.
- One workload identity pool and an OIDC provider for `https://token.actions.githubusercontent.com`.
  The provider condition restricts admission to this repository/owner and to `pull_request` or
  `push` events. If you know the numeric GitHub owner/repository IDs, set them in `tfvars`: names
  can be reclaimed, numeric IDs cannot.
- A dedicated CI service account. The federated principal is granted only
  `roles/iam.workloadIdentityUser` on it.
- Empty Secret Manager containers for `gemini-api-key`, `vonage-api-key` and `vonage-api-secret`,
  with `roles/secretmanager.secretAccessor` granted only to that service account.

It deliberately creates **no secret versions and no service account keys**. Secret payloads stay
in `.env` locally and are added to Secret Manager out of band, so they never enter Terraform
state or git history.

## Apply (owner only)

```bash
cd infra/gcp
cp terraform.tfvars.example terraform.tfvars   # gitignored
# Edit terraform.tfvars with the real project ID and, ideally, numeric GitHub IDs.
tofu init -backend=false
tofu plan -no-color
tofu apply
```

Allow about five minutes for WIF and IAM changes to propagate.

## Populate the secrets outside Terraform

For each secret, from a local file that is never committed:

```bash
gcloud secrets versions add gemini-api-key --data-file="$HOME/.local/share/tofu-redact/gemini-api-key"
gcloud secrets versions add vonage-api-key --data-file="$HOME/.local/share/tofu-redact/vonage-api-key"
gcloud secrets versions add vonage-api-secret --data-file="$HOME/.local/share/tofu-redact/vonage-api-secret"
```

## Workflow wiring (not yet added to `.github/workflows/demo-plan.yml`)

Grant the job `id-token: write` in addition to its current permissions, then authenticate before
reading a secret:

```yaml
permissions:
  contents: read
  pull-requests: write
  id-token: write

steps:
  - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
    with:
      persist-credentials: false

  - id: auth
    uses: google-github-actions/auth@7c6bc770dae815cd3e89ee6cdf493a5fab2cc093 # v3.0.0
    with:
      project_id: YOUR_GCP_PROJECT_ID
      workload_identity_provider: projects/PROJECT_NUMBER/locations/global/workloadIdentityPools/github-actions/providers/second-opinion
      service_account: tofu-redact-ci@YOUR_GCP_PROJECT_ID.iam.gserviceaccount.com

  - name: Read a CI secret
    run: gcloud secrets versions access latest --secret=gemini-api-key
```

Use the module outputs for the provider name and service account email; do not hardcode the
project number. The auth action writes a short-lived credentials file to the workspace;
`gha-creds-*.json` is gitignored.

## Security notes

- No long-lived GCP keys are created or stored in GitHub.
- IAM is least-privilege: the federated identity can only impersonate one service account, and
  that service account can only read the three named secrets.
- Secret values are never passed as Terraform variables, so they cannot leak into state,
  plan output or this repository.

References: Google Cloud
[deployment-pipeline WIF guide](https://docs.cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)
and the [`google-github-actions/auth` README](https://github.com/google-github-actions/auth/blob/v3.0.0/README.md).
