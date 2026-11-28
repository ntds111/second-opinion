# Playbook: from team decision to submission with Orca

How we build with many agents at once. The setup itself is in [setup/SETUP.md](setup/SETUP.md); the rules agents follow are in [AGENTS.md](../AGENTS.md).

## How orchestration works

```
You ──talk to──▶ Coordinator (Claude Code, Opus, in the main checkout)
                   │  orca orchestration run-create / task-create / worker-start
                   ▼
        ┌──────────┼──────────┬───────────┐
     Builder    Builder    Reviewer    Security      each in its own child worktree + branch
   (Gemini)    (Claude)    (Claude)    (Claude)      (they show up nested in Orca's sidebar)
        │          │          │           │
        └──── worker_done / ask ──────────┘──▶ Orca wakes the coordinator ──▶ reports to you
```

- **The coordinator plans and dispatches. It does not write the code itself.**
  - It creates a *Run* in Orca with one *task* per job, and starts a *worker* per task.
  - Each worker runs in a new child worktree with the agent and model the coordinator picks.
  - Then it ends its turn.
- **Workers** follow a role brief in `.agents/roles/` and commit on their own branch. When finished, they report `worker_done`.
  - If they need a decision (AGENTS.md rule 9), they send `ask`. Their sidebar icon turns amber `?`.
- **Orca wakes the coordinator** whenever a worker reports or asks. The coordinator reviews the diff, can start a reviewer or security worker on it, and summarizes for you.
- **You:**
  - approve the plan
  - answer amber `?` questions, in the worker's tab or through the coordinator
  - review diffs (Source Control panel → **Open diff**)
  - merge PRs one at a time

**Where agents run:**
- **Coordinator:** Claude Code on Opus (your Claude subscription).
- **Builders:**
  - `opencode` on the event Gemini key: `gemini-4-hydrogen` for bulk work, `gemini-4-carbon` for hard parts
  - or `claude` with Sonnet
- **Reviewer and security:** `claude`.
- **Capacity:** 4–6 agents at once on a laptop.

## This is not autopilot: agents type, humans decide

Work in **loops of 45–90 minutes**, all weekend:
1. **Pick tasks.** You and the coordinator pick the next 3–5 issues.
2. **Let workers run.** The coordinator starts workers. Meanwhile you test the app, talk to mentors, and work on the demo story and the pitch.
3. **Collect results.** Workers report back, or ask when a decision is needed. The coordinator summarizes, including the reviewer verdicts.
4. **Decide.** You look at the diffs and decide: "merge #12 and #14, #13 needs X".
5. **Check.** You walk through the demo path, adjust the plan, and start the next loop.

**The kickoff plan is a conversation,** not "here's the idea, go". You shape the demo story, architecture and task split together with the coordinator. Product decisions, taste, and what impresses the jury stay with humans.

**Overnight,** queue only well-specified, low-risk tasks: tests, polish, docs, research memos. Workers stop and wait at real decisions (AGENTS.md rule 9). Review their work in the morning.

**Who merges:**
- Workers open PRs.
- The **coordinator merges, but only after a human says go.** It proposes the order, merges with `gh pr merge`, rebases the open branches, fixes trivial conflicts and asks about real ones.
- `main` must stay demo-ready at all times.

## Phase 0: Saturday setup (humans, about 30 min)

1. **Create the project from the template.** Keep it private until shortly before submission; leaked keys are revoked when public scanners find them.
   ```bash
   gh repo create <owner>/<project> --private --template jhannesreimann/bbh26-starter --clone
   cd <project> && just setup && cp ../BigBerlinHack2026/.env .env   # or fill .env from .env.example
   ```
2. **Add teammates as collaborators.** Each of them:
   1. clones the repo
   2. runs `just setup` and fills in `.env`, with **their own** event Gemini key
   3. adds the repo in Orca
3. **Connect Aikido** to the new repo.
4. **Fill in the team and track:** HACKATHON.md → "Our team" (track, idea, who owns what), and the "Our track" line in AGENTS.md.
5. **Swap in the event key.** In Orca, Settings → Agents → OpenCode → Environment: put the event key in place of the free key.

> **Worktrees copy `.env` only when they are created.** Update `.env` in the main checkout *before* creating worktrees. Existing worktrees keep their old key.

## Phase 1: Kickoff plan (coordinator, about 30 min)

Open a Claude Code tab on the **main checkout** in Orca and paste:

```text
You are the coordinator for our hackathon project. Read AGENTS.md, HACKATHON.md
(our track: <TRACK>) and the fleet skill. You plan and dispatch; you don't write code yourself.

Our idea: <2–3 sentences>.
Partner technologies we intend to use (at least 4): <list>.
Team: <names and strengths>. Deadline: Sun 14:00, demo-first.

Write docs/PLAN.md with:
1. The 2-minute demo story, as the exact click path the jury will see.
2. Architecture and stack, and where each partner technology does real work.
3. The shared contract: data schema, API types, routes, design tokens, env vars.
4. A task list. For each task: goal, owned paths, acceptance check, role,
   suggested agent and model, and dependencies. Keep tasks to 1–2 hours.
5. Top risks, with a fallback for each.
Then stop and ask me to approve the plan. Don't create issues or start workers yet.
```

