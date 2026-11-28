# Agent setup and copy-paste prompts

> For Nurgul and Shashwat. Each of us runs the same three agents (PLAN.md section 0): **A** model,
> **B** pipeline, **C** detect + eval. Replace `<name>` (`nurgul` or `shashwat`), `<other>` and the laptop
> line before pasting.

## 1. One-time setup (in your main checkout)

```bash
git fetch origin
git switch -c <name>/main origin/main && git push -u origin <name>/main
for a in model pipeline eval; do
  git worktree add -b <name>/$a ../tofu-<name>-$a <name>/main
  ln -s "$PWD/.env" ../tofu-<name>-$a/.env      # one .env for all worktrees, never committed
done
```

Open each of `../tofu-<name>-model`, `../tofu-<name>-pipeline` and `../tofu-<name>-eval` in its own VS
Code window (or terminal) and start `claude` there, or `just opencode` for a Gemini agent. Paste the
matching prompt below.

- One `llama-server` per laptop, on `127.0.0.1:8080`. A starts it; C uses it.
- B and C open their PRs **into `<name>/main`**, not `main`. You review and merge them (section 3).
- GitHub posts every push and PR to Discord, so both of us see each other's progress.

## 2. Prompts

### Agent A: model (talk to it directly)

```text
I am <name>. Let's start the hackathon: use the distil-hackathon skill, which runs on distil-cli.
First read PLAN.md sections 0, 2, 5, 6 and 10 and model/shared/. They answer Phase 1: task, input,
output, 3 examples, costly mistakes. My laptop: <chip>, <RAM> GB.
Project directory: model/tofu-redact-detector-<name>/, with log.md as the run log. Use the shared
contract in model/shared/ and data/labels.md as it is; propose changes, never make them.
Tonight, in this order, stopping where it says STOP:
1. Upload the root Dataset from model/shared/ to my account.
2. Phase 3 make-rows: my own test set of 150 rows (no merge), saved as data/test-<name>.jsonl with
   data/test-<name>.meta.jsonl (each row's category, same line order). STOP: we review 15 to 20 rows.
3. Teacher evaluation on my test set. STOP: we review the teacher's wrong answers together.
4. After the freeze: my own generation instructions, mutators and validator (PLAN.md section 6).
   Smoke 128 rows and show me 10. Price with --dry-run. Generate 1,500 rows.
   Train Qwen3.5-4B and Qwen3.5-2B at once.
5. When training is done: platform scores (base, student, teacher) into eval/lift-<name>.md.
   Then the laptop dry run from model/ (model/README.md): merge, GGUF, Q4_K_M, llama-server on
   127.0.0.1:8080 with thinking off, and score_local.py. Add the quantized score, file size, speed.
Stop and ask me at every confirmation step in the skill and before any job over $5. Never copy a
test row into train.jsonl, seeds, prompts, mutators or the validator. Never touch <other>/ branches
or model/tofu-redact-detector-<other>/. Commit and push to <name>/model after each step, and post
each milestone with `just notify "..."`.
```

### Agent B: pipeline

```text
I am <name>. Read AGENTS.md and PLAN.md (sections 0, 3, 4, 8, 12). You are agent B: build the
tofu-redact core pipeline on branch <name>/pipeline. You own pyproject.toml, uv.lock,
src/tofu_redact/ (all except detect.py) and tests/. Never touch <other>/ branches.
- uv project on Python 3.12: `.python-version` = 3.12 and `requires-python = ">=3.12,<3.13"`
  (chDB has no build for 3.15). ruff and pytest. Only the dependencies PLAN.md section 12 allows.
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
Done when `uv run pytest` is green and `uv run tofu-redact scan` on a small fake fixture works with
Wi-Fi off. Then open a PR into <name>/main, report the commands you ran, and post it with
`just notify "..."`.
```

### Agent C: detect + eval

```text
I am <name>. Read AGENTS.md and PLAN.md (sections 0, 3, 5, 7, 11). You are agent C: build the
detector client, the eval and the demo fixtures on branch <name>/eval. You own
src/tofu_redact/detect.py, eval/ (except lift-*.md) and data/fixtures/. You never write or edit
training data, seeds or any test set (data/test*.jsonl). Never touch <other>/ branches.
- detect.py: detect(chunk: str) -> list[dict], each {"text": str, "type": str}. It calls the
  OpenAI-compatible API of llama-server on 127.0.0.1:8080 (httpx), always sending the frozen
  system prompt from model/shared/job_description.json, temperature 0, thinking off, output
  capped. Validate with pydantic, retry once on bad JSON, then return [] and log it (the regex
  results still stand). Drop any entity whose text is not an exact substring of the chunk or
  whose type is not one of the 6 in data/labels.md. Only 127.0.0.1.
- eval/run_eval.py: scores detectors on a test set file given as an argument (data/test-<name>.jsonl,
  data/test-<other>.jsonl, later the submitted data/test.jsonl), with its .meta.jsonl next to it. Until a
  test set exists, use 5 fake rows in eval/fixtures/. Rows: regex only, Betterleaks only, base model, trained model, hybrid, Gemini
  (google-genai, model ID in eval/config, marked "not offline"). Writes eval/results.md, .csv and
  eval/errors.md, per type and per category (from the .meta.jsonl). Use the matching rule in
  PLAN.md section 7.
- data/fixtures/engagement/: the demo folder from PLAN.md section 11, all fake, obviously fake
  secrets.
Done when run_eval.py prints the regex-only row on the fixture rows and detect() returns valid
output from the base model on llama-server. Then open a PR into <name>/main, report the commands
you ran, and post it with `just notify "..."`.
```

## 3. Review and merge (you, in your main checkout on `<name>/main`)

```text
Review the open PR from <name>/pipeline (or <name>/eval) into <name>/main with the code-reviewer
subagent, against PLAN.md hard rules (section 3) and conventions (section 12). List real problems
only. If there are none, tell me, and merge it when I say go. Then rebase the other open
<name>/ branches on <name>/main.
```

At **Pick 1** and **Pick 2**, compare both builds by the pick rules in PLAN.md section 0. The winning
`<name>/main` gets a PR into `main`, merged by a human.
