# tofu-redact

**Offline redaction for infrastructure code, before your AI agent reads it.**
Built at Big Berlin Hack 2026 · Track: distil labs "Going Offline"

**Demo video (2 min):** _Sunday_

<!-- Jury checklist: README with setup + docs of ALL APIs/frameworks/tools used + enough technical docs
     + public repo + 2-min video. Fill every section below by Sunday 12:30 (M5). -->

> **Status:** being built at Big Berlin Hack 2026, Nov 28–29.

## The problem

Every infrastructure migration starts with `terraform state pull`, which puts the client's plaintext
secrets on the consultant's laptop, right in the folder their AI coding agent is about to read. Files
from outside can also hide prompt injections aimed at that agent.

## What it does

`tofu-redact scan` cleans that folder first, fully offline:

1. Regex, Betterleaks and the state's sensitive attributes catch secrets with a known shape.
2. A small model, fine-tuned with distil labs and running on the laptop, catches what only context
   reveals: unshaped passwords, internal hosts, people, reworded prompt injections.
3. Secrets become placeholders (`[PASSWORD_1]`) and internal hosts become stable pseudonyms
   (`db-host-1`). The originals stay in a local, encrypted vault.

<!-- 3–5 bullets mapped to the judging: lift over the base model (40%), usefulness (30%), creativity (30%). -->

## How it works

<!-- Architecture diagram (Mermaid is fine) and the key design decisions. Source: PLAN.md section 4. -->

## Evaluation / results

<!-- 1. Lift (official, 40%): base vs our student vs teacher on our submitted test set, plus the quantized
        score on our laptop, file size, speed, and the hardware line (eval/lift.md).
     2. Product table: regex vs Betterleaks vs base vs fine-tuned vs hybrid vs Gemini, per category
        (eval/results.md). -->

## Partner technologies

_Each one is added here as it's wired in: what it is, where it is in the code, and why we use it._

| Partner | What it is | Where in the code | Why we use it |
|---|---|---|---|
| **ClickHouse** (chDB) | ClickHouse's engine embedded in our Python process: no server, works offline | `src/tofu_redact/stats.py` (schema per PLAN.md §9), `tofu-redact stats` in `src/tofu_redact/cli.py`, `scripts/check_clickhouse.py` (`just check-clickhouse`) | Stats and audit trail: counts per run/file/label/detector and every reveal attempt (granted/denied/locked). Queried offline by `tofu-redact stats`. Never stores original secret values |
| **Vonage** Verify v2 | SMS one-time codes for two-factor authentication | `src/tofu_redact/vault.py` (Fernet vault, reveal gate), `scripts/check_vonage.py` (shared httpx calls, `just check-vonage`), `tofu-redact reveal` in `src/tofu_redact/cli.py` | A phone code is required before `tofu-redact reveal` shows an original secret; attempts are audited in ClickHouse. Without keys/network, reveal stays locked |

<!-- Still to add as they land: distil labs, Google Gemini (with model id), Google Cloud, Aikido. -->

## Setup

### Prerequisites

<!-- Apple silicon Mac, Python 3.12 (uv), the tools from the installer below, a distil labs account. -->

### Install and run

```bash
bash scripts/setup/install-tools-macos.sh   # Apple silicon: just + llama.cpp, prebuilt and checksum-verified
just setup                 # once per clone
cp .env.example .env       # fill in keys; never commit .env
just doctor                # shows which tools and keys are set, never prints values
```

<!-- Add: uv sync, serving the model with llama-server, `tofu-redact scan <dir>`. -->

Model training follows the distil labs skill in `.agents/skills/distil-hackathon/` (see
[model/README.md](model/README.md)).

## APIs, frameworks and tools used

<!-- Everything: SDKs, frameworks, hosted services, models, datasets. -->

## Security

<!-- Aikido report screenshot (docs/security/aikido-report.png), threat model, mitigations, how secrets are handled. -->

**Fake secrets in our data, on purpose.** The training and test data hold synthetic, realistically shaped
secrets, because detecting them is the product. No real secret or real person is anywhere in the repo. So
that scanners show only real issues, [.gitleaks.toml](.gitleaks.toml) skips exactly these paths and scans
everything else with gitleaks' default rules: `data/`, `model/shared/`, `model/tofu-redact-detector-*/`,
`eval/fixtures/` and `eval/errors.md`.

<!-- TODO (Aikido owner): ignore the same paths in Aikido, then say so here. -->

## What we learned

<!-- Include what worked and what didn't in each of our two builds (PLAN.md section 0). -->

## Team

Nurgul and Shashwat.

## License

All rights reserved: see [LICENSE](LICENSE). The repository is public for judging at Big Berlin Hack
2026. The jury, organizers and partners may clone, run and evaluate it, including the test set, for the
hackathon. Anyone else needs our written permission to copy, change, redistribute or reuse it. Files
from distil labs (`model/tools/`, `.agents/skills/distil-hackathon/`) keep their own terms.

## Repo map

| Path | What |
|---|---|
| [PLAN.md](PLAN.md) | the plan: team, how we work, spec, timeline |
| [HACKATHON.md](HACKATHON.md) | event facts: rules, judging, distil labs briefing |
| [AGENTS.md](AGENTS.md) | rules for every coding agent (`CLAUDE.md` points Claude Code to it) |
| [docs/PROMPTS.md](docs/PROMPTS.md) | agent setup and copy-paste prompts |
| [model/](model/) | distil labs training and local inference |
