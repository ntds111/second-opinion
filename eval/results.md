# Evaluation Results (`data/test-shashwat.jsonl`)

| Detector | Offline? | Leak Rate ↓ | Agnostic Leak ↓ | Precision ↑ | F1 ↑ | Hard-Neg FA ↓ | Valid JSON | ms/chunk | Size (MB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **regex** | Yes | 72.3% | 72.3% | 65.8% | **39.0%** | 41.7% | 100.0% | 0.1 | - |
| **betterleaks** | Yes | 100.0% | 100.0% | 0.0% | **0.0%** | 0.0% | 100.0% | 0.0 | - |
| **finetuned** | Yes | 2.6% | 1.1% | 97.1% | **97.2%** | 0.0% | 100.0% | 4857.7 | 774.0 |

## Per-Category Leak Rate & False Alarms

| Detector | hard_negative | internal_vs_public_host | prompt_injection | secret_in_sentence | shaped_secret | uncategorized | unshaped_secret |
|---|---:|---:|---:|---:|---:|---:|---:|
| **regex** | 0% (FA:2) | 60% (FA:0) | 50% (FA:1) | 50% (FA:0) | 0% (FA:0) | 74% (FA:35) | 50% (FA:1) |
| **betterleaks** | 100% (FA:0) | 100% (FA:0) | 100% (FA:0) | 100% (FA:0) | 0% (FA:0) | 100% (FA:0) | 100% (FA:0) |
| **finetuned** | 0% (FA:0) | 0% (FA:0) | 0% (FA:0) | 0% (FA:0) | 0% (FA:0) | 3% (FA:8) | 0% (FA:0) |
