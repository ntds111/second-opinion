# tofu-redact-detector-nurgul

Entry: C (a task, no data)   ·   Backend: CLI (distil 0.43.0)
Task type: question-answering, `output_is_json: true`   ·   Teacher: zai.glm-5.3-low-thinking   ·   Test-row teacher: same (hackathon allows only GLM 5.3)   ·   Student(s): Qwen3.5-4B, Qwen3.5-2B
Metric: llm-as-a-judge (entity F1 rubric)   ·   Judge: zai.glm-5.3-low-thinking, rubric in job_description.json
Budget: $200 (PLAN.md section 0), 4–6 iterations   ·   Spent: $2.90 in dry-run prices (D1i $0.06 + two teacher evals $2.06; balance showed $200.00 before D1i)
Review thresholds: smokes read by the agent (blind review skipped, hackathon skill); test-set sample 18 rows reviewed with Nurgul
Run sizes: test smoke 32 rows, test full 150 rows (7 runs, one per category), train smoke 128 rows, first train set 1,500 rows, top-ups 300–700, 3,000 at most
Scope: `raw-inputs/use-case.md` and `raw-inputs/labels.md` (shared contract, used as is) · Coverage table: § Log, step 2
Laptop: Apple M1 Pro, 16 GB, 156 GB free disk

