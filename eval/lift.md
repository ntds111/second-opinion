# Submitted model: lift over the base model

**Shipped model:** Qwen3.5-4B, fine-tuned on the distil labs platform (teacher GLM 5.3
low-thinking), quantized to Q4_K_M (2.5 GB), and served offline by `llama-server` on this laptop.

**Submitted test set:** `data/test.jsonl` (150 held-out rows, plus `data/test.meta.jsonl` with
one category per row). It is the frozen D_test_v2 set (`b5f02d26-844b-4c49-9a11-a0b259c12cce`),
byte-identical to `data/test-nurgul.jsonl`. No row was used for training.

**Hardware:** Apple M1 Pro, 16 GB RAM, macOS 14.5 (arm64), llama.cpp `b11669`.

| Model | Platform judge | Exact match, quantized on the laptop | Entity F1, quantized | Leak rate, quantized | Size |
|---|---:|---:|---:|---:|---:|
| Base Qwen3.5-4B | 0.598 | — | — | — | — |
| **Tuned Qwen3.5-4B** | **0.968** | **137/150 = 0.913** | **0.975** | **3.1%** | **2.5 GB** |
| Teacher GLM 5.3 low-thinking (cloud) | 0.954 (mean of 2 runs, 0.946 to 0.962) | — | — | — | cloud |

The lift over the base model on the submitted test set is **+0.370 judge points** (0.598 to 0.968,
+61.8%). The tuned student scores above its teacher's mean. Quantizing to Q4_K_M lost nothing on
exact match: the platform's full-precision model also gets 137/150.

The three metrics are different, so do not subtract one from another. The platform judge scores
answers against a rubric. Exact match counts identical JSON answers (`model/tools/score_local.py`).
Entity F1 and leak rate use typed span overlap (`eval/run_eval.py`, PLAN.md section 7).

For comparison on the same 150 rows, from `eval/results.md`:

| Detector | Offline | Leak rate | Entity F1 |
|---|---|---:|---:|
| Regex pattern finder | yes | 70.4% | 0.449 |
| Betterleaks | yes | 80.8% | 0.317 |
| Base Qwen3.5-2B, Q4_K_M | yes | 35.5% | 0.563 |
| **Tuned Qwen3.5-4B, Q4_K_M (shipped)** | **yes** | **3.1%** | **0.975** |
| Gemini 4 carbon | no | 1.1% | 0.983 |

**How the model was picked.** We trained a 4B and a 2B student. The quantized 2B scores
131/150 exact match, F1 0.960 and a 4.2% leak rate at 1.2 GB. PLAN.md's Pick 2 rule was to
cross-test both people's finalists on both test sets. Shashwat (0.8B, Q8_0) was unreachable at
the pick on Sunday morning, so by the plan's fallback rule ("if one of us is blocked at a pick,
the other's build wins by default") the better of Nurgul's two students ships. The full
iteration history is in `eval/lift-nurgul.md` and `model/tofu-redact-detector-nurgul/log.md`.
