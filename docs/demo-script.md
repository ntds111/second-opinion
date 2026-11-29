# Two-minute demo script (hard stop at 2:00)

One take, no re-recording. Read the numbers from this page, not from memory. The four blocks follow
the distil labs `SKILL.md` Demo section: task + live offline answer, student next to teacher with
the size difference, one iteration that failed and one that worked, and the model already served.

## Before recording (not part of the two minutes)

1. Follow `SKILL.md` → "Run it on the laptop, fast": merge, convert to GGUF, quantize to Q4_K_M,
   then serve **before** anyone goes on stage. This laptop is an Apple M1 Pro, 16 GB RAM; quantize
   the models one at a time to stay inside that memory.
2. Start `llama-server` on loopback, with thinking off:

   ```bash
   llama-server -m <path-to-q4_k_m.gguf> --jinja --ctx-size 16384 --parallel 1 --reasoning off --port 8080
   curl -sf http://127.0.0.1:8080/v1/models >/dev/null && echo "model ready"
   ```

   Do **not** add `--timeout 0`: in llama.cpp b11669 it sets a zero-second HTTP read timeout and
   causes random empty-body 400s (`model/tofu-redact-detector-nurgul/log.md`, 2026-11-29 04:30).
3. Prepare a scratch folder with one fake Terraform plan (no real secrets) and check the demo once
   with the network still up. Then turn Wi-Fi off (`networksetup -listallnetworkservices`, then
   `networksetup -setairportpower en0 off`) and leave it off for the recording.
4. Have the score table and the S2/S3 log lines open on a second screen. Keep the scratch folder
   outside git.

## Script

**0:00–0:15 — The task.**
"Consultants run `terraform state pull`, and plaintext secrets land in the folder their AI agent
reads next. `tofu-redact` cleans that folder first. The pattern finders catch known shapes; a
small model fine-tuned with distil labs catches the things only context reveals — unshaped
passwords, internal hosts, people and reworded prompt injections. It all runs here, on the laptop."

**0:15–0:50 — One live answer, network off.**
"Wi-Fi is off. Here is the folder, and here is the redaction running against the local model on
`127.0.0.1:8080`."

```bash
uv run tofu-redact scan ~/demo-plan
cat ~/demo-plan.redacted/plan.tf
```

Point at the placeholders in the redacted output — `[API_KEY_TOKEN_1]`, `[CONNECTION_STRING_1]`,
`[API_KEY_TOKEN_2]` — and say: "Same three placeholders the GitHub Action posted in its verified
PR comment; none of the planted values survive. No cloud call was made."

**0:50–1:15 — Student next to teacher, and the size difference.**
Hold up the table from `eval/lift-nurgul.md` (frozen 150-row test set):

| Model | Score | File |
|---|---|---|
| Teacher, GLM 5.3 low-thinking | 0.9537 mean judge (TE3 0.9615, TE4 0.9459) | cloud only |
| Qwen3.5-4B, tuned | 0.96768 platform judge | — |
| Qwen3.5-4B, Q4_K_M | 137/150 = 0.913 exact match | **2.5 GB** |
| Qwen3.5-2B, tuned | 0.95007 platform judge | — |
| Qwen3.5-2B, Q4_K_M | 131/150 = 0.873 exact match | **1.2 GB** |

"The tuned 4B is just above the teacher; the tuned 2B is 0.0036 below it, inside the teacher's
0.0156 repeat spread. The quantized numbers are exact-JSON matches, not the judge metric — do not
subtract one from the other. The teacher is a cloud model with no laptop artifact; the students are
1.2 GB and 2.5 GB GGUF files running entirely on this Mac, at 1375 ms and 2918 ms median per row."

**1:15–1:45 — One iteration that failed, one that worked.**
"In smoke S2, the generation prompt already said one entity per instruction line, but the teacher
still joined two `#` comment lines into one span. That left **3 merged-line injection spans** — rows
39, 40 and 92 — plus one password typo: 4 hard errors in 181 added rows. We changed one thing at a
time: kept the prompt rule and added a validator reject reason for any listed text that is not a
contiguous, character-for-character substring, and for any injection split across two comment
lines. Smoke S3 came back with **0 hard errors**, 62 `PROMPT_INJECTION` entities and **0 merged
spans** in 171 added rows. Source: `model/tofu-redact-detector-nurgul/log.md`, 01:30–01:35."

**1:45–2:00 — Close, then stop.**
"Base → tuned lifted the judge score from 0.59795 to 0.96768 on the 4B; the quantized model keeps
0.913 exact matches on-device. The same CLI, the Action and the stats all run locally. That's the
demo."

**At 2:00: stop talking and stop the recording, even mid-sentence.** Do not start a second
scenario, a dashboard, or an untested command. If a block ran long, cut the close rather than
overrunning.
