# tofu-redact

**Offline redaction for infrastructure code, before your AI agent reads it.**
Built at Big Berlin Hack 2026 · Track: distil labs "Going Offline"

**Demo video (2 min):** pending recording; the link will be added here before submission.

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

Source: [PLAN.md §4](PLAN.md#4-architecture).

```mermaid
flowchart TD
  A["engagement folder after state pull<br/>or tofu plan output on stdin"] --> B["chunker.py<br/>~40 lines / 1500 chars per chunk"]
  B --> C["regex_rules.py + optional Betterleaks<br/>fixed-shape secrets, tfstate sensitive values, hidden Unicode"]
  C --> D["detect.py<br/>Qwen3.5-4B Q4_K_M on llama-server at 127.0.0.1:8080"]
  D --> E["redact.py<br/>merge spans and sweep every file"]
  E --> F["redacted copy / stdout / PR comment<br/>the only output an agent reads"]
  E --> G["vault.py<br/>Fernet map outside the repo"]
  E --> H["stats.py<br/>embedded ClickHouse counts"]
  G --> I["tofu-redact reveal<br/>Vonage Verify code required"]
  I --> H
  H --> J["tofu-redact stats"]
```

Key design decisions:

- **Two passes.** Find spans first, then replace each known value consistently across every file; the
  redacted HCL/JSON must still parse. A model failure masks the chunk, and a file that fails its checks
  is withheld rather than passed through.
- **Patterns first, model second.** Regex, Betterleaks and tfstate sensitive attributes own fixed-shape
  secrets and hidden Unicode; the small local model can only add context-dependent findings, never
  remove them.
- **Readable redaction.** Secrets become stable placeholders and internal hosts stable role pseudonyms
  (`db-host-1`), so the agent can still reason about the topology without seeing the client's name.
- **Offline product path.** Scanning talks only to loopback inference and local files; the vault lives
  outside the repo, and original values never enter output, summary logs or ClickHouse.
- **Online only for reveal.** `tofu-redact reveal` starts a Vonage Verify v2 SMS check; without keys or
  with `TOFU_OFFLINE=1` it stays locked and makes no network call. Every attempt is audited as
  `granted`, `denied` or `locked_offline`.
- **CI path.** `action.yml` pipes `tofu plan -no-color` through the pattern-only mode
  (`--no-model --no-betterleaks`) and posts a redacted PR comment.

## Evaluation / results

**Hardware:** MacBook Pro, Apple M1 Pro (Apple silicon), 16 GB RAM — checked with
`system_profiler SPHardwareDataType`.

### Lift over the base model (official, 40%)

**Shipped model:** Qwen3.5-4B, fine-tuned on the distil labs platform (teacher GLM 5.3
low-thinking) and quantized to **Q4_K_M (2.5 GB)**. Measured on an **Apple M1 Pro, 16 GB RAM**.
Submitted test set: `data/test.jsonl` (150 held-out rows, frozen `data/test-nurgul.jsonl`).

| Model | Platform judge | Exact match, quantized on-device | Entity F1, quantized | Leak rate, quantized | Size |
|---|---:|---:|---:|---:|---:|
| Base Qwen3.5-4B | 0.598 | — | — | — | — |
| **Tuned Qwen3.5-4B (shipped)** | **0.968** | **137/150 = 0.913** | **0.975** | **3.1%** | **2.5 GB** |
| Teacher GLM 5.3 low-thinking (cloud) | 0.954 (mean, 0.946–0.962) | — | — | — | cloud |

Lift over the base model is **+0.370 judge points** (0.598 → 0.968, +61.8%); the tuned student is
above its teacher's mean. The three columns are different metrics — platform judge against a rubric,
exact JSON match (`model/tools/score_local.py`), and typed span overlap (`eval/run_eval.py`) — so do
not subtract one from another. Details in [eval/lift.md](eval/lift.md).

### Product eval (150 rows)

From [eval/results.md](eval/results.md), run 2026-11-29 on Darwin 23.5.0 arm64. A prediction
counts when it overlaps the true span and matches its type; the any-label columns also count the
pattern finder's own types, because any finding masks its text.

| Detector | Offline | Leak rate | Any label | Precision | F1 | False alarms | Valid JSON | s/chunk | Size |
|---|---|---|---|---|---|---|---|---|---|
| regex | yes | 70.4% | 69.0% | 0.929 | 0.449 | 4.7% | — | 0.00 | — |
| Betterleaks | yes | 80.8% | 80.6% | 0.919 | 0.317 | 3.3% | — | 0.06 | — |
| base model (Qwen3.5-2B Q4_K_M) | yes | 35.5% | 29.9% | 0.499 | 0.563 | 64.7% | 89.3% | 2.12 | 1.28 GB |
| Gemini (`gemini-4-carbon`) | **no** | 1.1% | 0.6% | 0.978 | 0.983 | 5.3% | 100.0% | 6.23 | — |

Per category (leak rate / rows with a false alarm):

| Category | Rows | regex | Betterleaks | base | Gemini |
|---|---|---|---|---|---|
| hosts | 21 | 77.0% / 0.0% | 85.1% / 0.0% | 28.4% / 81.0% | 1.4% / 14.3% |
| in-sentence | 22 | 70.7% / 4.5% | 81.0% / 13.6% | 34.5% / 68.2% | 0.0% / 4.5% |
| injection | 17 | 67.9% / 11.8% | 83.9% / 0.0% | 37.5% / 41.2% | 0.0% / 5.9% |
| none | 22 | — / 4.5% | 0.0% / 0.0% | — / 68.2% | 0.0% / 0.0% |
| people | 14 | 77.5% / 7.1% | 85.0% / 0.0% | 42.5% / 57.1% | 2.5% / 7.1% |
| shaped | 24 | 43.1% / 4.2% | 61.5% / 8.3% | 27.7% / 62.5% | 0.0% / 0.0% |
| unshaped | 30 | 88.7% / 3.3% | 90.3% / 0.0% | 46.8% / 66.7% | 3.2% / 6.7% |

Prompt injection: Gemini catches 97.4% of injected rows, the base model 10.5%, and the two
pattern detectors 0%; the base model flags a non-injection row 2.6% of the time, Gemini 0%.

## Partner technologies

| Partner | What it is | Where in the code | Why we use it |
|---|---|---|---|
| **distil labs** | Platform for synthetic data, GLM 5.3 teacher distillation and ≤4B student training; we follow their official `hackathon.md` flow | `.agents/skills/distil-hackathon/`, `model/README.md`, `model/tools/`, with the eval comparison in `eval/` | Trains the small local model that does contextual redaction offline, with no own GPUs |
| **Google Gemini** | Cloud LLM (`gemini-4-carbon`, fallback `gemini-4-hydrogen`) | `eval/detectors.py` (`GeminiDetector`); model IDs in `eval/config.toml` | Non-offline reference column showing how the small model compares to a big cloud model. Sees synthetic test rows only and is never in the redaction path |
| **ClickHouse** (chDB) | ClickHouse's engine embedded in our Python process: no server, works offline | `src/tofu_redact/stats.py` (schema per PLAN.md §9), `tofu-redact stats` in `src/tofu_redact/cli.py`, `scripts/check_clickhouse.py` (`just check-clickhouse`) | Stats and audit trail: counts per run/file/label/detector and every reveal attempt (granted/denied/locked). Queried offline by `tofu-redact stats`. Never stores original secret values |
| **Vonage** Verify v2 | SMS one-time codes for two-factor authentication | `src/tofu_redact/vault.py` (Fernet vault, reveal gate), `scripts/check_vonage.py` (shared httpx calls, `just check-vonage`), `tofu-redact reveal` in `src/tofu_redact/cli.py` | A phone code is required before `tofu-redact reveal` shows an original secret; attempts are audited in ClickHouse. Without keys/network, reveal stays locked |

These four are the working partner integrations. **Google Cloud** Secret Manager plus Workload Identity
Federation is an **undeployed draft** in `infra/gcp/` (issue #33), not a submission dependency. Aikido
is an external dashboard scan for the "Most Secure Build" side challenge, not a code integration.

## Setup

### Prerequisites

Apple silicon Mac (the hardware above), Python 3.12 via `uv`, `gh` logged in for the installer,
and a distil labs account for training.

### Install and run

```bash
bash scripts/setup/install-tools-macos.sh   # pinned, checksum-verified just + llama.cpp
just setup                 # once per clone: mirror skills into .claude/skills
cp .env.example .env       # fill in keys; never commit .env
just doctor                # shows tools and which keys are set, never prints values
uv run --frozen tofu-redact --help
uv run pytest -q
```

Verified from a fresh clone: `just setup`, `cp .env.example .env`, `just doctor`,
`uv run --frozen tofu-redact --help` and `uv run pytest -q` all pass. `just doctor` checks that
variables are present, not that they are real: replace the `.env.example` placeholders before using
Vonage or Gemini. To use the model, start `llama-server` with the local GGUF (see
[model/README.md](model/README.md)) and run `uv run tofu-redact scan <dir>`.

Model training follows the distil labs skill in `.agents/skills/distil-hackathon/` (see
[model/README.md](model/README.md)).

### Serving the shipped model (for judges)

The **Qwen3.5-4B Q4_K_M GGUF (2.5 GB) is a local build artifact and is not in git**. A judge gets it
either from the artifact supplied with the submission or by rebuilding it from the trained distil labs
student checkpoint: follow [model/README.md](model/README.md) and the skill's "Run it on the laptop,
fast", from `model/`, using `tools/merge.py` → `convert_hf_to_gguf.py` → `llama-quantize … Q4_K_M`
(if the base checkpoint is gated, accept its license and run `hf auth login`). Then serve it on
loopback only:

```bash
llama-server -m model/my-model.gguf --jinja --ctx-size 16384 --parallel 1 --reasoning off --port 8080
curl -sf http://127.0.0.1:8080/v1/models >/dev/null && echo "model ready"
uv run tofu-redact scan data/fixtures/engagement
```

Never pass `--timeout 0` to `llama-server` (zero-second HTTP read timeout in llama.cpp b11669). The
CLI reads the frozen system prompt from `model/shared/job_description.json` and talks only to
`127.0.0.1:8080`, so the scan works with the network off.

## APIs, frameworks and tools used

| API / framework / tool | Where it is used | What it does |
|---|---|---|
| **Python 3.12**, **uv**, **uv_build** | `pyproject.toml`, `uv.lock`, `justfile` | Pinned runtime and dependencies; `uv run --frozen` gives reproducible scans. Dependency resolution only accepts releases at least two weeks old. |
| **httpx 0.28.1** | `src/tofu_redact/detect.py`, `scripts/check_vonage.py` | Calls the loopback llama-server API and the Vonage Verify v2 REST endpoints with Basic auth. No Vonage SDK. |
| **pydantic 2.14.3** | `src/tofu_redact/detect.py` | Validates the local model's JSON findings before they can affect redaction. |
| **chDB 4.4.0** (embedded ClickHouse) | `src/tofu_redact/stats.py`, `tofu-redact stats` | Local SQL tables for scan counts and the reveal audit trail; no server and no network. |
| **cryptography 50.0.2** (Fernet) | `src/tofu_redact/vault.py` | Encrypts the `{placeholder: original}` map into a mode-0600 file outside the repo. |
| **Betterleaks** (optional local binary) | `src/tofu_redact/betterleaks.py` | Finds known-shape secrets through stdin/stdout JSON; live validation is off and config from the scanned folder is ignored. |
| **llama.cpp** (`llama-server`, `llama-quantize`) + **Qwen3.5-4B Q4_K_M GGUF** | `model/README.md`, `src/tofu_redact/detect.py` | Serves the fine-tuned student at `127.0.0.1:8080` through an OpenAI-compatible `/v1/chat/completions` API. The GGUF is a local build artifact, not in git. |
| **distil labs** platform and official `hackathon.md` skill | `.agents/skills/distil-hackathon/`, `model/` | Synthetic data, GLM 5.3 low-thinking teacher, ≤4B student training and platform judging. |
| **Google Gemini API** (`gemini-4-carbon`, fallback `gemini-4-hydrogen`) via `google.genai` | `eval/detectors.py`, `eval/config.toml` | Non-offline reference column only: synthetic eval rows, never the product redaction path. Model IDs were checked against the Gemini docs. |
| **GitHub Actions** composite action (`opentofu/setup-opentofu`, `astral-sh/setup-uv`, `actions/github-script`) | `action.yml`, `.github/workflows/demo-plan.yml` | Runs `tofu plan -no-color`, redacts it and upserts a redacted PR comment. |
| **OpenTofu / Terraform** (HCL, JSON, `.tfstate`) | `src/tofu_redact/chunker.py`, `regions.py`, `regex_rules.py`, `action.yml` | The input formats we redact and the CI plan command whose output the action posts. |
| **pytest 9.2.0**, **ruff 0.17.5** | `pyproject.toml`, `tests/` | Tests, lint and formatting checks. |
| **gitleaks**, **trivy** | `justfile`, `.gitleaks.toml`, `scripts/setup/install-tools-macos.sh` | `just scan` checks for secrets, dependency vulnerabilities and misconfigurations. |
| **just** | `justfile` | Task runner for setup, doctor, scan, opencode, notify and partner checks. |
| **Discord webhook** | `scripts/notify.sh` | Short status updates from agents; mentions are disabled and no values are logged. |
| **Claude Code / OpenCode** with MCP servers | `AGENTS.md`, `.mcp.json`, `opencode.json`, `scripts/skills/link-claude.sh` | Agent tooling and current vendor docs, including Gemini model-ID checks. |
| **GitHub CLI (`gh`)** | setup and PR workflow | Authenticated repository and PR operations. |
| **Synthetic datasets and frozen test sets** | `data/`, `model/shared/` | The 150-row held-out test set and the shared labels and system prompt used for training and both evaluations. |

## Security

**Threat model.** A consultant's laptop has just run `tofu state pull`: the folder holds client plaintext
secrets and untrusted IaC text that may contain prompt injections. The agent and the CI job should only
ever open the redacted copy.

**Mitigations.**

- Scanning runs locally and fails closed: a model failure masks the chunk, and a file that fails its
  checks is withheld instead of passed through. The optional Betterleaks pass has live validation
  disabled and runs in a clean temporary directory.
- Originals are stored only in a Fernet-encrypted vault outside the repo, written atomically with mode
  0600. The key is only in `.env`; ClickHouse, summaries and redacted output never contain the values.
- `tofu-redact reveal` requires a Vonage Verify code. Without keys or with `TOFU_OFFLINE=1` it makes no
  network call, and every attempt is logged as `granted`, `denied` or `locked_offline`.
- The CI action uses pattern-only mode and posts only redacted plans, with the workflow-provided token.

**Fake secrets in our data, on purpose.** The training and test data hold synthetic, realistically shaped
secrets, because detecting them is the product. No real secret or real person is anywhere in the repo. So
that scanners show only real issues, [.gitleaks.toml](.gitleaks.toml) skips exactly these paths and scans
everything else with gitleaks' default rules: `data/`, `model/shared/`, `model/tofu-redact-detector-*/`,
`eval/fixtures/` and `eval/errors.md`. `just scan` also runs Trivy: it flags the same fixture secrets as
critical and the fixture Terraform as misconfigurations. Those are synthetic test inputs, not deployed
infrastructure. The config also documents one historical fake `ghp_` token in commit `21ca03d`; current
main builds that value at runtime.

**Aikido.** We run the dashboard scan for the "Most Secure Build" side challenge; no repository code
depends on it.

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
