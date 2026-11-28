# Start here: how our hackathon setup works

This is the **human guide**. It explains how we work as a team with AI agents, and which partner technologies to set up and how. (The agents read [AGENTS.md](AGENTS.md); this file is for you.)

**Reading order:**
1. this file
2. [HACKATHON.md](HACKATHON.md): the official brief, tracks and judging
3. [docs/PLAYBOOK.md](docs/PLAYBOOK.md): copy-paste prompts for the coordinator
4. [docs/setup/SETUP.md](docs/setup/SETUP.md): one-time machine setup, for reference

---

## 1. The setup in one minute

| Thing | What it is | Who pays |
|---|---|---|
| **Orca** | Desktop app that runs many coding agents side by side, each in its own copy of the repo (a *worktree*) | free |
| **Claude Code** | Coding agent; our best one for planning, reviewing and security | your Claude subscription |
| **opencode** | Coding agent on Gemini, through `GEMINI_API_KEY` (`just opencode`) | the event's Gemini account (Saturday), your free key until then |
| **This repo** | The template: rules for agents (AGENTS.md), 15 skills, MCP servers, a security baseline, these docs | |

---

## 2. Team coordination, concretely

### 2.1 Roles

| Role | Who | Does |
|---|---|---|
| **Lead** (one person) | e.g. you | Runs the **coordinator** agent. Owns the plan (`docs/PLAN.md`) and the GitHub issue board. Is the **merge captain**: decides what goes into `main` |
| **Lane owners** (everyone, including the lead) | each teammate | Owns one area (e.g. UI/design, backend/API, ML/LLM). Works on that lane's issues with 1–3 agents in Orca, or with whatever agent tool they like |
| **Agents** | Claude Code, opencode | Write code, tests, reviews and security fixes in their own worktree, and open PRs. They **stop and ask** before merging, deploying, publishing or making product decisions (AGENTS.md rule 9) |

There is **one coordinator for the whole team**, not one per person. More coordinators mean more parallel branches, and the bottleneck is human review, not typing speed.

### 2.2 Words you'll hear

