# tofu-redact-detector-nurgul

Entry: C (a task, no data)   ·   Backend: CLI (distil 0.43.0)
Task type: question-answering, `output_is_json: true`   ·   Teacher: zai.glm-5.3-low-thinking   ·   Test-row teacher: same (hackathon allows only GLM 5.3)   ·   Student(s): Qwen3.5-4B, Qwen3.5-2B
Metric: llm-as-a-judge (entity F1 rubric)   ·   Judge: zai.glm-5.3-low-thinking, rubric in job_description.json
Budget: $200 (PLAN.md section 0), 4–6 iterations   ·   Spent: $0.00
Review thresholds: smokes read by the agent (blind review skipped, hackathon skill); test-set sample 18 rows reviewed with Nurgul
Run sizes: test smoke 32 rows, test full 150 rows (7 runs, one per category), train smoke 128 rows, first train set 1,500 rows, top-ups 300–700, 3,000 at most
Scope: `raw-inputs/use-case.md` and `raw-inputs/labels.md` (shared contract, used as is) · Coverage table: § Log, step 2
Laptop: Apple M1 Pro, 16 GB, 156 GB free disk

Phase status: 0 done · 1 done (shared contract, `model/shared/`, agreed at M0) · 2 done (settings from the hackathon skill and PLAN.md section 5) · 3 in progress · 4 - · 5 -
Root Dataset: `1e345e6a-5deb-4ce7-8d2d-0994cab03418` (agreed job description = `model/shared/job_description.json`, commit 34b76a6)
Test set: - · flagged rows: -
Target: teacher score (hackathon skill: no extra target models) · Teacher score: -, - · Noise: evaluation ±-, training not measured · Base student: -
Production model: none
Best model: - · Best Dataset: -

## Rules

- 2026-11-28: the standing rules of the distil-cli skill (`SKILL.md` § Rules).
- 2026-11-28: the shared contract (`model/shared/`, `data/labels.md`) is used as is. Changes are proposed to Nurgul, never made here (PLAN.md section 0).
- 2026-11-28: never copy a test row into `train.jsonl`, seeds, prompts, mutators or the validator.
- 2026-11-28: ask Nurgul before any job over $5, and at every confirmation step of the skills.
- 2026-11-28: never touch `shashwat/` branches or `model/tofu-redact-detector-shashwat/`.
- 2026-11-28: commit and push to `nurgul/model` after each step; post each milestone to Discord.
- 2026-11-28: thinking off in training and at inference.

## Lineage

| # | Entity | Id | Parent | What it is | Cost $ | Status |
|---|---|---|---|---|---|---|
| D0 | Dataset (upload) | `1e345e6a-5deb-4ce7-8d2d-0994cab03418` | none | root: `model/shared/` unchanged (config.v1, job description, 3 seed rows); train 3, test 0, traces 0 | 0 | done |

## Ledger

(No training yet.)

## Log

- 2026-11-28: Created the project directory. `raw-inputs/` holds unchanged copies of `model/shared/{use-case.md, job_description.json, train.jsonl, config.v1.yaml}` and `data/labels.md`. `dataset-uploads/root/` holds `config.yaml` (= `config.v1.yaml`, byte for byte), `job_description.json`, `train.jsonl` (the 3 seed rows) and `use-case.md`. The files were checked with `cmp` and parse as JSON.
- 2026-11-28: Decisions by Nurgul, plan review: (1) build the test set as 7 test-generation runs on the root, one per `category` value of config.v1 (that value only, `source` mutator unchanged), with targets 23/30/22/23/15/15/22 = 150 from the 3:4:3:3:2:2:3 weights, then trim, merge and upload. This gives exact categories for `data/test-nurgul.meta.jsonl`. (2) Both students go through the laptop dry run, 4B first. (3) Add a deterministic entity-F1 local scorer next to `score_local.py`.
- 2026-11-28: Skill steps skipped or changed, and why: blind review of smokes skipped (hackathon skill, for speed; the agent reads the smoke rows instead); the training memory smoke is skipped (hackathon skill: batch 4 × 4 fits); no extra target models (hackathon skill: the target is the teacher); test rows are written by the same teacher as the train rows (hackathon: GLM 5.3 is the only teacher), mitigated by training with different generation settings.
- 2026-11-28: Proposed shared-contract change (not made): `config.v1.yaml` has `test_generation_target: 75` and `use-case.md` says "75 rows each", but PLAN.md section 6 (commit cb6f5f4) says 150 rows each. My run overrides use 150.
- 2026-11-28: Blocked: `distil billing balance` returns `Unauthorized` inside the sandbox (it can't read `~/.config/distillabs`). Waiting for Nurgul.
- 2026-11-28: Nurgul allowed reads of `~/.config/distillabs`. Balance: $200.00.
- 2026-11-28: Phase 0 done. Uploaded the root Dataset D0 `1e345e6a-5deb-4ce7-8d2d-0994cab03418` (free). The download and `download-metadata` are byte-identical to the uploaded files: train 3, test 0, traces 0. Entry C: 3 seed rows, 0 labelled test rows, 0 traces.
