# BBH26 workspace tasks. Run `just` to list them.

default:
    @just --list

# One-time per clone: git hooks, MCP configs for every agent, Claude skill links
setup:
    git config core.hooksPath .githooks
    node scripts/mcp/sync.mjs
    bash scripts/skills/link-claude.sh
    @test -f .env || echo "Next: cp .env.example .env and fill in your keys (never commit .env)."

# Show installed tools and which keys are set (never prints values)
doctor:
    bash scripts/setup/doctor.sh

# Regenerate MCP configs (Claude Code, opencode, Cursor) from mcp/servers.json
mcp-sync:
    node scripts/mcp/sync.mjs

# Enable an MCP server for all agents, e.g. `just mcp-enable clickhouse`
mcp-enable name:
    node scripts/mcp/sync.mjs --enable {{name}}

# Disable an MCP server for all agents
mcp-disable name:
    node scripts/mcp/sync.mjs --disable {{name}}

# Mirror .agents/skills into .claude/skills (Claude Code only reads .claude/skills)
skills-link:
    bash scripts/skills/link-claude.sh

# Secret and vulnerability scan of the working tree
scan:
    gitleaks dir . --redact --no-banner
    trivy fs --scanners vuln,secret,misconfig --skip-dirs node_modules --skip-dirs .venv .

# Start opencode with .env loaded (Gemini model from opencode.json). Pick another: `just opencode -m google/gemini-4-carbon`
opencode *args:
    bash scripts/mcp/with-env.sh --require=GEMINI_API_KEY opencode {{args}}

# Post a short status update to the team Discord, e.g. `just notify "Opened PR #14"`
[positional-arguments]
notify +msg:
    bash scripts/notify.sh "$@"