Iterate on the plan with the coordinator until you like it. This is the most important human step.

## Phase 2: Contract first

```text
Plan approved. Create one GitHub issue per task in docs/PLAN.md, labelled "agent",
each with its owned paths and acceptance check in the body.
Then run only the contract task: start one builder worker (claude, Sonnet) that scaffolds
the stack and adds the schema, API types, route stubs, design tokens, `just` commands
(dev/test/lint) and the new .env.example entries. When it reports back, review the diff,
start a reviewer worker on it, and ask me before merging.
```

Merge the contract PR before the fan-out. Every later task builds on it.

## Phase 3: Fan-out

```text
Contract is merged. Use the fleet skill. Start workers for issues #<a> #<b> #<c> #<d>
in parallel (at most 5 at once), each in a new child worktree:
builders on opencode (gemini-4-hydrogen; gemini-4-carbon for #<hard one>), or claude Sonnet for #<x>.
For every finished builder: start a reviewer worker on its branch. If the change touches auth,
user input, URL fetching, LLM tool calls or dependencies, also start a security worker.
Each branch gets a PR that links its issue. Whenever a worker finishes, give me a status table
(issue, branch, result, review verdict). Ask me before merging anything.
```

**Variants:**
- **Race for uncertain work**, such as the landing page or the core prompt:
  ```text
  Run issue #<n> as a race: three workers with the same spec (opencode on carbon, claude Opus, claude Sonnet),
  then compare the three results side by side and recommend a winner.
  ```
- **Research before building:**
  ```text
  Start a researcher worker for: <question>. Memo in docs/decisions/. Don't block the other workers.
  ```

## Phase 4: Integration check (every ~2 hours, and before sleeping)

```text
Integration check: propose a merge order for all open PRs (contracts first) and wait for my OK.
After merging, run the app and walk the demo story from docs/PLAN.md with playwright-cli,
taking screenshots. Create an issue for each break, and tell me which ones threaten the demo.
```

## Phase 5: Polish and security (Sunday morning)

```text
Start three workers in parallel:
1. security (claude Opus): run .agents/roles/security.md over the whole repo, enable and use
   the aikido MCP (just mcp-enable aikido), and fix every critical/high issue with a test.
2. designer: polish the demo path per .agents/roles/designer.md, with mobile and desktop screenshots.
3. reviewer: check the README against docs/templates/PROJECT_README.md. Is every partner
   technology in the table with a code location? Do the setup steps work from a clean clone?
```

Take the **Aikido report screenshot** after the fixes. It's required for the "Most Secure Build" submission.

## Phase 6: Submission (Sunday 11:00–13:30)

```text
Prepare the submission. Fill in README.md from docs/templates/PROJECT_README.md, and verify the
setup steps in a fresh clone. Run the open-sourcing skill checks (secrets in history, license, docs).
Write a timed 2-minute script for the demo video. List anything still missing from the checklist
in HACKATHON.md. Ask me before making the repo public.
```

**Before 14:00:**
- [ ] The video is recorded (DMS screen recorder).
- [ ] The repo is public, with no keys in its history.
- [ ] The README partner table is complete.
- [ ] The Aikido screenshot is in the submission form.

## Working as a team (several humans)

The bottleneck is human review and integration, not agent throughput. More coordinators mean more parallel branches and more conflicts.
- **One coordinator for the whole project,** run by the tech lead. It holds the plan and the merge queue.
- **One lane per teammate,** e.g. UI/design, backend/API, ML/LLM. Each teammate works in their lane directly with 1–3 agents of their choice, or with a small fleet limited to their lane.
- **One queue:** GitHub issues. The **assignee is the lock**: nobody, human or agent, works on an issue assigned to someone else.
- **One merge captain:** merges PRs one at a time and calls out contract changes. This is usually the tech lead, via the coordinator.
- **Teammates without Orca** still get the same rules and skills: AGENTS.md and `.agents/skills` work in Claude Code, opencode, Codex and Cursor.

## When something goes wrong

| Symptom | Fix |
|---|---|
| A worker is stuck or off-track | `orca orchestration worker-stop --dispatch <id>`, or delete its worktree, then restate the task more narrowly |
| Amber `?` that nobody answers | The worker is waiting for a decision. Answer it in its tab, or tell the coordinator the answer |
| Gemini 429 | Spend cap or rate limit: raise the cap at aistudio.google.com/spend, or move work to Claude |
| Gemini 503 | The model is overloaded: retry, or switch to `gemini-4-hydrogen` or Claude |
| Merge conflicts pile up | Pause the fan-out, merge the contract changes, rebase the branches (Phase 4) |
| A key ended up in git | Revoke it right away (AI Studio, or the vendor), then clean the history. A new commit isn't enough |
