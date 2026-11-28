# Setup runbook

This takes a laptop from zero to "many agents in parallel", for you and for teammates.
The reasoning and sources are in [docs/research/agent-setup-2026-11-26.md](../research/agent-setup-2026-11-26.md).

## 0. What runs where

| Use | Tool | Paid by | Rule |
|---|---|---|---|
| Lead agent, coordinator | Claude Code | your Claude subscription | Official CLI, so it's fine inside Orca |
| Gemini | opencode, in a terminal (`just opencode`) or inside Orca | the event's temporary Gemini account (Tier 3, high quota) | Allowed with any tool |

## 1. One-time machine setup (Arch)

Run this yourself in a normal terminal. It needs sudo and asks before each step:

```bash
bash scripts/setup/install-system.sh
```

It installs:
- tmux, fzf, just, gitleaks
- gpu-screen-recorder
- Orca (AUR `stably-orca-bin`)
- Aikido Safe Chain
- the distil CLI

Then run:

```bash
just setup    # git hooks, MCP configs, Claude skill links
just doctor   # what's installed, which keys are set (never prints values)
```

Already set up in this repo:
- **Project skills** in `.agents/skills`, also linked into `.claude/skills`:
  - Gemini API: `gemini-api-dev`, `gemini-live-api-dev`
  - design: `frontend-design`, `taste-design`, `design-md`
  - security (Trail of Bits): `differential-review`, `sharp-edges`, `supply-chain-risk-auditor`, `semgrep`, `fp-check`, `open-sourcing`
  - demo video (Remotion): `remotion-best-practices`, `remotion-create`
  - browser testing: `playwright-cli`
  - coordination: `fleet`
- **MCP configs** for Claude Code, opencode and Cursor, generated from `mcp/servers.json`:
  - on: `gemini-docs`, `tavily`
  - available with `just mcp-enable <name>`: `chrome-devtools`, `shadcn`, `clickhouse`, `aikido`
- **Playwright CLI**, installed globally; it uses your Chrome.

## 2. Accounts and keys (before Saturday)

Put every key in `.env`: run `cp .env.example .env`. The file is gitignored.

- [ ] **Tavily:** get an API key at app.tavily.com and set `TAVILY_API_KEY` (1,000 free credits/month).
- [ ] **Gradium:** create an account at gradium.ai and get an API key. Join their Discord to claim the extra credits.
- [ ] **AI Studio:** create your own key for Friday's test and set `GEMINI_API_KEY`. The event key replaces it on Saturday.
- [ ] **Vonage:** in dashboard.nexmo.com, **add every teammate's phone as a test number**. The trial only sends to those.
- [ ] **Aikido:**
  - Sign in at app.aikido.dev with GitHub, and connect the repo as soon as it exists.
  - For the MCP server, create a token under Settings → Integrations → IDE → MCP and set `AIKIDO_API_KEY`.
- [ ] **ClickHouse:** start the Cloud trial ($300 / 30 days), or use chDB locally, and set `CLICKHOUSE_*`.
- [ ] **distil labs:** run `distil signup`, then `distil skill install`, then one [onboarding example](https://github.com/distil-labs/distil-labs-onboarding-examples).
- [ ] **Discord:** join [{Tech: Europe}](https://discord.gg/brSqTjJVdh) and [Gradium](https://discord.gg/T85yt8kD33).

## 3. Configure Orca

**Already done on the prep laptop (2026-11-26).** The backup of Orca's settings is in `~/.config/orca/backup-2026-11-26-before-claude-settings/`.
- **This repo is registered in Orca** (`orca-ide repo add --path …`).
- **Experimental → Orchestration is on** (coordinator plus workers).
- **Agents open in the terminal (CLI), not in chat.** Orca then shows the official CLIs, as tmux would, and never holds an agent login itself.
  - Orchestration workers follow this default too.
- **Agent permissions are Yolo (full access).** This is a team decision: agents don't wait for permission prompts, but they must stop and ask whenever a human decision is needed (AGENTS.md, rule 9).

**Teammates, on your own machine:**
1. In Settings → Agents:
   - set the default to *CLI/Terminal*
   - turn on *Experimental → Orchestration*
2. Add the repo with `orca-ide repo add --path <repo>`, or from the UI.

**Once a Gemini API key exists** (the event key on Saturday, or your own AI Studio key for testing):
1. OpenCode → **Environment:** `GEMINI_API_KEY=<key>`. opencode's Google provider also accepts `GOOGLE_GENERATIVE_AI_API_KEY`.

**Setup scripts:** Orca runs the `orca.yaml` setup script in every new worktree and copies `.env` into it (`.worktreeinclude`).

## 4. Run a fleet

Open a Claude Code tab in Orca on the primary checkout and say, for example:

> Use the fleet skill: build issue #12 (builder). In parallel, have a security reviewer and a designer look at the onboarding flow.

The coordinator creates an Orca Run, tasks and workers, each in its own worktree. It wakes up when workers report back.
- Role briefs live in `.agents/roles/`.
- This laptop (15 GB RAM) can run about **4–6 agents at once**.

## 5. Screen recording for the demo video

Your Dux shell (DMS) already has the **screenRecorder** plugin, and its backend is `gpu-screen-recorder` (step 1; uses NVENC on the RTX 3060).
- Start and stop recording from the bar widget or the control center.
- **Before Sunday**, record a 30-second test clip with audio and the exact window or area you'll show.
- Fallback: Loom in Chrome, through `xdg-desktop-portal-hyprland` (already installed).

## 6. Friday dry run

- [ ] `just doctor` is all green, except the event key.
- [ ] Orca runs 4 **Claude** workers on a toy task (e.g. 2× "add a /health route + test", one reviewer, one security), and you merge one result.
- [ ] Distil: one onboarding example runs end to end. Test vLLM on the GPU, or the hosted deployment.
- [ ] A 30-second recording with the DMS plugin works.
- [ ] Vonage: one Verify reaches a German test number.

## 7. Saturday morning (event key)

This follows Google's hackathon guide for the temporary accounts.
1. Get your temporary Google account from the organizers or the DeepMind engineer. **Every teammate takes their own**; Google tracks abuse per account.
2. Copy the Tier-3 key from aistudio.google.com/api-keys into `.env` (`GEMINI_API_KEY`). Then do "Once a Gemini API key exists" in section 3.
3. Set a sensible spend cap at aistudio.google.com/spend.
   - If you get HTTP 429, you've hit the cap; raise it.
   - Don't set it so high that a leaked key could do serious damage.
4. Create the public project repo, connect Aikido right away, and start the README from `docs/templates/PROJECT_README.md`.
5. Ask on Discord for the final Resources list, whether Aikido counts toward the 4 partner technologies, and the Slack link.
6. The account is deleted the day after the event, so push everything to GitHub before you leave on Sunday.
   If a key ever lands in git: delete it at aistudio.google.com/api-keys and create a new one. A new commit isn't enough, because the key stays in the history.
