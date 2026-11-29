# tofu-redact-detector-shashwat

Entry: B/C (shared contract upload + Phase 3 synthgen)   ·   Backend: CLI
Task type: question-answering   ·   Teacher: zai.glm-5.3-low-thinking   ·   Student(s): Qwen3.5-4B, Qwen3.5-2B, Qwen3.5-0.8B
Metric: llm-as-a-judge (entity F1 rubric in job_description.json)   ·   Judge: zai.glm-5.3-low-thinking
Budget: $200.00 weekend credits and 4 iterations   ·   Spent: $9.38 (est) · Remaining balance: $197.56
Run sizes: smoke 128 rows, test half 100 rows (114 clean kept), first train set 1,500 rows, top-up 300-700 rows
Scope: model/shared/use-case.md

Phase status: 0 done · 1 done (shared) · 2 done · 3 done (teacher 0.9306 ±0.0020) · 4 iteration 1 done (0.8B 0.9573, 4B 0.9522, 2B 0.9477) · 5 ready for local quantization
Root Dataset: 5b072c3c-4002-48a0-8f74-22c160ea1862 (shared contract v1)
Test set: f6b72a38-7913-4702-a3aa-2e71a46e1f35 (114 clean rows; 12 empty hard-negatives; 0 substring misses)
Target: 0.9306 (zai.glm-5.3-low-thinking) · Teacher score: 0.9296, 0.9316 · Noise: evaluation ±0.0020, training not measured · Base student: 0.2560 (0.8B) / 0.4353 (2B) / 0.5872 (4B)
Best model: 0e33a0da-c494-42bb-9dcd-12e81f6365ce (Qwen3.5-0.8B, 0.9573) · Best Dataset: 7a3e5d68-7176-4629-80a6-b9d1b9d5c798

## Rules
- Follow PLAN.md section 0 & 3: test rows never go into train.jsonl, seeds, generation instructions, mutators, or validator.
- Never touch `nurgul/*` branches or `model/tofu-redact-detector-nurgul/`.
- Price every job with `--dry-run` before submitting; ask Shashwat before spending >$5 or at skill gates.
- Skipped for speed per `distil-hackathon`: blind review of smoke (read 10 rows instead) and training memory smoke (`4 x 4` batch fits 4B).

## Lineage
| # | Entity | Id | Parent | What it is | Cost $ | Status |
|---|---|---|---|---|---|---|
| D0 | Dataset (upload) | `5b072c3c-4002-48a0-8f74-22c160ea1862` | none | Root dataset copied from `model/shared/` (3 seeds, v1 contract) | $0.00 | `JOB_SUCCESS` |
| D1 | Dataset (synthgen-test) | `c4887982-4ca0-418a-a65e-ecbf3458915a` | `5b072c3c-...` | 120 synthetic test rows (`test_generation_target: 100`; 114 exact-substring clean) | $0.34 | `JOB_SUCCESS` |
| D2 | Dataset (upload) | `f6b72a38-7913-4702-a3aa-2e71a46e1f35` | `c4887982-...` (filtered) | 114 clean dev test rows + 3 seeds (`0` bad JSON, `0` substring misses) | $0.00 | `JOB_SUCCESS` |
| TE1 | TeacherEvaluation | `02b06434-1075-4ef4-8277-f5ed73a6a0e1` | `f6b72a38-...` | `zai.glm-5.3-low-thinking` on D2 (run 1) | $0.77 | `JOB_SUCCESS` (`0.9296`) |
| TE2 | TeacherEvaluation | `95940556-c2af-4bb2-a323-a21dac935e38` | `f6b72a38-...` | `zai.glm-5.3-low-thinking` on D2 (run 2) | $0.77 | `JOB_SUCCESS` (`0.9316`) |
| D3 | Dataset (synthgen-smoke) | `acd2f841-33c4-40ab-a9f0-dd7a1eaa1026` | `f6b72a38-...` | 128-row train smoke (143 new rows, 0 bad JSON, 0 substring misses) | $0.44 | `JOB_SUCCESS` |
| D4 | Dataset (synthgen-train) | `7a3e5d68-7176-4629-80a6-b9d1b9d5c798` | `f6b72a38-...` | 1,500-row train set (1,503 total, hard-neg weight 4, 0 bad JSON, 0 substring misses) | $5.05 | `JOB_SUCCESS` |
| SLM1 | SLM (`Qwen3.5-4B`) | `c0109f4d-4c4e-4e04-9583-623691af5912` | `7a3e5d68-...` | Iteration 1 `4B`, batch 4x4, 3 epochs, lr 2e-4 | $1.02 | `JOB_SUCCESS` (`0.9522`) |
| SLM2 | SLM (`Qwen3.5-2B`) | `6605adfe-6531-491c-8c26-ef3b8f6f4677` | `7a3e5d68-...` | Iteration 1 `2B`, batch 4x4, 3 epochs, lr 2e-4 | $1.02 | `JOB_SUCCESS` (`0.9477`) |
| SLM3 | SLM (`Qwen3.5-0.8B`) | `0e33a0da-c494-42bb-9dcd-12e81f6365ce` | `7a3e5d68-...` | Iteration 1 `0.8B`, batch 4x4, 3 epochs, lr 2e-4 | $0.41 | `JOB_SUCCESS` (`0.9573`) |

