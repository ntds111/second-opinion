# Race plan: two parallel builds, pick the winner

> For Nurgul, Shashwat and every agent working for them. Decided Sat 28 Nov 2026, 17:20.
> This overrides the "one lane per teammate" advice in [PLAYBOOK.md](PLAYBOOK.md) and the old owner split.
> Technical rules stay in [PLAN.md](../PLAN.md); the distil labs briefing and skill still come first.

## The idea

**We don't split the work.** Each of us builds the same milestones with our own agents: the model, the
pipeline and the eval. We compare at two pick points and keep the better result.

- **Pick 1, M2 (Sat 21:00): the pipeline.** The winning `scan` pipeline goes to `main`, and both of us
  continue on it.
- **Pick 2, M3b (Sun 10:00): the model.** The best student from all our trainings ships.

**Goal for tonight (M3, Sat 23:00): each of us has a result.**
1. A trained model with its platform lift: base vs student vs teacher.
2. Its quantized score on our own laptop.
3. A results table from `eval/run_eval.py`.
4. All of it posted to Discord.

## What is shared and what is ours

For "which one worked" to mean anything, both builds must be measured the same way. So a small
**contract** is shared. It changes only through a PR that both of us approve.

| Shared (on `main`) | Path |
|---|---|
| Types and output format | `data/labels.md` |
| The model contract: `use-case.md`, `job_description.json` (system prompt + judge rubric), the 3 seed rows, `config.v1.yaml` for the root and the test-set generation | `model/shared/` |
| The frozen test set (150 rows) and its categories | `data/test.jsonl`, `data/test.meta.jsonl` |
| The detector interface: `detect(chunk: str) -> list[dict]`, each `{"text": str, "type": str}` | this file |

| Ours (each person separately) | Path or name |
|---|---|
| distil labs account and credits ($200 each) | own login |
| distil-cli project directory and run log | `model/tofu-redact-detector-<name>/` (`log.md`) |
| What we try in training: generation prompt, mutators, validator, top-ups | inside our project directory |
| All code, until a pick | branches `<name>/*`, integration branch `<name>/main` |
| Lift table | `eval/lift-<name>.md` |

`<name>` is `nurgul` or `shashwat`. Agents never touch the other person's branches or project directory.

## Timeline

### Saturday

| Time | Together | Each of us, with our agents |
|---|---|---|
| **17:30–18:00** | **M0 kickoff.** Agree `data/labels.md`. Draft `model/shared/` together (use-case answers, `task_description`, judge rubric, 3 seed rows) and merge it. Ask the organizers any open question before 18:00, when their one-on-ones end. | Setup on both laptops: `distil auth`, `distil billing balance`, `distil skill install`, `brew install llama.cpp`, `just setup`, `.env` with `DISCORD_WEBHOOK_URL`. Post the distil account email in `#general` on their Slack for the $150. |
| **18:00–18:45** | — | **Agent A** uploads the root Dataset from `model/shared/` to our own account, then runs Phase 3 make-rows: **75 test rows each**. **Agents B and C** start: pipeline, and detect + eval + fixtures. |
| **18:45–19:15** | **Test set.** Merge both halves into `data/test.jsonl` (150 rows, drop duplicates). Each of us reviews 10 rows. Fix anything that doesn't look like a real engagement. | — |
| **19:15–19:45** | **Teacher rounds.** Each runs a teacher evaluation on the merged set; the two runs give the noise. Read the teacher's wrong answers together and agree the prompt fix. At most 2 rounds tonight. **Freeze** the prompt and the test set and merge them to `main`. | — |
| **19:45–20:15** | — | **M1.** Agent A writes **our own** generation instructions, mutators and validator. This is where our two builds differ. Smoke 128 rows (read 10), price it with `--dry-run`, generate 1,500, then **train `Qwen3.5-4B` and `Qwen3.5-2B` at once**. |
| **20:15–21:00** | — | B and C: `tofu-redact scan` runs end to end with Wi-Fi off, using the **base** model on local `llama-server`. First rows in `eval/results.md`. |
| **21:00–21:15** | **Pick 1 (M2).** Compare both `<name>/main` branches: tests green; `scan` on both engagement fixtures; regex-only leak rate and false alarms on `data/test.jsonl`. Merge the winner to `main`. The other build's best parts become follow-up PRs. | — |
| **21:15–22:45** | — | Trainings finish (4B takes about 50 min). Agent A: platform scores into `eval/lift-<name>.md`, then the **laptop dry run** (merge → GGUF → Q4_K_M → `llama-server`) and `score_local.py` on the quantized model. Agent C: `run_eval.py` with our model on the winning pipeline. Integration workers start on `main` (see below). |
| **22:45–23:15** | **M3: today's output.** Both post lift, quantized score and results to Discord. Error review together: platform failure logs and `eval/errors.md`. Each of us picks **one** change for iteration 2. | — |
| **23:15–23:45** | — | Agent A: top-up of 300–700 rows with that one change, then train again. It runs overnight. Queue only low-risk overnight tasks (tests, README draft). Sleep. |

