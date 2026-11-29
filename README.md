# tofu-redact

**Offline redaction for infrastructure code, before your AI agent reads it.**
Built at Big Berlin Hack 2026 · Track: distil labs "Going Offline"

**Demo video (2 min):** https://www.loom.com/share/27c668f464f443e693ef4f3787df6429 (recorded offline on the laptop, Wi-Fi off)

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

## How it works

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

`chunker.py` splits each file into ~40-line / ~1,500-character chunks, keeping file and line numbers.
`regex_rules.py` runs our regexes plus Betterleaks, reads `.tfstate` `sensitive_attributes` and known secret attributes, and flags/strips hidden Unicode (zero-width, bidi, tag characters).
`detect.py` asks the local model on `127.0.0.1` for typed findings and can only add to that pattern set, never remove, so known shapes are always masked.
`redact.py` merges regex ∪ model spans and replaces each value consistently across files with `[PASSWORD_1]`, `[PROMPT_INJECTION_1]` or a role-hinted host such as `db-host-1`.
The redacted HCL/JSON must still parse; the agent only opens the redacted copy (or PR comment), and stderr carries counts, never original values.
Fail-closed: if the model is down, returns invalid JSON or the prompt is missing, `detect()` raises `DetectorUnavailable` and the pattern findings stand.
`vault.py` stores the placeholder→original map in a local encrypted file outside the repo; `tofu-redact reveal` needs a Vonage Verify code and stays locked offline.
`stats.py` writes per-run/per-file/label counts and every reveal attempt (granted/denied/locked) to embedded ClickHouse; `tofu-redact stats` queries them.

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
| **Google Cloud** | Secret Manager plus Workload Identity Federation for CI keys | IaC draft in `infra/gcp`, not deployed (`main.tf`, `README.md`); workflow wiring is pending issue #33 | Lets the GitHub Action read API keys without long-lived credentials; original values stay local |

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

| API / framework / tool | Version / ID | Where used |
|---|---|---|
| distil labs CLI | `distil` 0.43.0 | Dataset upload/generation, teacher evals, SLM training and `distil slm download`, driven from `.agents/skills/distil-hackathon/` and [model/README.md](model/README.md) |
| distil labs platform | hosted jobs (GLM 5.3 teacher, ≤4B students) | Same flows; no local GPUs. Job logs and artifacts in `model/tofu-redact-detector-*/` |
| distil labs hackathon skill | upstream hackathon commit `fd8cb8a` | `.agents/skills/distil-hackathon/`, linked into `.claude/skills/` by `just skills-link` |
| GLM 5.3 | `zai.glm-5.3-low-thinking` | Teacher for generated rows and judge in the model logs and [eval/lift.md](eval/lift.md) |
| Qwen3.5 | 4B shipped, Q4_K_M, 2.5 GB (2B also trained) | `model/tofu-redact-detector-*/`, the local GGUF served on port 8080 and used through `detect()` |
| llama.cpp | b11669 | `scripts/setup/install-tools-macos.sh`; `llama-server` on `127.0.0.1:8080`, `llama-quantize`, `convert_hf_to_gguf.py` |
| Betterleaks | 1.10.1 (local binary) | `src/tofu_redact/betterleaks.py` pattern pass; offline, no config inherited from the environment |
| chDB / ClickHouse | chdb 4.4.0 (chdb-core 26.9.0) | `src/tofu_redact/stats.py`, `just check-clickhouse`; embedded, no server |
| Vonage Verify v2 | API v2 (plain HTTPS, no SDK) | `scripts/check_vonage.py`, `src/tofu_redact/vault.py`, `tofu-redact reveal` |
| Gemini API | `google-genai` 3.3.0; `gemini-4-carbon`, fallback `gemini-4-hydrogen` | `eval/detectors.py`, `eval/config.toml`; reference column only, never in the redaction path |
| OpenTofu | v1.13.9 | `infra/main.tf`, `infra/gcp/`, `action.yml`, `.github/workflows/demo-plan.yml` |
| GitHub Actions | SHA-pinned: `actions/checkout` v7.0.1, `opentofu/setup-opentofu` v2.0.2, `astral-sh/setup-uv` v10.4.0, `actions/github-script` v9.0.0, `google-github-actions/auth` v3.0.0 | `.github/workflows/demo-plan.yml`, `action.yml`, `infra/gcp/README.md` |
| uv | 0.10.10 | `pyproject.toml`, `uv.lock`, `eval/run_eval.py.lock`, `justfile` |
| Python | 3.12.5 (requires `>=3.12,<3.13`) | CLI, tests and eval scripts |
| cryptography | 50.0.2 | `src/tofu_redact/vault.py` (Fernet-encrypted placeholder map) |
| httpx | 0.28.1 | `src/tofu_redact/detect.py` (loopback llama-server) and `scripts/check_vonage.py` |
| pydantic | 2.14.3 | `src/tofu_redact/detect.py` response validation |
| pytest | 9.2.0 (dev) | `tests/`, `uv run pytest -q` |
| ruff | 0.17.5 (dev) | lint configuration in `pyproject.toml` |
| uv_build | `>=0.10.10,<0.11` | build backend in `pyproject.toml` |
| gitleaks | 8.30.1 | `just scan`, `.gitleaks.toml` |
| trivy | 0.76.2 | `just scan` |
| just | 1.59.0 | `justfile`: `setup`, `doctor`, `scan`, `notify`, `check-*` |