## Ledger, test set `f6b72a38-7913-4702-a3aa-2e71a46e1f35` (114 rows)
Target `0.9306` · Noise: evaluation `±0.0020`

| Iteration | Hypothesis | Change | Trained on | SLM | Score | Base | closed | vs best | Cost $ | Kept |
|---|---|---|---|---|---|---|---|---|---|---|
| 1a | initial 1,500-row sweep | single-line injections, no host dupes, hard-neg wt 4 | `7a3e5d68-...` (1,503 rows) | `Qwen3.5-4B` (`c0109f4d-...`) | `0.9522` | `0.5872` | `1.06` | `-0.0051` | $1.02 | yes |
| 1b | initial 1,500-row sweep | same dataset (`D4`) | `7a3e5d68-...` (1,503 rows) | `Qwen3.5-2B` (`6605adfe-...`) | `0.9477` | `0.4353` | `1.03` | `-0.0096` | $1.02 | yes |
| 1c | initial 1,500-row sweep | same dataset (`D4`) | `7a3e5d68-...` (1,503 rows) | `Qwen3.5-0.8B` (`0e33a0da-...`) | **`0.9573`** | `0.2560` | **`1.04`** | **best** | $0.41 | **best** |

## Log
- 2026-11-28: Initialized `model/tofu-redact-detector-shashwat/` from `model/shared/` (`348f477`). Uploaded `D0` (`5b072c3c-...`, $0.00).
- 2026-11-28: Generated `D1` (`c4887982-...`, $0.34, 120 rows). Filtered 6 multi-line `#` comment substring misses -> uploaded clean `D2` (`f6b72a38-...`, 114 test rows, $0.00).
- 2026-11-28: Ran TE1 (`0.9296`) & TE2 (`0.9316`) on `D2` ($1.54 total). Mean teacher target `0.9306`, noise `±0.0020`.
- 2026-11-28: Ran 128-row train smoke `D3` (`acd2f841-...`, $0.44, 143 new rows, 0 bad JSON, 0 substring misses).
- 2026-11-28: Generated full 1,500-row train set `D4` (`7a3e5d68-...`, $5.05, 1,503 total rows, 134 empty hard-negatives, 0 bad JSON, 0 substring misses).
- 2026-11-29: All 3 Iteration 1 trainings finished (`JOB_SUCCESS`): `Qwen3.5-0.8B` **0.9573** (vs 0.2560 base, **+0.7013 lift**!), `Qwen3.5-4B` **0.9522** (vs 0.5872 base), `Qwen3.5-2B` **0.9477** (vs 0.4353 base). All 3 beat the Teacher (`0.9306`). Ready for local GGUF quantization & `score_local.py` on M2 8 GB.
