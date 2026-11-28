# Teacher evaluations on Nurgul's test set (2026-11-29)

Teacher and judge: `zai.glm-5.3-low-thinking`, unchanged rubric. Each run cost $1.03 (dry run).

## Final (re-frozen) test set — D_test_v2 `b5f02d26-844b-4c49-9a11-a0b259c12cce`

Row 96's reference now lists both injection comments (`PROMPT_INJECTION` 37 → 38); all other rows
are byte-identical to D_test v1.

| Run | TeacherEvaluation | llm-as-a-judge | reference-free | binary | rouge | rows wrong (<1) |
|---|---|---|---|---|---|---|
| 3 | `83218136-429d-444c-9497-692022063bfa` | 0.9615 | 0.9818 | 0.7000 | 0.9538 | 24 |
| 4 | `d5e70781-0bc6-4e61-9b21-56e8c687ec76` | 0.9459 | 0.9635 | 0.6467 | 0.9445 | 26 |

Mean teacher score **0.9537**; spread between identical repeats **0.0156** (noise ≈ ±0.016).
18 rows are wrong in both v2 runs; 32 in at least one.

## Superseded (v1) test set — D_test `1022a604-abea-4180-a8a0-ba12118474da`

| Run | TeacherEvaluation | llm-as-a-judge | reference-free | binary | rouge | rows wrong (<1) |
|---|---|---|---|---|---|---|
| 1 | `c88cb6cc-bbb4-4ee3-914d-6c42496a24b5` | 0.9571 | 0.9853 | 0.7200 | 0.9604 | 24 |
| 2 | `cd56b1d9-2442-4144-a7e4-1f10998b61a3` | 0.9280 | 0.9525 | 0.6533 | 0.9392 | 31 |

Mean 0.9425 with spread 0.0291. Row 96 scored 0.923 in both v1 runs; it scores **1.0** in both
v2 runs. The overall mean rose by 0.0112, which is within run-to-run noise — only the row 96
improvement is attributable to the reference fix. Use **D_test_v2** and runs 3/4 for the target.

## What the teacher still gets wrong

Stable wrong rows in v2: 11, 13, 17, 19, 24, 48, 56, 58, 60, 62, 63, 83, 87, 90, 116, 117,
122, 124. Error kinds across the two v2 runs (a row can have several): extra host 32,
extra/missing secret or person 25, short injection span 7, extra injection 6, missing host 2.

- Dominant error: an `INTERNAL_HOST` copied out of a `CONNECTION_STRING`, which the rubric forbids.
- Wrong credential type (`PASSWORD` vs `API_KEY_TOKEN`) where the key name decides it.
- Injection spans that drop leading words or merge two comment lines into one span.

Full per-row input / reference / prediction / missing / extra:
`glm-5.3-run-{1,2,3,4}/output/wrong-answers.txt`.

## Judge check

Sampled bad rows against the rubric (`glm-5.3-run-2/output/judge-check.md`): the judge is mostly
right; reference-free scores are higher because the same teacher wrote the test set. The one
reference gap found (row 96) has been fixed in D_test_v2.

## Shared-contract proposal

PR [#23](https://github.com/ntds111/second-opinion/pull/23) proposes explicit wording for
connection strings and injection spans in `model/shared/job_description.json` and `data/labels.md`.
It is **not merged** and needs both humans' approval. If adopted, scores before/after are not
comparable and both test sets need re-freezing and re-evaluating. Nothing in this PR changes our
current D_test_v2 measurements.
