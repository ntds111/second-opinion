# Lift Report — Shashwat (`tofu-redact-detector-shashwat`)

> Hardware: **Apple M2, 8 GB RAM, macOS** · Quantization: **`Q8_0`** (`my-model.gguf`, **774 MB**) · Serving: `llama-server` (`b11669`) on `127.0.0.1:8080`, `--reasoning off`, Wi-Fi off.

## 1. Official Platform Lift + Local Quantized Score (`data/test-shashwat.jsonl`, 114 rows)

| Model | Platform Score (`llm-as-a-judge`, Entity F1) | Exact Match (`binary`) | Quantized Local (`score_local.py`) | Local `eval/run_eval.py` F1 | Size on Disk | Median ms/chunk |
|---|---:|---:|---:|---:|---:|---:|
| Base `Qwen3.5-0.8B` (untrained) | `0.2560` | `0.0263` | — | — | `774 MB` | — |
| Base `Qwen3.5-2B` (untrained) | `0.4353` | `0.0702` | — | — | — | — |
| Base `Qwen3.5-4B` (untrained) | `0.5872` | `0.2193` | — | — | — | — |
| **`Qwen3.5-2B` fine-tuned (it1)** | `0.9477` | `0.8509` | — | — | — | — |
| **`Qwen3.5-4B` fine-tuned (it1)** | `0.9522` | `0.8596` | — | — | — | — |
| **Winner: `Qwen3.5-0.8B` fine-tuned (it1)** | **`0.9573`** (**`+0.7013` lift**) | **`0.8596`** | **`100/114` (`0.877`)** | **`97.2%` F1** (`1.1%` agnostic leak) | **`774 MB`** | `3,855–4,858 ms` |
| Teacher (`zai.glm-5.3-low-thinking`) | `0.9306` (`±0.0020`) | `0.7281` | — | — | — | — |

## 2. Key Takeaways (What Worked)
1. **Prompt tightening before training eliminated 100% of substring bugs:** An initial synthetic test check caught 6 multi-line `#` comment `PROMPT_INJECTION` mismatches; adding a single-line injection rule to `synthetic_data_generation_instructions` and `validation_instructions` dropped substring errors to **`0/1,503`** in training data.
2. **`0.8B` beat both `2B`, `4B`, AND the Teacher (`0.9573` vs `0.9306`):** With crisp 6-class task boundaries and high-signal validated synthetic data (`D4`), the `0.8B` student closed **104%** of the base-to-teacher gap and generalized with `0.0%` false alarms on hard negatives.
3. **Zero quantization loss on `Q8_0` (8 GB M2):** Quantized `my-model.gguf` (`774 MB`) achieved `87.7%` exact JSON match locally (`100/114`), slightly exceeding cloud `bf16` exact match (`86.0%`), and caught **19/19** entities in the live `tofu-redact scan data/fixtures/engagement` demo.