### Sunday

| Time | What |
|---|---|
| 08:00–10:00 | Each: read the iteration-2 scores and failure logs. Run iteration 3 only if it can finish by 10:00. |
| **10:00, Pick 2 (M3b)** | Compare every student of both of us on platform score, quantized local score and size. Ship the **smallest model within noise of the best** (smaller hardware scores higher). Its `lift-<name>.md` becomes `eval/lift.md`, with the hardware line. |
| 10:00–11:00 | **M4, feature freeze at 11:00.** Integrations green, final model swapped in. |
| 11:00–12:30 | M5: video and README. |
| **13:30** | M6: submit (form, video, repo, test set, hardware, Aikido screenshot, competition opt-in). |

## Partner integrations: built once, on `main`, after Pick 1

A second copy of these adds nothing to the model or the score, and they need the picked pipeline. So they
are the one place we split. Each is a GitHub issue; the assignee is the lock.

| Issue | Fleet |
|---|---|
| ClickHouse: `stats.py` (chDB) + `tofu-redact stats` | Nurgul |
| GitHub Action: `infra/`, `action.yml`, `demo-plan.yml` green on a demo PR | Nurgul |
| Vonage: `vault.py` + `tofu-redact reveal` | Shashwat |
| Google Cloud Secret Manager via WIF, plus the Aikido scan and screenshot | Shashwat |

## Agents per person

Up to 4 at once on a laptop. All of them follow AGENTS.md. They post one-line status updates with
`just notify "..."` when they finish or get blocked.

| Agent | Where it runs | Branch | Owns |
|---|---|---|---|
| **Coordinator** | Claude Code (Opus) on the main checkout in Orca | — | dispatches B and C, merges our workers into `<name>/main` after we say go |
| **A: model** | **our own Claude Code tab**, in a worktree. We talk to it: the distil skill needs our answers and confirmations | `<name>/model` | `model/tofu-redact-detector-<name>/`, `eval/lift-<name>.md` |
| **B: pipeline** | Orca worker (claude Sonnet or opencode on `gemini-4-carbon`) | `<name>/pipeline` | `pyproject.toml`, `uv.lock`, `src/tofu_redact/` except `detect.py`, `tests/` |
| **C: detect + eval** | Orca worker | `<name>/eval` | `src/tofu_redact/detect.py`, `eval/` except `lift-*.md`, `data/fixtures/` |

## Copy-paste prompts

Replace `<name>`, `<other>` and the laptop line before pasting.

### Coordinator (Orca, Claude Code on the main checkout)

```text
You are my coordinator for tofu-redact. I am <name>. Read AGENTS.md, PLAN.md, HACKATHON.md
"Our project" and docs/RACE.md. We race: <other> builds the same milestones in parallel, and we pick
the better build at M2 (Sat 21:00) and M3b (Sun 10:00). You plan and dispatch; you don't write code.
Rules: all my branches start with <name>/. Never touch <other>/ branches or
model/tofu-redact-detector-<other>/. Shared files (data/labels.md, data/test.jsonl, model/shared/)
change only by a PR both of us approve. No test row ever goes into training data (PLAN.md hard rule 4).
Create branch <name>/main from main. Start two workers, each in its own child worktree, with the
briefs in docs/RACE.md: "Agent B: pipeline" and "Agent C: detect + eval". When a worker finishes,
review its diff, start a reviewer worker on it, and ask me before merging it into <name>/main.
Post a one-line status with `just notify` whenever a worker finishes or is blocked.
```

### Agent A: model (your own Claude Code tab, in a worktree on `<name>/model`)

