# Two-minute demo script (hard stop at 2:00)

Seven shots, 240 voiceover words max. All on-screen material comes from this repo: the answer key is
`data/fixtures/README.md`, the scan target is `data/fixtures/engagement/`. No `~/demo-plan`.

## Preflight (before recording)

1. **Stop any other server on port 8080 first:**

   ```bash
   pids=$(lsof -ti tcp:8080); [ -z "$pids" ] || kill $pids
   lsof -i tcp:8080        # must print nothing
   ```

2. Serve the quantized student, loaded before anyone goes on stage:

   ```bash
   llama-server -m <path-to-q4_k_m.gguf> --jinja --ctx-size 16384 --parallel 1 --reasoning off --port 8080
   curl -sf http://127.0.0.1:8080/v1/models >/dev/null && echo "model ready"
   ```

   Never add `--timeout 0` (zero-second HTTP read timeout in llama.cpp b11669). Then turn Wi-Fi off
   (`networksetup -setairportpower en0 off`) and leave it off for the take.

## Shots

### 0:00–0:12 — the folder

Voiceover: "Consultants pull state into the folder their agent reads. This is Globex: invented hosts, people and secrets. Wi-Fi is off. We clean it before any model sees it."

On screen: `ls data/fixtures/engagement/`; `data/fixtures/README.md` answer key.

### 0:12–0:25 — gitleaks

Voiceover: "gitleaks finds one. Even with realistic values, about 5 of 20. Patterns know shapes; the rest needs context."

On screen: `gitleaks dir data/fixtures/engagement` → `leaks found: 1` (exit 1).

### 0:25–0:55 — the JIRA ticket

Voiceover: "Here the password is inside a sentence: Saffron-Demo-63 becomes [PASSWORD_1]. Lukas Becker and Mei-Ling Chou become [PERSON_1] and [PERSON_2]. The replica RDS endpoint becomes db-host-1. None of those have a regex shape — the model caught every one."

On screen: `data/fixtures/engagement/notes/JIRA-2041.md` beside its redacted copy.

### 0:55–1:10 — scan and main.tf

Voiceover: "Scan the whole folder with tofu-redact. In main.tf, the reworded IAM-description injection becomes [PROMPT_INJECTION_1]. The AMI ID stays readable — a hard negative we never mask."

On screen: `uv run tofu-redact scan data/fixtures/engagement`, then `cat data/fixtures/engagement.redacted/main.tf`.

### 1:10–1:35 — scores

Voiceover: "Teacher [0.95], base [0.60], tuned student [0.97] on the judge. On this laptop, the [2.5 GB] quantized student matches [137 of 150] rows. Different metrics; cloud teacher, offline student."

On screen: `eval/lift-nurgul.md` table. Bracketed values are provisional until Pick 2 fixes the model and the submitted test set.

### 1:35–1:50 — one iteration

Voiceover: "The prompt rule alone left three merged-line injection spans in smoke S2. Adding a validator reject reason for non-contiguous text gave zero in S3."

On screen: the two sentences as text (source: the 01:30 and 01:35 smoke-log entries in the model workspace).

### 1:50–2:00 — the Action

Voiceover: "The same redaction runs in the GitHub Action. Its PR comment shows [API_KEY_TOKEN_1], [CONNECTION_STRING_1], [API_KEY_TOKEN_2] — and none of the planted values."

On screen: `.github/workflows/demo-plan.yml` and the bot comment marker `<!-- tofu-redact-plan -->`.

**Hard stop:** at 2:00 stop talking and stop the recording, even mid-clause. Cut the last shot's
closing words rather than overrun; no second scenario, no untested command.