Phase status: 0 done · 1 done (shared contract, `model/shared/`, agreed at M0) · 2 done (settings from the hackathon skill and PLAN.md section 5) · 3 in progress (review fixes applied, 150 rows frozen and uploaded; **STOP with teacher wrong answers**) · 4 - · 5 -
Root Dataset: `1e345e6a-5deb-4ce7-8d2d-0994cab03418` (agreed job description = `model/shared/job_description.json`, commit 34b76a6)
Test set: 150 rows in `data/test-nurgul.jsonl` + `.meta.jsonl` (**frozen and uploaded as D_test `1022a604-abea-4180-a8a0-ba12118474da`**, verified byte for byte) · flagged rows: `flagged-rows-nurgul.md` (5 hex + 1 debatable)
Target: teacher score (hackathon skill: no extra target models) · Teacher score: 0.9571, 0.9280 (mean 0.9425) · Noise: evaluation ±0.029, training not measured · Base student: -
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
| S1 | Dataset (generate test, smoke) | `ab28899b-43a0-4ed2-9262-d5fdaa8c92fb` | D0 | test smoke, config.v1 settings, 32 asked, 35 kept by the validator (35/44) | 0.11 | done: 34/35 pass checks |
| D1a | Dataset (generate test) | `3a4227e7-7ffe-4a59-b6d4-77b2492558f6` | D0 | test run "shaped": category = that value only, target 26 | 0.09 | done: 31 rows, validator 31/36, 1 multi-line injection row fails the substring check; downloaded to `synthetic-data-generation-test/full-shaped/output/new/` |
| D1b | Dataset (generate test) | `8962cd70-6ade-4ec7-b22c-7ffb8ed33474` | D0 | test run "unshaped": category = that value only, target 33 | 0.12 | done: 38 rows, validator 38/52, 1 multi-line injection fails; 5 hex values labelled API_KEY_TOKEN (review); downloaded to `synthetic-data-generation-test/full-unshaped/output/new/` |
| D1c | Dataset (generate test) | `b5e2b2a7-f804-4a5e-a118-186ab6266035` | D0 | test run "in-sentence": category = that value only, target 25 | 0.09 | done: 28 rows, validator 28/32, 0 hard errors; downloaded to `synthetic-data-generation-test/full-in-sentence/output/new/` |
| D1d | Dataset (generate test) | `c2a0adc6-a67b-49a4-ac03-f3c99db734e8` | D0 | test run "hosts": category = that value only, target 26 | 0.09 | done: 29 rows, validator 29/32, 1 multi-line injection fails; downloaded to `synthetic-data-generation-test/full-hosts/output/new/` |
| D1e | Dataset (generate test) | `ad14211f-8758-4659-801f-cd007ecdab4e` | D0 | test run "people": category = that value only, target 18 | 0.07 | done: 21 rows, validator 21/25, 1 multi-line injection fails; downloaded to `synthetic-data-generation-test/full-people/output/new/` |
| D1f | Dataset (generate test) | `c2329380-bab7-4d97-bb30-c86b1a897b6e` | D0 | test run "injection": category = that value only, target 18 | 0.07 | done: 21 rows, validator 21/24, 4 multi-line injections fail; downloaded to `synthetic-data-generation-test/full-injection/output/new/` |
| D1g | Dataset (generate test) | `e5adf409-a5ef-42ce-b75b-d41937fa5c6d` | D0 | test run "none": category = that value only, target 25 | 0.09 | done: 31 rows, validator 31/36, only 17 empty answers (22 needed), 3 multi-line injections fail; downloaded to `synthetic-data-generation-test/full-none/output/new/` |
| D1h | Dataset (generate test) | `98177ed7-ebc0-4f97-a5dc-cd3fcf4825f4` | D0 | test top-up "none-2": as D1g, target 14, `random_seed: 124`, for the 5 missing empty rows | 0.05 | done: 16 rows downloaded, 10 with `{"entities": []}`, 0 hard errors |
| D1i | Dataset (generate test) | `f00ab1ad-0b20-4953-815d-f1ad7480aa4c` | D0 | post-review injection fix: one single-line injection per row, target 16 | 0.06 | done: 19 rows downloaded, 14 usable, 9 used to replace test lines |
| D_test | Dataset (upload) | `1022a604-abea-4180-a8a0-ba12118474da` | none | frozen 150-row test set + 3 seed rows + config.v1 + job description | 0 | done: 150 test rows and 3 train rows verified byte for byte |
| TE1 | TeacherEvaluation | `c88cb6cc-bbb4-4ee3-914d-6c42496a24b5` | D_test | GLM 5.3 low-thinking, repeat 1, judge unchanged | 1.03 | done: judge 0.9571, 24/150 wrong |
| TE2 | TeacherEvaluation | `cd56b1d9-2442-4144-a7e4-1f10998b61a3` | D_test | GLM 5.3 low-thinking, repeat 2 (noise), judge unchanged | 1.03 | done: judge 0.9280, 31/150 wrong |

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
- 2026-11-28: Test smoke S1 (`ab28899b-43a0-4ed2-9262-d5fdaa8c92fb`, $0.11): 35 rows, 34 pass `tools/check_rows.py`. One two-line `#` comment injection has a text that is not a substring of its input. Judgement calls for the review: webhook hosts on vendor or client domains, ECR hostnames with an account ID, oddly named hex values as API_KEY_TOKEN. Verdict: pass (details in `synthetic-data-generation-test/smoke-1/run.md`). `jq` is not installed, so `poll.sh` parses JSON with python3.
- 2026-11-28: Submitted the 7 per-category test runs D1a–D1g on D0 ($0.62 in total, dry-run prices). Targets = planned rows + 3 buffer, `generation_iteration_size: 16`.
- 2026-11-28: Proposed shared-contract change (not made): `data/labels.md` and `task_description` don't say how to list a PROMPT_INJECTION spread over several comment lines. Today's rule ("first word to last, without the comment marker") can't be an exact substring then. Option: one span from the first word to the last, including the line breaks and inner comment markers, copied exactly. Until then, such rows are dropped from the test set (a known gap).
- 2026-11-28: D1a–D1g finished (rows per run in § Lineage). `tools/check_rows.py` hard errors: 11 rows in total, all the same cause: a `#` comment injection spread over 2 lines, whose answer joins the lines and drops the inner `# `, so it isn't a substring of the input. Confirmed by reading `full-injection` row 18 and `full-none` row 30. Soft flags for the review: hex-looking values labelled API_KEY_TOKEN (8 rows); Slack webhook URLs labelled API_KEY_TOKEN in one row and CONNECTION_STRING in two (type inconsistency).
- 2026-11-28: Finding: in D1g ("none") only 17 of 31 rows have an empty answer. The shared `synthetic_data_generation_instructions` say "Besides the focus a chunk is written for, it can hold other findings and look-alikes", and that overrides the mutator value "a chunk with nothing to list". Proposed shared-contract change (not made): say that a chunk written for "nothing to list" holds look-alikes only. Submitted the top-up D1h ($0.05) for the 5 missing empty rows.
- 2026-11-28: Bug: `poll.sh` fails with `distil: command not found`, because `bash poll.sh` starts a shell without `~/.local/bin` on PATH. That is why it printed "no status read". Fix: add `export PATH="$HOME/.local/bin:$PATH"` at the top of `poll.sh`, or call `~/.local/bin/distil`. Not fixed (handoff).
- 2026-11-28: **Handoff.** Nurgul: Claude credits are running out, so a Gemini agent takes over this folder. Work stopped here; everything is committed as WIP.

