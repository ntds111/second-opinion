# AGENTS.md

These instructions apply to every coding agent in this repo. opencode, Codex and Cursor read this file natively; Claude Code reads it through `CLAUDE.md`. Keep this file short and put details in the linked files.

## What we're doing
We're building a project at **Big Berlin Hack 2026** in Berlin, Sat 28 – Sun 29 Nov 2026.
- **Hard deadline: Sun 29 Nov 2026, 14:00 CET.** Nothing counts after it.
- The full brief (tracks, judging, rules, schedule, partner intel, open questions) is in **[HACKATHON.md](HACKATHON.md)**. Read the section for our track before you plan any work.
- **Our track: Distil Labs "Going Offline".** Project: **tofu-redact**. **[PLAN.md](PLAN.md) is the one plan**: team, how we work, spec, timeline and milestones.
- **We race, we don't split:** Nurgul and Shashwat each build every milestone with their own agents on `<name>/` branches, then pick the better build. PLAN.md section 0 says what is shared, your branch prefix and what you must never touch. Agent setup and prompts: **[docs/PROMPTS.md](docs/PROMPTS.md)**.
- **Non-negotiables:**
  - At least 4 partner technologies, each one doing real work.
  - A public GitHub repo with a README covering setup and documenting every API, framework and tool used.
  - A 2-minute demo video.
  - Code written new at the hackathon (boilerplates are fine).
- **distil labs rules** (organizer briefing, Sat 28 Nov). Full detail in HACKATHON.md, track 5, "Organizer briefing":
  - Train only on the distil labs platform, using the official `hackathon.md` flow (not `onboarding.md`). Teacher: GLM 5.3.
  - Student ≤ 4B. The final model runs **offline on our own device** (cloud inference is only for prototyping). State the hardware in the submission.
  - Submit our test set. **Lift over the base model on it is 40% of the score.**
  - Thinking at inference only if teacher and student were trained with thinking on.
  - Measure the quantized model on our own device, not just the full-precision one.
  - Their `hackathon.md` is our skill `.agents/skills/distil-hackathon/`. Its `examples/tools/` scripts are in `model/tools/`; run the local-model steps from `model/`. See [model/README.md](model/README.md).
- We're also going for Aikido's **"Most Secure Build"**, so treat security as a feature.

## Ground rules
1. **Demo first.** Build the thinnest end-to-end path that demos well, then widen it. Cut scope before you cut demo quality.
2. **Never put secrets in git.**
   - Keys live in `.env` (gitignored). Add every new variable to `.env.example` with a placeholder and a comment.
   - Never print keys in logs, output or commits. Organizers revoke Gemini keys that get pushed to GitHub.
3. **Verify before you say "done".** Run the relevant lint, typecheck and tests, or run the app. Say how you verified.
4. **Keep diffs small and focused.** One task per branch. Don't reformat or refactor code you weren't asked to touch.
5. **Add dependencies sparingly.** Prefer well-known packages, pin versions and commit lockfiles. Every dependency shows up in the security scan.
6. **Don't guess APIs, model IDs or endpoints.** Check current docs first (context7, vendor docs or their MCP servers); model names change monthly.
   - Current IDs as of 2026-11-26 (verify before hardcoding):
     - Gemini: `gemini-4-hydrogen` (fast default, free tier), `gemini-4-carbon` (strongest), `gemini-3.8-flash` (cheap)
     - Claude: `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`
   - When writing Gemini code, check current docs with the `gemini-docs` MCP server (in `.mcp.json` and `opencode.json`), and keep model names in one config file.
   - Handle errors in the product:
     - **503** (model overloaded): retry with backoff, then fall back to another model.
     - **429** (spend cap or rate limit): surface it clearly; a human raises the cap.
7. **Document partner tech as you use it.** Each one gets a line in the README section "Partner technologies": what it is, where it is in the code, and why we use it.
8. **Record clarifications.** When organizers or mentors clarify something, update the "Open questions" or "Notes" section of HACKATHON.md.
9. **Stop for human decisions.** Agents here often run in Yolo mode with no permission prompts, so stopping is your job.
    - Ask a human first, in chat.
    - Ask before anything irreversible or outward-facing:
      - pushing or merging to `main`
      - deploying
      - deleting data or branches
      - publishing or making a repo public
      - sending SMS, email or other messages to real people
      - changing keys
      - spending beyond the task
    - Also ask before product or scope decisions that the task doesn't settle.

## Working in parallel (two humans, several agents each)
- **One agent = one git worktree = one `<name>/` branch.** Agents never edit the human's main checkout. Setup: docs/PROMPTS.md.
- **Stay in your lane.** Touch only the paths your role owns (PLAN.md section 0), and never the other person's branches or `model/tofu-redact-detector-<other>/`.
- **The shared contract** (`data/labels.md`, `model/shared/`, `data/test.jsonl`, the `detect()` interface) changes only through a PR both humans approve.
- Agent PRs go into `<name>/main`; only a pick winner goes into `main`. Rebase before opening a PR. Humans merge, one PR at a time.
- After Pick 1, partner integrations are GitHub issues on `main`; **the issue assignee is the lock**.
- Post a one-line status when you finish or get blocked: `just notify "..."`.

## Repo map and commands
| Path | What |
|---|---|
| `PLAN.md` | the one plan: team, how we work, spec, timeline |
| `HACKATHON.md` | event facts: rules, judging, distil labs briefing, open questions |
| `docs/PROMPTS.md` | agent setup (worktrees) and copy-paste prompts |
| `docs/templates/PROJECT_README.md` | template for the final README (M5) |
| `model/` | distil labs: `tools/` (merge, score_local), `shared/` (contract), one project dir per person |
| `src/`, `tests/`, `eval/`, `data/`, `infra/` | the app, created by the agents (PLAN.md section 8) |
| `scripts/`, `justfile`, `.mcp.json`, `opencode.json` | tooling and agent configs (edit the two JSON files by hand) |

Commands: `just setup` (once per clone), `just doctor` (tools and keys, never prints values), `just scan` (gitleaks + trivy), `just notify "msg"` (team Discord), `just opencode`. App commands (`uv run pytest`, `uv run tofu-redact …`) once agent B has scaffolded the project.
