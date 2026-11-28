# Teacher evaluations on D_test — Nurgul (2026-11-29)

Dataset: `1022a604-abea-4180-a8a0-ba12118474da` (frozen, 150 rows). Teacher and judge:
`zai.glm-5.3-low-thinking`, unchanged rubric. Each run cost $1.03 (dry run).

| Run | TeacherEvaluation | llm-as-a-judge | reference-free | binary | rouge | rows wrong (<1) |
|---|---|---|---|---|---|---|
| 1 | `c88cb6cc-bbb4-4ee3-914d-6c42496a24b5` | 0.9571 | 0.9853 | 0.7200 | 0.9604 | 24 |
| 2 | `cd56b1d9-2442-4144-a7e4-1f10998b61a3` | 0.9280 | 0.9525 | 0.6533 | 0.9392 | 31 |

Spread between identical repeats: **0.0291** on the primary metric (0.0328 reference-free). Treat a
student score within about ±0.03 of the teacher as noise; teacher target ≈ 0.943 mean.

Wrong in both runs: **19 rows** — 11, 13, 17, 24, 36, 48, 56, 57, 58, 62, 63, 72, 83, 87, 90, 96,
116, 122, 124. Wrong in at least one run: 36 rows. Only run 1: 5; only run 2: 12.

## What the teacher gets wrong

Counts are per row and a row can have several problems:

- **Extra `INTERNAL_HOST` taken from inside a `CONNECTION_STRING`** — 19 rows in run 2, 13 in run 1.
  The rubric says: "List the whole string once and do not also list the password or host inside it."
  This is the dominant, stable error (rows 13, 17, 56, 58, 62, 63, 87, 90, 116, 124, …).
- **Wrong credential type** (`PASSWORD` where the key name makes it `API_KEY_TOKEN`, and vice versa)
  — e.g. rows 25, 48, 24, 36, 72. The rubric says decide by the name first.
- **Injection spans**: short by a leading phrase (rows 11, 60), or two separate injection comments
  merged into one newline-span (row 122).
- **False positive on a human instruction comment** (row 133, "none" category).
- **Missing/extra person or secret in a few complex rows** (24, 36, 57, 72).

Full per-row input / reference / prediction / missing / extra output:
`glm-5.3-run-1/output/wrong-answers.txt` and `glm-5.3-run-2/output/wrong-answers.txt`.

## Judge check

Sampled the bad rows against the task description (`glm-5.3-run-2/output/judge-check.md`): the judge is
mostly right; the reference-free metric scores higher because the same teacher wrote the test set.

**One reference gap to decide: row 96.** The input has two separate injection comment lines; the
reference lists only one. The teacher lists both and is penalised. D_test is frozen: changing the row
needs Nurgul's decision and a new upload/evaluation.

## Open decisions for Nurgul

1. Keep row 96 as is, or fix the reference and re-freeze D_test?
2. For the next prompt iteration: emphasise "no host/password inside a connection string" and
   "injection span from first to last word, one entity per comment line" in the **shared** task
   description? That is a shared-contract PR, not a local edit.