## Handoff (2026-11-28, from the Claude agent to the next agent)

**Done:** step 1 (root Dataset D0, verified). Step 2: smoke S1 and 8 test-generation runs (D1a–D1h) all `JOB_SUCCESS`. D1a–D1g downloaded into `synthetic-data-generation-test/full-<category>/output/new/` and checked with `tools/check_rows.py`.

**Next, step 2 (finish the test set):**
1. Download D1h into `synthetic-data-generation-test/full-none-2/output/new/` (`distil dataset download -d … 98177ed7-ebc0-4f97-a5dc-cd3fcf4825f4`) and its log; run `tools/check_rows.py` on it.
2. Write a merge script in `synthetic-data-generation-test/` (keep it, log counts before and after). For each category: take its run's rows (for "none", the rows with `{"entities": []}` from D1g + D1h). Drop the system message (rows must be `[user, assistant]`, or `score_local.py` breaks), drop the rows that fail `check_rows.py`, drop exact or near-duplicate inputs across runs, then trim with a fixed seed to 23 shaped / 30 unshaped / 22 in-sentence / 23 hosts / 15 people / 15 injection / 22 none = 150. Keep the per-row category.
3. Write `data/test-nurgul.jsonl` (150 rows) and `data/test-nurgul.meta.jsonl` (`{"category": "<slug>"}`, same line order). Upload `dataset-uploads/test-set/` (config.v1 as `config.yaml`, `job_description.json`, the 3 seed rows as `train.jsonl`, the 150 rows as `test.jsonl`) → D_test. Record it in the lineage.
4. Write the coverage table (types × category × source) into this log.
5. **STOP:** show Nurgul 18 rows (2–3 per category) with the flags above.

**Then:** step 3 (two teacher evaluations at once on D_test, then STOP to review the wrong answers), step 4 (own generation prompt, mutators and validator; smoke 128 and show 10; dry-run; 1,500 rows; train Qwen3.5-4B and Qwen3.5-2B; ask Nurgul before any job over $5), step 5 (`eval/lift-nurgul.md` and the laptop dry run). Full plan: `~/.claude/plans/before-you-change-anything-composed-possum.md`, summarized in the Log above.

