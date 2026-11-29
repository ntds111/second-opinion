# Nurgul's model lift: base → tuned → quantized offline

Test set: frozen **D_test_v2** `b5f02d26-844b-4c49-9a11-a0b259c12cce`, 150 rows, unchanged
`task_description` and judge rubric. Teacher reference on this set: GLM 5.3 low-thinking,
mean judge **0.9537** across TE3 (`83218136-…`, 0.9615) and TE4 (`d5e70781-…`, 0.9459).

| Student | Base (platform judge) | Tuned (platform judge) | Judge lift | Quantized exact match | Quantized entity F1 | Quantized typed leak rate | Median latency |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen3.5-4B | 0.59795 | **0.96768** | +0.36972 (+61.8%) | **137/150 = 0.913** | **0.975** | **3.1%** | 2918 ms |
| Qwen3.5-2B | 0.40218 | **0.95007** | +0.54790 (+136.2%) | **131/150 = 0.873** | **0.960** | **4.2%** | 1375 ms |

Platform judge scores come from `model/tofu-redact-detector-nurgul/model-training/it1-qwen3.5-{4b,2b}/output/metrics.json` on the
full-precision tuned student. Quantized exact match comes from one run of the unmodified
`model/tools/score_local.py --show` per model; quantized entity F1 and leak rate come from
`uv run eval/run_eval.py data/test-nurgul.jsonl --detectors trained` on the same 150 rows, with
thinking off and temperature 0. **These are different metrics**: the platform uses an LLM judge
against a rubric, `score_local.py` counts exact JSON-string matches, and `run_eval.py` uses typed
span overlap (leak rate = share of true entities missed). Do not subtract one from the other.
The full F1/leak tables, including any-label variants, are in `eval/results.md`.

Other platform metrics, for the record (base → tuned): reference-free 0.62567 → 0.98376 (4B),
0.43528 → 0.96894 (2B); binary 0.22667 → 0.91333 (4B), 0.06667 → 0.88667 (2B); rouge
0.67275 → 0.98672 (4B), 0.53039 → 0.97520 (2B). The platform's tuned 4B exceeds the teacher mean;
the tuned 2B is 0.0036 below it, inside the teacher's 0.0156 repeat spread.

## Offline measurement

Hardware: **Apple M1 Pro, 16 GB RAM, macOS 14.5, arm64**, llama.cpp tag `b11669`, served by
`llama-server` on 127.0.0.1 with 16k context, one slot, `--reasoning off`. GGUF files:
4B Q4_K_M 2.5 GB, 2B Q4_K_M 1.2 GB (quantized from f16 with `llama-quantize`). Both fit and run
entirely on this laptop; no cloud inference was used for these scores. Outputs:
`model/tofu-redact-detector-nurgul/model-training/it1-qwen3.5-{4b,2b}/local/score_local.txt`
(local only, contains synthetic credential-shaped strings).

The 2B quantized model is 6 rows / 4.0 points below the 4B one. That is a gap, not a collapse;
the 2B is still far ahead of either base model and runs roughly twice as fast. Per the Pick 2
rule (smallest model within noise of the best), the 4B remains the interim best on this set;
Pick 2 also depends on Shashwat's test set, which has not been checked here. No iteration 2 was
run after these measurements.