```text
I am <name>. Let's start the hackathon: use the distil-hackathon skill, which runs on distil-cli.
First read PLAN.md sections 2, 5 and 6, docs/RACE.md and model/shared/. They answer Phase 1:
task, input, output, 3 examples, costly mistakes. My laptop: <chip>, <RAM> GB.
Project directory: model/tofu-redact-detector-<name>/, with log.md as the run log. Use the shared
contract in model/shared/ and data/labels.md as it is; propose changes, never make them.
Tonight, in this order, stopping where it says STOP:
1. Upload the root Dataset from model/shared/ to my account.
2. Phase 3 make-rows: 75 test rows. STOP: we merge both halves into data/test.jsonl.
3. Teacher evaluation on data/test.jsonl. STOP: we review the teacher's wrong answers together.
4. After the freeze: my own generation instructions, mutators and validator (PLAN.md section 6).
   Smoke 128 rows and show me 10. Price with --dry-run. Generate 1,500 rows.
   Train Qwen3.5-4B and Qwen3.5-2B at once.
5. When training is done: platform scores (base, student, teacher) into eval/lift-<name>.md.
   Then the laptop dry run from model/ (model/README.md): merge, GGUF, Q4_K_M, llama-server on
   :8080 with thinking off, and score_local.py. Add the quantized score, file size and speed.
Stop and ask me at every confirmation step in the skill and before any job over $5. Never copy a
test row into train.jsonl, seeds, prompts, mutators or the validator. Commit and push to
<name>/model after each step, and post each milestone with `just notify`.
```

### Agent B: pipeline (Orca worker brief)

```text
Build the tofu-redact core pipeline from PLAN.md sections 3, 4 and 12, on branch <name>/pipeline.
You own pyproject.toml, uv.lock, src/tofu_redact/ (all except detect.py) and tests/.
- uv project, ruff and pytest. Only the dependencies PLAN.md section 12 allows.
- chunker.py: per file, chunks of about 40 lines / 1,500 chars, keeping file and line numbers.
- regex_rules.py: high-precision secret patterns, .tfstate sensitive attributes, hidden Unicode
  (flag and strip). Betterleaks as an optional external binary.
- redact.py: merge regex and model spans (the model can only add), consistent placeholders per
  value across files ([PASSWORD_1]), stable host pseudonyms (db-host-1), injections masked.
  Redacted HCL and JSON must still parse. Fail closed.
- cli.py: `tofu-redact scan <dir>` (redacted copy in <dir>.redacted/, summary on stderr, never
  original values) and stdin to stdout.
- The model step calls tofu_redact.detect.detect(chunk: str) -> list[dict], each
  {"text": str, "type": str}. Until detect.py exists, use a stub that returns [].
- No network calls anywhere in your files.
Done when: `uv run pytest` is green and `uv run tofu-redact scan` on a small fake fixture works
with Wi-Fi off. Report the commands you ran.
```

### Agent C: detect + eval (Orca worker brief)

```text
Build tofu-redact's detector client, eval and demo fixtures from PLAN.md sections 5, 7 and 11,
on branch <name>/eval. You own src/tofu_redact/detect.py, eval/ (except lift-*.md) and
data/fixtures/. You never write or edit training data, seeds or data/test.jsonl.
- detect.py: detect(chunk: str) -> list[dict], each {"text": str, "type": str}. It calls the
  OpenAI-compatible API of llama-server on 127.0.0.1:8080 (httpx), always sending the frozen
  system prompt from model/shared/job_description.json. Validate with pydantic, retry once on
  bad JSON, then return [] and log it (the regex results still stand). Only 127.0.0.1.
- eval/run_eval.py: scores detectors on data/test.jsonl (until it is frozen, use 5 fake rows in
  eval/fixtures/). Rows: regex only, Betterleaks only, base model, trained model, hybrid, Gemini
  (google-genai, model ID in eval/config, marked "not offline"). Writes eval/results.md, .csv and
  eval/errors.md, per type and per category (data/test.meta.jsonl). Use the matching rule in
  PLAN.md section 7.
- data/fixtures/engagement/: the demo folder from PLAN.md section 11, all fake, obviously fake
  secrets.
Done when: run_eval.py prints the regex-only row on the fixture rows, and detect() returns valid
output from the base model on llama-server. Report the commands you ran.
```

## Pick rules (so we decide in 15 minutes, not an hour)

- **Pick 1 (pipeline):** tests green, `scan` works offline on both fixtures, lower leak rate with no
  more false alarms on `data/test.jsonl`, simpler code if it's a tie. The other build's better
  pieces (a regex rule, a test) come over as small PRs.
- **Pick 2 (model):** the highest platform score, then the quantized local score; the smallest size
  within noise of the best wins. Both iteration logs go into the README as "what worked and what
  didn't".
- If one of us is blocked at a pick, the other's build wins by default. Nobody waits.
