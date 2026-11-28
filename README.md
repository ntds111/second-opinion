# tofu-redact

**Offline redaction for infrastructure code, before your AI agent reads it.**

Every infrastructure migration starts with `terraform state pull`, which puts the client's plaintext
secrets on the consultant's laptop, right in the folder their AI coding agent is about to read.
`tofu-redact scan` cleans that folder first, fully offline:

1. Regex, Betterleaks and the state's sensitive attributes catch secrets with a known shape.
2. A small model, fine-tuned with distil labs and running on the laptop, catches what only context
   reveals: unshaped passwords, internal hosts, people, reworded prompt injections.
3. Secrets become placeholders (`[PASSWORD_1]`) and internal hosts become stable pseudonyms
   (`db-host-1`). The originals stay in a local, encrypted vault.

> **Status:** being built at Big Berlin Hack 2026 (distil labs "Going Offline" track), Nov 28–29.
> Results, full setup and the demo video land here by Sunday 12:30 (template:
> [docs/templates/PROJECT_README.md](docs/templates/PROJECT_README.md)).

## Repo map

| Path | What |
|---|---|
| [PLAN.md](PLAN.md) | the plan: team, how we work, spec, timeline |
| [HACKATHON.md](HACKATHON.md) | event facts: rules, judging, distil labs briefing |
| [AGENTS.md](AGENTS.md) | rules for every coding agent (`CLAUDE.md` points Claude Code to it) |
| [docs/PROMPTS.md](docs/PROMPTS.md) | agent setup and copy-paste prompts |
| [model/](model/) | distil labs training and local inference |

## Setup (contributors)

```bash
bash scripts/setup/install-tools-macos.sh   # Apple silicon: just + llama.cpp, prebuilt and checksum-verified
just setup                 # once per clone
cp .env.example .env       # fill in keys; never commit .env
just doctor                # shows which tools and keys are set, never prints values
```

Model training follows the distil labs skill in `.agents/skills/distil-hackathon/` (see
[model/README.md](model/README.md)).

## Partner technologies

_Each one is added here as it's wired in: what it is, where it is in the code, and why we use it._