| Word | Meaning |
|---|---|
| **Issue** | A task on GitHub (#4 "Brand home UI"). The **assignee owns it**, and nobody else touches it |
| **Worktree** | A separate folder with its own branch, so agents never overwrite each other. Orca creates them under `~/orca/workspaces/` |
| **PR** | A pull request: "please merge my branch into `main`" |
| **Contract** | The shared basics everything depends on: data schema, API types, routes, design tokens. It's built and merged **first** |
| **Coordinator** | A Claude Code session (Opus) that plans, starts worker agents, collects their results and merges after your OK |
| **Worker** | An agent the coordinator started for one task, with a role: builder, reviewer, security, designer or researcher (`.agents/roles/`) |
| **Run** | Orca's container for one batch of coordinator tasks and workers |

### 2.3 Worked example: a team of 3 over the weekend

> This is only an example. Say the team is Jhannes (lead, backend and security), Alex (UI/design) and Sam (ML). Track: **Qontext, "Brand as Software"**. Idea: paste a company URL, and the app crawls the site and extracts a brand system (colors, fonts, tone of voice). It then serves that brand to any AI agent through an MCP server and checks generated content against it.

**Sat 10:45–12:00 (humans only).** Matchmaking, form the team, pick track and idea. Nobody touches a keyboard yet.

**12:00–12:45 Kickoff.**
1. Spend 15 minutes at a whiteboard: what exactly does the jury see in the 2-minute demo?
2. Jhannes creates the project repo from the template (PLAYBOOK, Phase 0) and opens Claude Code in Orca on the main checkout.
3. He pastes the **kickoff prompt** (PLAYBOOK, Phase 1). The coordinator writes `docs/PLAN.md` and **stops**.
4. All three read the plan for 15 minutes and correct it ("the checker is too ambitious, cut it to fonts, colors and tone"). Then Jhannes tells the coordinator: "approved".

**12:45 Issues.** The coordinator creates issues from the plan. Everyone assigns themselves to their lane's issues on GitHub:

| # | Issue | Lane / owner | Partner tech |
|---|---|---|---|
| 1 | Contract: app scaffold, `brand.json` schema, API routes, design tokens | Jhannes (coordinator) | |
| 2 | Onboarding crawler: crawl a company URL and collect logos, CSS, texts | Jhannes | **Tavily** (crawl/extract) |
| 3 | Brand extraction: turn the raw material into `brand.json` | Sam | **Gemini** |
| 4 | Brand home UI (view and edit the brand) | Alex | |
| 5 | MCP server that serves the brand to any agent | Jhannes | |
| 6 | Brand checker: score a text or image against the brand | Sam | **Gemini** (as judge) |
| 7 | Login with 2FA | Jhannes | **Vonage** Verify |
| 8 | Brand-consistency analytics over time | Sam | **ClickHouse** |
| 9 | Demo use case: generate an on-brand LinkedIn post and image | Alex | **Gemini** (image) |

**12:45–14:00 Contract first.**
- The coordinator runs **one** builder on #1, has it reviewed, and asks: "merge?". Jhannes says yes, and it's merged.
- Meanwhile the humans do things agents can't:
  - Alex sketches the UI in Stitch or on paper.
  - Sam tries the extraction prompt by hand on 3 real company sites.
  - Jhannes connects Aikido, registers Vonage test numbers and hands out the event keys.

**14:00–19:00 Loops of 45–90 minutes.**
- **Jhannes** tells the coordinator: "start builders for #2, #5, #7 in parallel; review and security on every PR, including Alex's and Sam's". He spends his own time testing and answering the agents' questions (amber `?` in Orca).
- **Alex** creates a worktree for #4 in Orca with Claude Code and iterates visually with it: "make the header calmer, here's a screenshot". When it's good, the agent opens the PR.
- **Sam** creates a worktree for #3 with opencode (Gemini key) and tunes the extraction on real sites.
- Each **PR** gets a review from the coordinator's reviewer worker. Jhannes says "merge #14 and #15", and the coordinator merges. Everyone else's agents rebase onto the new `main`.

**19:00 Integration check (pizza).** Everyone pulls `main`, and you walk the demo path together. The coordinator turns breakages into new issues. **Cut what won't make it** (e.g. #8 shrinks to one chart).

**Night.** Finish the core. Before sleeping, queue only small, clear tasks: tests, README draft, design polish. Agents that hit a decision just wait until morning.

**Sun 09:00.** Review the overnight results. Then:
- **Security sweep** (PLAYBOOK, Phase 5).
- **Aikido screenshot.**
- **11:00 feature freeze.**
- **11:00–12:30** README and video.
- **13:00** the repo goes public.
- **13:30** submit.

### 2.4 How one task flows, click by click

1. **The issue exists** on GitHub, e.g. #4, assigned to Alex.
2. **Alex creates a worktree.** In Orca, click **+** next to the repo → name it `4-brand-home` → agent **Claude Code** → start from **main**.
3. **Alex prompts:**
   ```text
   Implement issue #4 (read it with `gh issue view 4`).
   Follow .agents/roles/builder.md. Open a PR that says "Fixes #4" when done.
   ```
4. **The agent works.** It commits on its branch and opens the PR, which shows up in Orca's Source Control panel and on GitHub.
5. **Review.** Jhannes tells the coordinator: "review PR #12". A reviewer worker checks it and the coordinator reports the verdict.
6. **Merge.** Jhannes: "merge #12". The coordinator runs `gh pr merge 12 --squash --delete-branch`, and GitHub closes issue #4 automatically because of "Fixes #4".
7. **Everyone else updates.** Agents with open branches run `git fetch && git rebase origin/main` before their next PR. The coordinator tells them to.

### 2.5 Five rules that prevent chaos
1. **Only assigned issues.** Nobody works on an issue assigned to someone else, human or agent.
2. **Contract first.** Changes to schema, API types, routes or tokens go only through the lead.
3. **`main` must always demo.** Merge one PR at a time, with the lead's OK.
4. **Small tasks** of 1–2 hours, each with an acceptance check ("`just test` passes, `/brand` renders").
5. **Integration check every ~2 hours.** Everyone walks the demo on the latest `main`.

### 2.6 Teammates who don't use Orca
They don't need it. Any agent tool (Claude Code, Cursor, Codex, opencode) picks up the same rules (AGENTS.md) and skills (`.agents/skills`). What matters is the same **issue → branch → PR → lead merges** flow. Orca also runs on macOS and Windows if they want it.

---

## 3. Partner technologies

### 3.1 What we know about the rule
- **"Use at least 4 partner technologies."** The official list wasn't published yet when this was written.
- **Partners on the event page:** Google DeepMind (Gemini), Tavily, Gradium, ClickHouse, Vonage and Aikido, plus the track partners.
- **Last edition, Aikido did not count** toward the minimum, but it has its own prize (€1,000, "Most Secure Build").
- **Each one must do real work** in the product and appear in the README's partner table. The jury checks.
- **Ask on Discord on Saturday** for the final list.

### 3.2 Overview and your status (2026-11-26)

| Partner | What it gives us | Sign up | `.env` variable | Status |
|---|---|---|---|---|
| **Google DeepMind / Gemini** | LLMs, image generation, voice (Live API), embeddings | aistudio.google.com/api-keys | `GEMINI_API_KEY` | ✅ free key works. Saturday: everyone gets an event account (Tier 3, very high quota) |
| **Tavily** | Web search, extract, crawl, map and research for agents and apps | app.tavily.com | `TAVILY_API_KEY` | ❌ todo |
| **Gradium** | Realtime text-to-speech and speech-to-text (~50 ms, German and English) | gradium.ai + their [Discord](https://discord.gg/T85yt8kD33) | `GRADIUM_API_KEY` (check the exact name in their docs) | ❌ todo |
| **ClickHouse** | Very fast analytics DB for events, logs, LLM traces and dashboards | clickhouse.cloud (trial $300 / 30 days), or local chDB with no account | `CLICKHOUSE_HOST`, `_USER`, `_PASSWORD` | ❌ decide: Cloud or local |
| **Vonage** | 2FA / Verify (SMS, WhatsApp, email), plus messaging and voice | dashboard.nexmo.com | `VONAGE_API_KEY`, `VONAGE_API_SECRET` | ❌ todo |
| **Aikido** | Security scanning of the repo (dependencies, code, secrets, IaC), and the "Most Secure Build" report | app.aikido.dev (sign in with GitHub) | `AIKIDO_API_KEY` (only for the MCP server) | ❌ sign up now, connect the repo on Saturday |
| **distil labs** (track partner) | Fine-tunes small models that run offline | `distil signup` in the terminal | (the CLI stores its own login) | CLI ✅ installed, ❌ not logged in |

### 3.3 Step by step

After each step, put the key into `.env` (never into chat or git). Then run `just doctor` to see what's set. You can also ask Claude to test a key; it tests without printing it.

1. **Tavily** (5 min):
   1. Sign up at app.tavily.com and copy the API key (it starts with `tvly-`) into `TAVILY_API_KEY`. The free plan gives 1,000 credits a month.
   2. This also activates the Tavily MCP server for all agents. In a project: `uv add tavily-python`, or `pnpm add @tavily/core`.
2. **Gradium** (5 min):
   1. Sign up at gradium.ai and create an API key.
   2. Join their Discord to claim the extra 100k credits.
   3. Python SDK: `uv add gradium`. Quick test: `uvx gradium tts "Hallo Berlin" -o test.wav`.
   4. Gradium has no official JS SDK, so voice work happens in Python.
3. **Vonage** (10 min):
   1. Sign up at dashboard.nexmo.com. The API key and secret are on the dashboard start page.
   2. **Add your phone number, and your teammates', as test numbers.** Trial accounts can only send to those.
   3. SDK: `uv add vonage` or `pnpm add @vonage/server-sdk`.
   4. For 2FA, use the Verify v2 API: send a code, then check it.
4. **Aikido** (5 min now, 2 min Saturday):
   1. Sign in at app.aikido.dev with GitHub.
   2. On Saturday, connect the **project** repo. The first scan takes about a minute.
   3. For the MCP server, create a token under Settings → Integrations → IDE → MCP, put it in `AIKIDO_API_KEY`, then run `just mcp-enable aikido`.
5. **ClickHouse** (decide):
   - **Local (no account):** `uv add chdb` runs ClickHouse inside the app. Fine for counting as "uses ClickHouse".
   - **Cloud:** looks better for "Best Build on ClickHouse". Sign up on Saturday morning, since the 30-day trial starts at signup. Then run `just mcp-enable clickhouse`.
6. **distil labs** (only if we pick that track):
   1. Run `distil signup` (or `distil auth` if you already have an account), then `distil skill install`.
   2. The event gives $200 in credits; ask on site how to apply them.
   3. Officially, running the model locally needs vLLM on a GPU, which your 6 GB card limits to small models. Their hosted deployment is the fallback.
7. **Gemini:** nothing to do until Saturday.
   1. Get your temporary account, then copy its key from aistudio.google.com/api-keys into `.env`, **and** into Orca → Settings → Agents → OpenCode → Environment.
   2. Do this **before** creating worktrees, because each worktree copies `.env` when it's created.

### 3.4 Which 4 for which track (suggestions)

| Track | Natural partner tech |
|---|---|
| **Qontext** (Brand as Software) | Gemini (extract, generate, judge, images) · Tavily (crawl the company site during onboarding) · ClickHouse (brand-consistency scores over time) · Vonage (2FA for the brand admin) · *Gradium if you add voice* |
| **Arbio** (guest problems) | Gradium (voice agent for guests: a great fit for layer 1) · Gemini (reasoning, playbook) · Vonage (SMS or WhatsApp to guests, plus 2FA) · ClickHouse (ticket events and analytics) · Tavily (local info) |
| **Cortea** (fraud audit) | Gemini (read documents, link people to transactions) · ClickHouse (transaction analytics: a strong fit) · Tavily (OSINT on companies) · Vonage (2FA for auditors) |
| **Almedia** (Freecash simulator) | ClickHouse (real-time decision and payout analytics: a strong fit) · Gemini (offline strategy analysis, **not** per request) · Vonage (2FA for the dashboard) · Tavily (game and market context) |
| **Distil Labs** (offline) | distil labs (required) · Gemini (cloud baseline and teacher comparison) · Gradium (voice commands) · ClickHouse (eval results and logs) · Vonage (2FA) |
| **Open Innovation** | Pick the 4 that make the product better, not the 4 that are easiest |

**Easy wins in almost any project:**
- **Vonage 2FA on the login.** About 1–2 hours, and it adds to the security story too.
- **ClickHouse as the event and trace store.**

---

## 4. Your checklist

**Before Saturday (about 30 min):**
- [ ] Tavily account and key
- [ ] Gradium account and key, plus their Discord
- [ ] Vonage account and key, plus your phone as a test number
- [ ] Aikido account (sign in with GitHub)
- [ ] distil labs: `distil signup` (worth it even if we don't pick the track)
- [ ] {Tech: Europe} Discord: https://discord.gg/brSqTjJVdh
- [ ] Optional: read [docs/PLAYBOOK.md](docs/PLAYBOOK.md) once, and try the kickoff prompt with an invented idea

**Saturday morning:** event Gemini key → create the project repo from the template → connect Aikido → kickoff ([PLAYBOOK, Phases 0–2](docs/PLAYBOOK.md)).
