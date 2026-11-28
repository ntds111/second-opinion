# AGENTS.md

These instructions apply to every coding agent in this repo. opencode, Codex and Cursor read this file natively; Claude Code reads it through `CLAUDE.md`. Keep this file short and put details in the linked files.

## What we're doing
We're building a project at **Big Berlin Hack 2026** in Berlin, Sat 28 – Sun 29 Nov 2026.
- **Hard deadline: Sun 29 Nov 2026, 14:00 CET.** Nothing counts after it.
- The full brief (tracks, judging, rules, schedule, partner intel, open questions) is in **[HACKATHON.md](HACKATHON.md)**. Read the section for our track before you plan any work.
- **Our track: Distil Labs "Going Offline".** Project: **tofu-redact**. Technical spec in **[PLAN.md](PLAN.md)**; team, owners and milestones in HACKATHON.md, section "Our project".
- **We race, we don't split:** Nurgul and Shashwat each build every milestone with their own agents on `<name>/` branches, then pick the better build. Read **[docs/RACE.md](docs/RACE.md)** for the rules: what is shared, your branch prefix, and what you must never touch.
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
   - When writing Gemini code, use the `gemini-api-dev` / `gemini-live-api-dev` skills, and keep model names in one config file.
   - Handle errors in the product:
     - **503** (model overloaded): retry with backoff, then fall back to another model.
     - **429** (spend cap or rate limit): surface it clearly; a human raises the cap.
7. **Document partner tech as you use it.** Each one gets a line in the README section "Partner technologies": what it is, where it is in the code, and why we use it.
8. **Record clarifications.** When organizers or mentors clarify something, update the "Open questions" or "Notes" section of HACKATHON.md.
9. **Stop for human decisions.** Agents here often run in Yolo mode with no permission prompts, so stopping is your job.
    - Ask a human first: in Orca with `orca orchestration ask`, otherwise in chat.
    - Ask before anything irreversible or outward-facing:
      - pushing or merging to `main`
      - deploying
      - deleting data or branches
      - publishing or making a repo public
      - sending SMS, email or other messages to real people
      - changing keys
      - spending beyond the task
    - Also ask before product or scope decisions that the task doesn't settle.

## Working in parallel (many agents, several humans)
- **One task = one GitHub issue = one git worktree and branch = one small PR.** Parallel agents never edit the main checkout.
- **The issue assignee is the lock.** Assign yourself, or ask a human to, before starting work.
- **Shared contracts have one owner.** Change the schema, API types, routes, design tokens and lockfiles only in the task that owns them; otherwise ask.
- Rebase on `main` before opening a PR. Humans merge, one PR at a time.
- Give each worktree its own dev-server `PORT` (and database, if any) so parallel instances don't collide.
- The team workflow and copy-paste prompts for coordinators are in **[docs/PLAYBOOK.md](docs/PLAYBOOK.md)**. The Orca mechanics are in the `fleet` skill.

## Repo map and commands
_TBD once the project is scaffolded: dev, test, lint, build, deploy, security scan._