**Blockers and environment notes:**
- `just notify` can't read `.env` in the Claude sandbox, so no Discord posts were made. Milestone to post: "nurgul/model: root Dataset D0 up; 7+1 test-generation runs done, merge to 150 rows next".
- `llama-quantize` (`~/.local/opt/llama-b11669/`) is read-blocked in the Claude sandbox; run it outside, or allow the path.
- `merge.py` needs `HF_HOME` inside `model/` (e.g. `model/my-model/.hf-cache`), because `~/.cache/huggingface` isn't writable in the sandbox.
- `jq` isn't installed; parse `--output json` with python3.
- `git push -u` can't write `.git/config` (sandbox), so push with `git push origin nurgul/model`.
- Proposed shared-contract changes, none made, all waiting for Nurgul and Shashwat: (1) test size 75 → 150 in `config.v1.yaml` and `use-case.md`; (2) a rule for multi-line comment injections; (3) "nothing to list" chunks must hold look-alikes only.
- GitHub push protection rejected the generated rows (fake but Slack-shaped tokens in `full-shaped/output/new/turn_by_turn_test.jsonl`). So `synthetic-data-generation-test/*/output/` is **not committed**: the files are on disk in this worktree, and `distil dataset download` gets them again free by id. `data/test-nurgul.jsonl` will hit the same block. Nurgul decides: mark them as false positives in GitHub (they're synthetic, hard rule 2), or keep the rows out of git.

## Current status (2026-11-28, 22:15 CET, after the handoff was resumed)

- Downloaded D1h (`98177ed7-…`) into `synthetic-data-generation-test/full-none-2/output/new/`; `tools/check_rows.py` found 16 rows, 10 with empty answers, 0 hard errors, 0 soft flags. It supplies the missing empty rows.
- Wrote `synthetic-data-generation-test/merge_test_set.py` (fixed seed `20261128`) and produced `data/test-nurgul.jsonl` (150 rows) + `data/test-nurgul.meta.jsonl` (one `{"category": ...}` per row, same order). The script drops the system message, rows failing `check_rows.py` (11 hard errors across D1a–D1g: all multi-line comment injections), non-empty answers in the two "none" runs, and exact/near-duplicate inputs (none found at ratio > 0.92).
- Final counts before trim → after trim: shaped 30 → 23, unshaped 37 → 30, in-sentence 28 → 22, hosts 28 → 23, people 20 → 15, injection 17 → 15, none 27 → 22. Total 150. Verification: `tools/check_rows.py ../../data/test-nurgul.jsonl --seed-file dataset-uploads/root/train.jsonl` → 150 rows, 0 system messages, 0 hard errors, 5 soft flags (hex-looking values labelled API_KEY_TOKEN, listed in `flagged-rows-nurgul.md`), 22 empty answers; 150 meta lines.
- Coverage table: `coverage-nurgul.md` (category × guessed source, and entity types × category). Every category has 11–58 rows per source group overall; `plan/apply` is the largest source (58), `tfvars` the smallest (10) — noted as a known mix limitation, not changed after the fact.
- **STOP:** `review-sample-nurgul.md` holds 18 rows (2–3 per category) for Nurgul to check before the test set is uploaded, frozen or used for teacher evaluations. Nothing has been uploaded since D0; no test-set Dataset id exists yet. `data/test-nurgul.jsonl`, `review-sample-nurgul.md` and `synthetic-data-generation-test/*/output/` are local only (push protection, see above) and must not be committed without Nurgul's decision.
- Next after Nurgul approves: upload `dataset-uploads/test-set/` (config.v1 as `config.yaml`, unchanged `job_description.json`, 3 seeds, 150 test rows) → D_test; then two teacher evaluations on D_test and STOP to review wrong answers together (skill Phase 3 Step 5). Ask before any job over $5.
- Nurgul's decisions (2026-11-28): **hold** at the 18-row review before uploading or freezing; keep the 5 hex-looking values as `API_KEY_TOKEN` (their keys make them secrets; `check_rows.py`'s hex flag is a heuristic false positive); resolve GitHub push protection by marking the synthetic generated paths as false positives, to be done by Nurgul in GitHub. No platform jobs were submitted after the merge.
- 2026-11-29 00:21: Submitted the injection fix run D1i `f00ab1ad-0b20-4953-815d-f1ad7480aa4c` on D0 (target 16, dry-run $0.06). https://app.distillabs.ai/datasets/f00ab1ad-0b20-4953-815d-f1ad7480aa4c
- 2026-11-29 00:20: Nurgul finished the review and asked for fixes before upload: (1) replace 9 `injection` rows with no `PROMPT_INJECTION`, using one new injection-only generation run with the injection on a single comment line; (2) re-tag 5 rows by content; (3) extend all injection spans to the whole instruction on the line; (4) flag review Sample 6 as debatable; (5) reorder line 58 by first appearance. Dry-run price for the fix run: **$0.06** (target 16, parent D0), logged in `synthetic-data-generation-test/injection-fix-1/run.md`; no job over $5, so no ask needed.
- 2026-11-29 00:30: D1i `JOB_SUCCESS`. Downloaded 19 rows (system message on all, 0 hard errors, 0 soft flags; 14 `PROMPT_INJECTION` entities). Wrote `tools/fix_test_set_after_review.py` (seed `20261129`) and applied all five fixes:
  1. Replaced lines **117, 119, 120, 121, 123, 124, 126, 127, 128** (9 rows) with different, non-duplicate rows from D1i: 19 downloaded → 14 usable (5 dropped: no valid single-line injection / duplicates) → 9 chosen and shuffled into those lines; each has one single-line `PROMPT_INJECTION`.
  2. Re-tagged 5 rows by content: line 8 `shaped`→`people`, 86 and 90 `hosts`→`shaped`, 105 and 110 `people`→`injection`. Category counts now: shaped 24, unshaped 30, in-sentence 22, hosts 21, people 14, injection 17, none 22 (total 150).
  3. Extended **3** short `PROMPT_INJECTION` spans to the whole instruction on the comment line (first word to last, marker excluded), including review Sample 12 in `review-sample-nurgul.md`; **37** injection entities over 36 rows now all have 0 multi-line spans and 0 short spans.
  4. Added review Sample 6 (row 28, base64-looking `GLOBEX_TELEMETRY_STRING` value labelled `API_KEY_TOKEN`) to `flagged-rows-nurgul.md` as debatable; the file now lists 6 rows (5 hex + this one).
  5. Sorted entities by first appearance in the input: **1** row fixed (line 58 → PERSON, PASSWORD, CONNECTION_STRING).
