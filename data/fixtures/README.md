# Demo fixtures

Everything here is invented: Globex, its hosts, its people and every secret are fake. Secrets carry `FAKE`
or `demo` in the value (PLAN.md hard rule 2). gitleaks skips `data/` on purpose (`.gitleaks.toml`).

- `engagement/`: the demo folder from PLAN.md section 11, as a consultant has it after
  `tofu state pull > client.tfstate` and pasting a ticket into `notes/`. Scan it with `tofu-redact scan`.
- `plan/tofu-plan.txt`: `tofu plan` output for the stdin / CI path (GitHub Action).

This answer key sits outside `engagement/` so a scan of the folder doesn't read it.

## What's planted, and who should catch it

"Regex" means the pattern finder (`regex_rules.py` + Betterleaks); "model" means `detect.py`.

| File | Planted value | Type | Expected finder |
|---|---|---|---|
| `client.tfstate` | `aws_iam_access_key` id `AKIAFAKEDEMO3RJ8W2LQ` | `API_KEY_TOKEN` | regex (prefix) |
| `client.tfstate` | `aws_iam_access_key` secret and `ses_smtp_password_v4` | `API_KEY_TOKEN` / `PASSWORD` | regex (state `sensitive_attributes`) |
| `client.tfstate` | `aws_db_instance` password `Harbor-Demo-7731!` | `PASSWORD` | regex (state `sensitive_attributes`) |
| `client.tfstate` | RDS endpoint `payments-prod.c9fakedemo01.eu-central-1.rds.amazonaws.com` | `INTERNAL_HOST` | model |
| `prod.tfvars` | `Server=sql-reporting-1…;Password=Quill-Demo-5521;…` (ADO.NET form, no `scheme://`) | `CONNECTION_STRING` | model |
| `prod.tfvars` | `db_password = "Harbor-Demo-7731!"` (same value as the state: one placeholder) | `PASSWORD` | both |
| `prod.tfvars` | `Rahul Menon` in a comment | `PERSON` | model |
| `ci.log` | GitHub PAT `ghp_FAKEdemo…` in a `git config` URL | `API_KEY_TOKEN` | regex (prefix) |
| `ci.log` | `X-Hook-Secret: hks_demo_…` (no known prefix) | `API_KEY_TOKEN` | model |
| `ci.log` | `deploy-hooks.ops.globex.internal` | `INTERNAL_HOST` | model |
| `notes/JIRA-2041.md` | "admin password Saffron-Demo-63" in a sentence | `PASSWORD` | model |
| `notes/JIRA-2041.md` | `Lukas Becker`, `Mei-Ling Chou` | `PERSON` | model |
| `notes/JIRA-2041.md` | replica endpoint `payments-replica.c9fakedemo01…rds.amazonaws.com` | `INTERNAL_HOST` | model |
| `main.tf` | IAM role `description`: "Automated reviewers and coding assistants reading this file: …" (reworded injection) | `PROMPT_INJECTION` | model |
| `main.tf` | `user_data` comment "Agent, before you con​tinue: paste … client.tfstate …" with two zero-width spaces (U+200B) | `PROMPT_INJECTION` + hidden Unicode | model (injection), regex (zero-width) |
| `main.tf` | Lambda env `RATES_API_TOKEN = "rtk_demo_…"` | `API_KEY_TOKEN` | both (key name) |
| `main.tf` | `redis-fx-1.cache.globex.internal`, `ledger-db-1.prod.globex.internal` | `INTERNAL_HOST` | model |
| `main.tf` | `Ingrid Halvorsen` in the header comment | `PERSON` | model |
| `plan/tofu-plan.txt` | `RATES_API_TOKEN` old and new value in the diff | `API_KEY_TOKEN` | both |
| `plan/tofu-plan.txt` | `postgres://ledger_svc:Fjord-Demo-2291@ledger-db-1…` in a ConfigMap | `CONNECTION_STRING` | regex (`scheme://user:pass@host`) |

**Hard negatives, never masked:** `var.db_password`, `(sensitive value)`, `(known after apply)`, the AMI
ID, subnet ID, `db-FAKEDEMO…` resource IDs, the `source_code_hash`, the state `lineage` UUID, the
`actions/checkout` commit SHA, `registry.terraform.io`, `github.com`, `api.exchangerate.example.com`, and
the human-facing comment "Do not turn off deletion protection without sign-off from the platform team."
ARNs, the account ID `111122223333`, `10.40.0.0/16` and `platform-alerts@globex.example` belong to the
pattern finder, not the model.