## Security

**Fake secrets in our data, on purpose.** The training and test data hold synthetic, realistically shaped
secrets, because detecting them is the product. No real secret or real person is anywhere in the repo.

- **Offline-only model calls.** `src/tofu_redact/detect.py` talks only to `http://127.0.0.1:8080/v1`, with environment proxies ignored and redirects disabled. Temperature is 0, thinking is off, and the frozen prompt is read from `model/shared/job_description.json` at runtime. The Gemini column in `eval/` is a research reference and never enters the redaction path.
- **Fail-closed redaction.** The model can only add typed findings; it never removes pattern findings. If the server is down, returns invalid JSON or the prompt is missing, `detect()` raises `DetectorUnavailable` and the regex/Betterleaks findings still mask the text. Spans that are not exact substrings of the chunk are dropped.
- **Encrypted vault outside the repo.** `src/tofu_redact/vault.py` keeps the placeholder→original map in a local Fernet-encrypted file (cryptography 50.0.2), never in git or Terraform state. `tofu-redact reveal` requires a Vonage Verify code; offline it stays locked, and every grant/deny/lock is recorded in ClickHouse.
- **Scan the tree, ignore only fixtures.** `just scan` runs gitleaks 8.30.1 and trivy 0.76.2. [.gitleaks.toml](.gitleaks.toml) extends the default rules and allowlists only `data/`, `model/shared/`, `model/tofu-redact-detector-*/`, `eval/fixtures/`, `eval/errors.md`, plus one historical commit/file/regex for a fake token. Generated rows with realistic shapes stay local.
- **Push protection and CI.** GitHub push protection rejected a fake `ghp_` token created as test data; we did not bypass it — the allowlist is scoped to that historical commit. The demo workflow sets top-level `permissions: {}` and job-level `contents: read` / `pull-requests: write`, runs only on same-repo PRs, and pins every action to a commit SHA with `persist-credentials: false`.

## What we learned

Sources, read only: Nurgul's `model/tofu-redact-detector-nurgul/log.md` (model workspace) and
[Shashwat's `model/tofu-redact-detector-shashwat/log.md`](https://github.com/ntds111/second-opinion/blob/shashwat/model/model/tofu-redact-detector-shashwat/log.md) (`origin/shashwat/model`).

**Nurgul's build**

- **Worked — froze the target before training.** 150-row `D_test_v2` with two GLM 5.3 repeats (0.9615 / 0.9459, mean 0.9537, noise ±0.0156); row 96's missing injection was fixed in the reference and re-uploaded instead of changing the shared prompt.
- **Worked — changed one cause at a time in our own settings.** `task_description` and judge stayed byte-identical; the connection-string and one-whole-span-per-comment-line rules went into our generation instructions and validator. Smoke S2 had 3 merged injection spans and 1 typo; S3 had 0 hard errors in 171 added rows.
- **Worked — quantized and measured offline.** A deterministic filter dropped 2 defective rows from 1,504. The 4B reached judge 0.968 (+0.370 over base, above the teacher mean); Q4_K_M at 2.5 GB scored 137/150 exact matches, 0.975 entity F1 and 3.1% leak on this laptop.
- **Didn't — the multi-line injection gap survived into training.** 11 test rows failed the substring check for the same cause, and T4B still merged two comment lines in row 122. The shared-contract PR stayed open, so the fix only landed in our own data.

**Shashwat's build**

- **Worked — cleaned the test set before measuring.** 120 generated rows became 114 clean rows after filtering 6 multi-line `#` comment substring misses; two teacher repeats gave 0.9296 / 0.9316 (target 0.9306, noise ±0.0020).
- **Worked — skipped optional gates explicitly for speed.** Per the hackathon skill, no blind smoke review (10 rows read) and no training-memory smoke (batch 4 × 4 fits); the 128-row smoke returned 143 new rows with 0 bad JSON and 0 substring misses.
- **Worked — hard negatives paid off.** The 1,500-row train set used hard-negative weight 4 and 134 empty hard-negatives. All three iteration-1 students beat the teacher: 0.8B 0.9573 (+0.7013 over base), 4B 0.9522, 2B 0.9477.
- **Didn't — the 0.8B never got an on-device number.** The log ends at "ready for local GGUF quantization & `score_local.py` on M2 8 GB", so Pick 2 had no quantized score for the highest-scoring student.

**The `--timeout 0` lesson.** In llama.cpp b11669, `--timeout 0` means a *zero-second* HTTP read
timeout, not "no timeout". cpp-httplib returned immediately, so random rows got HTTP 400 with an
empty body and no server-log error — it looked like a flaky scorer. Omitting `--timeout` (default
600 s) fixed it; both final 150-row runs then completed on the first attempt. Never add
`--timeout 0` to `llama-server` in this repo.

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