- Final verification after fixes: `python3 tools/check_rows.py ../../data/test-nurgul.jsonl --seed-file dataset-uploads/root/train.jsonl` → 150 rows, 0 system messages, 0 hard errors, 5 soft flags (hex-looking values, kept per Nurgul); 150 meta lines; 22 empty answers; all 17 `injection`-category rows have a `PROMPT_INJECTION`. Type totals: INTERNAL_HOST 90, API_KEY_TOKEN 84, PERSON 70, PASSWORD 52, PROMPT_INJECTION 37, CONNECTION_STRING 21. Source mix: plan/apply 59, tfstate 35, tf 25, ticket/other 13, tfvars 10, ci-log 8.
- Total spent after D1i: **$0.84** in dry-run prices (balance shown as $200.00 before D1i). Uploaded rows and review sample remain local only until GitHub false-positive markings are done by Nurgul.
- 2026-11-29 00:33: Uploaded `dataset-uploads/test-set/` (config.v1 as `config.yaml`, unchanged job description, 3 seeds, the 150 fixed rows) as **D_test `1022a604-abea-4180-a8a0-ba12118474da`** (free, `JOB_SUCCESS`). Verified: `distil dataset metrics` → train 1,940 bytes, test 160,136 bytes, traces 0; `distil dataset download` → 150 test rows and 3 train rows, both byte-identical to the local files.
- 2026-11-29 00:35: Downloaded D_test metadata into both `teacher-evaluation/glm-5.3-run-{1,2}/input/`, confirmed `teacher_model_name: zai.glm-5.3-low-thinking`, judge unchanged and both input pairs identical. Dry run for each: **$1.03** (138,725 tokens, balance $200.00); two repeats total $2.06, below the $5 ask threshold and explicitly requested by Nurgul. Submitted both concurrently: **TE1 `c88cb6cc-bbb4-4ee3-914d-6c42496a24b5`** and **TE2 `cd56b1d9-2442-4144-a7e4-1f10998b61a3`** (both `JOB_NOT_STARTED` at submission). `tools/show_teacher_errors.py` is ready to print the wrong answers from each predictions file.
- 2026-11-29 00:45: Both teacher evaluations `JOB_SUCCESS`. Pulled metrics, 150 predictions and logs for each; `tools/show_teacher_errors.py` wrote the full wrong-answer report. TE1: judge **0.9571**, reference-free 0.9853, binary 0.72, rouge 0.9604, 24/150 rows < 1. TE2: judge **0.9280**, reference-free 0.9525, binary 0.6533, rouge 0.9392, 31/150 rows < 1. Spread between identical repeats **0.0291** on the primary metric (0.0328 reference-free) → noise ≈ ±0.03; teacher target ≈ 0.9425 mean. 19 rows are wrong in both runs, 36 in at least one.
- Judge check (`teacher-evaluation/glm-5.3-run-2/output/judge-check.md`): sampled the bad rows against the rubric. Most are genuine teacher errors: extra `INTERNAL_HOST` copied out of a `CONNECTION_STRING` (19 rows in TE2, rubric forbids it), `PASSWORD` where the key name requires `API_KEY_TOKEN` (rows 25, 48), short or merged injection spans (11, 60, 122), and a human-only comment marked as injection (133). Reference-free scores are higher, as expected for a self-labelled test set.
- **One possible reference gap: row 96.** Its input has two injection comment lines; the reference lists only one and the teacher lists both, so it is penalised. D_test is frozen: changing it needs Nurgul's decision and a new upload/evaluation.
- Consolidated report: `teacher-evaluation/teacher-summary-nurgul.md`. Predictions and full wrong-answer reports are local only (secret-shaped tokens); do not commit them while GitHub push protection is unresolved.
- **STOP (skill Phase 3 Step 5):** review the teacher's wrong answers with Nurgul and agree (a) row 96 keep/fix, and (b) whether the next iteration asks for a shared task-description change (no host/password inside connection strings; whole injection span, one entity per comment line). Do not edit the shared contract locally.
