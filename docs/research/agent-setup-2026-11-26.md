# Agent setup research: running many agents in parallel, team-compatible

Researched Thu 2026-11-26 in three parallel web-research passes plus checks on the prep laptop (Arch/Hyprland, 12 cores, 15 GB RAM, RTX 3060 with 6 GB).
Items marked **UNVERIFIED** could not be confirmed. Organizer facts live in [HACKATHON.md](../../HACKATHON.md).

---

## 1. What the "Google DeepMind credits" will most likely be

- **April 2026 precedent:** the April edition was run by the same organizer, {Tech: Europe}. Google handed out temporary Google accounts on site, **one per person**.
- **[Google's hackathon guide](https://goo.gle/hackathon-account)** describes these accounts (read 26 Nov):
  - "temporary accounts with a **very high quota** so you tinker with the Google DeepMind models as much as you want"
  - The API key is **Tier 3**.
  - The real limits are rate limits and a **project spend cap** you raise yourself at aistudio.google.com/spend. A 429 means the cap was hit. "Don't set it too high", in case the key leaks.
  - A 503 means the model is overloaded: retry or switch model.
  - "You can use whatever you want … just use the API key from your temporary project." Other tools are explicitly fine.
  - "Always use the Gemini skill" ([google-gemini/gemini-skills](https://github.com/google-gemini/gemini-skills)), in any agent harness.
  - Accounts are deleted the next day. Leaked keys get revoked and the account closed.
- **What to expect this time:** a Gemini **API key with very high quota** for the weekend, per person. It is not a subscription, but in practice it's close to unlimited. Unconfirmed for November.
- **Finalist prizes** say "Google DeepMind credits". In April that meant $5k / $2.5k / $1k in Gemini credits.
- **What this means for us:**
  - Plugging in a fresh `GEMINI_API_KEY` on Saturday should take one step.
  - Nothing should depend on that key after Sunday.
  - The key must never be committed.
- **Billing gotchas for your own (non-event) AI Studio key** ([AI Studio billing](https://aistudio.google.com/docs/billing), [plans](https://aistudio.google.com/docs/google-ai-plans)):
  - Since March 2026, Cloud free-trial and Welcome credits cannot pay for the Gemini API.
  - Promo credits on a Prepay account apply only after at least $5 of paid balance.
  - New paid accounts start at Tier 1, which comes with spend caps.
  - Google AI Pro and Ultra plans include monthly API credits (Pro $10, Ultra $40–100) that you claim in AI Studio.

## 2. Google stack as of late Nov 2026

| Product | Status | Use it? |
|---|---|---|
| Gemini CLI | Paid API keys, Vertex and Code Assist Enterprise only; "not optimized for Gemini 4+" | No |
| Jules | No new sessions since 11 Nov; shuts down 31 Dec 2026 ([changelog](https://jules.google/docs/changelog/)) | No |
| Firebase Studio | Shuts down 22 Mar 2027 | No |
| AI Studio Build mode | Vibe-codes a full-stack app and deploys it to Cloud Run | Maybe, for throwaway prototypes |
| Stitch | Text-to-UI designs; exports to Figma; has an MCP server | Yes, for UI mockups |

## 3. Parallel-agent cockpits on Linux (verified on GitHub and AUR, 26 Nov)

| Tool | Install | Agents it drives | Notes |
|---|---|---|---|
| **[Orca](https://github.com/stablyai/orca)** (MIT, ~140k★, v1.4.278 26 Nov) | AUR `stably-orca-bin` | Claude Code, opencode, Codex, Cursor | Desktop + mobile app; GitHub/Linear issues become worktrees; a coordinator runs worker agents. Ships daily, so pin a build. |
| **[workmux](https://github.com/raine/workmux)** (MIT, 3k★) | `cargo install workmux` (needs tmux) | all CLIs | Terminal-native and light on RAM: one worktree per tmux window, `workmux merge` |
| [Agent of Empires](https://github.com/agent-of-empires/agent-of-empires) (5k★) | AUR `agent-of-empires-bin` | CC, opencode, Codex | TUI + web UI, Docker sandboxes, phone view |
| [Emdash Classic](https://github.com/generalaction/emdash) (6k★) | AUR `emdash-bin` | all | Desktop app; worktrees and SSH |
| Vibe Kanban (29k★) | `npx vibe-kanban` | CC, opencode, Codex | Vendor shut down 10 Apr 2026 ([blog](https://vibekanban.com/blog/shutdown)); now community-run, no cloud |
| Claude Squad, ccmanager | AUR / npm | CC, opencode, Codex | Older |
| Conductor | macOS only | – | Acquired by Meta 4 Nov; no new users |

**Capacity on this laptop:** 15 GB RAM, of which about 7–8 GB is used at idle.
- Three `claude` processes take about 1.5 GB RSS, and their MCP servers add about 1.4 GB.
- Plan on **4–6 local agents at most**, and switch off heavy MCP servers inside worktrees (e.g. the pentest MCP).
- Push overflow to the cloud: Claude Code cloud sessions, or the `@claude` GitHub App.

## 4. One config source for the whole team

| Tool | Instructions | Skills (project) | MCP (project) |
|---|---|---|---|
| Claude Code ≥ 2.1.277 | `CLAUDE.md` containing `@AGENTS.md` (reads AGENTS.md natively only when there is no CLAUDE.md) | `.claude/skills` **only** | `.mcp.json` |
| opencode | `AGENTS.md` (falls back to CLAUDE.md) | `.agents`, `.opencode`, `.claude` skill dirs | `opencode.json` (`mcp` key) |
| Codex | `AGENTS.md` | `.agents/skills` | `.codex/config.toml` |
| Cursor | `AGENTS.md` | `.agents`, `.cursor`, `.claude` skill dirs | `.cursor/mcp.json` |

Sources: [Claude Code memory](https://code.claude.com/docs/en/memory#agents-md) and [skills](https://code.claude.com/docs/en/skills) docs, [opencode skills](https://opencode.ai/docs/skills), [Cursor skills](https://cursor.com/docs/context/skills).

**Recipe**
- `AGENTS.md` is the single source of truth, and `CLAUDE.md` is just `@AGENTS.md`. Both are done in this repo.
- Install skills with [`npx skills`](https://github.com/vercel-labs/skills) (41k★): `npx skills add <repo> --skill <name> -a claude-code -a opencode -a codex -a cursor`.
  - It installs into `.agents/skills`, symlinks into `.claude/skills` and writes `skills-lock.json`.
  - Use `--copy` for Windows teammates.
- Add MCP servers with `npx add-mcp <url> -a …`.
  - Commit only OAuth URLs or `${ENV}` placeholders.
- Skip plugins for team sharing. Skill folders are the portable unit; Agent Plugins 1.0 is not uniform across tools.

## 5. Team workflow that survives hackathon pressure

- **One queue:** GitHub Issues plus a Projects board. The assignee is the lock (cf. the lock files in [Anthropic's 16-agent compiler write-up](https://www.anthropic.com/engineering/building-c-compiler)).
- **Hour 0:** a "contract PR" with the schema, API types, route stubs and design tokens. After that, the lanes don't collide.
- **Lanes:**
  - 1 issue = 1 worktree = 1 small PR, with owned paths. Plan on at most 3–5 agents per human.
  - One planner assigns the work; workers don't coordinate with each other.
- **Merging:**
  - Merge the lanes others depend on first, one PR at a time, then rebase the rest.
  - The lockfile, router and schema each get a single owner.
  - Each worktree gets its own `PORT` and DB. Claude Code copies `.env` into worktrees via `.worktreeinclude`.
- **Gates:** required CI (typecheck, lint, tests, build), plus a preview deploy per PR.
- **"Automatic" issue → PR:**
  - The `@claude` GitHub App: `/install-github-app`, then `claude setup-token` saved as `CLAUDE_CODE_OAUTH_TOKEN` ([docs](https://code.claude.com/docs/en/github-actions)).
  - Orca turns issues into worktrees.
  - Jules and the Gemini Code Assist GitHub App are gone.

## 6. Partner tech: what to prepare before Saturday

| Partner | Free tier / credits | Install | MCP | Prep |
|---|---|---|---|---|
| Google DeepMind (Gemini) | Temporary on-site accounts (April precedent); `gemini-4-hydrogen` on the free tier | `uv add google-genai` · `pnpm add @google/genai` | Gemini API docs MCP | A personal AI Studio key as fallback |
| Tavily | 1,000 credits/month | `uv add tavily-python` · `pnpm add @tavily/core` | Remote `https://mcp.tavily.com/mcp/` | Key. There's an official [Tavily × Gradium integration](https://docs.tavily.com/documentation/integrations/gradium) |
| Gradium | 45k credits/month (~1 h TTS), 100k via Discord | `uv add gradium` (Python only); `uvx gradium tts "Hello" -o out.wav` | Beta `https://mcp.gradium.ai/mcp` | Join the Discord, get a key |
| ClickHouse | Cloud trial $300 / 30 days; chDB runs locally | `uv add chdb clickhouse-connect` | [`mcp-clickhouse`](https://github.com/ClickHouse/mcp-clickhouse) | Decide when to start the trial. ClickHouse owns Langfuse (LLM tracing) |
| Vonage Verify v2 | Trial ~€2, **sends to test numbers only** | `uv add vonage` · `pnpm add @vonage/server-sdk` | – | **Register teammates' phones as test numbers**; send one test SMS to a German number |
| Aikido | Free: 2 users, 10 repos | GitHub App; [Safe Chain](https://github.com/AikidoSec/safe-chain); Zen (`@aikidosec/firewall` / `aikido_zen`) | `npx -y @aikidosec/mcp` | Connect the repo from the first commit. **Probably doesn't count toward the 4** (April precedent) |
| distil labs | $200 event credits | `curl -fsSL https://cli-assets.distillabs.ai/install.sh \| sh` (read it first), `distil signup`, `distil skill install` | Claude Code skill | Run one [onboarding example](https://github.com/distil-labs/distil-labs-onboarding-examples). **Local inference is officially vLLM on GPU only** ("Ollama is not supported"): 6 GB VRAM means a small student model, a hosted deployment, or DIY GGUF (UNVERIFIED) |

## 7. Add-ons worth installing (repos verified 26 Nov)

- **Design:**
  - [Impeccable](https://github.com/pbakaus/impeccable) (117k★): a design vocabulary plus critique. `hallmark` is already installed, so pick one as the default.
  - The [anthropics/skills](https://github.com/anthropics/skills) `frontend-design` skill.
- **Browser testing:**
  - [Playwright CLI + skills](https://github.com/microsoft/playwright-cli) uses fewer tokens than the Playwright MCP.
  - [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp).
- **UI:** the [shadcn MCP](https://ui.shadcn.com/docs/mcp), plus [Stitch skills + MCP](https://github.com/google-labs-code/stitch-skills).
- **Security:**
  - [Trail of Bits skills](https://github.com/trailofbits/skills) (Semgrep/CodeQL, supply chain)
  - Aikido Safe Chain
  - gitleaks as a pre-commit hook
  - trivy (already installed)
- **Demo video:**
  - [Remotion skills](https://github.com/remotion-dev/skills) turn the demo video into code.
  - For a screen recorder on Hyprland, use OBS or gpu-screen-recorder. Check that screen sharing through `xdg-desktop-portal-hyprland` works (Loom in Chrome needs it).
- **Evals (Distil track):**
  - The headline number is distil's built-in teacher/base/tuned report.
  - Our own table: [promptfoo](https://www.promptfoo.dev/docs/providers/vllm/) or [inspect-ai](https://inspect.aisi.org.uk/providers.html) against vLLM (`base` vs `model`), plus a cloud-model column.

## 8. Skip list
Gemini CLI · Jules · Firebase Studio · Conductor (macOS-only) · Ruler · Vibe Kanban's cloud features (shut down).

## Main sources
- Event: [official track page](https://hackathons.techeurope.io/events/big-berlin-hack-350-builders-from-all-over-europe) · [Luma](https://luma.com/bbh) · [April 2026 manual](https://techeurope.notion.site/bigberlinhack)
- Google: [AI Studio models](https://aistudio.google.com/docs/models) · [Gemini 4 Hydrogen model card](https://deepmind.google/models/model-cards/gemini-4-hydrogen/) · [9to5Google, 12 Nov 2026](https://9to5google.com/2026/11/12/gemini-4-hydrogen/)
- Orchestration: [Orca](https://github.com/stablyai/orca) · [workmux](https://github.com/raine/workmux) · [Claude Code worktrees](https://code.claude.com/docs/en/worktrees)
- Partners: [distil labs docs](https://www.distillabs.ai/docs/) · [Tavily MCP](https://docs.tavily.com/documentation/mcp) · [Gradium docs](https://docs.gradium.ai/guides/installation) · [Aikido MCP](https://help.aikido.dev/ai-and-dev-tools/aikido-mcp) · [Vonage Verify v2](https://developer.vonage.com/en/api/verify.v2) · [Langfuse joins ClickHouse](https://langfuse.com/blog/joining-clickhouse)
