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

# Offline check that ClickHouse (chDB, embedded) works: creates our stats table, writes and reads a row
check-clickhouse:
    uv run --no-project --python 3.12 --exclude-newer 2026-11-14 --with chdb==4.4.0 python -I scripts/check_clickhouse.py

# Real 2FA round trip with Vonage Verify: SMS code to VONAGE_VERIFY_TO, you type it, it's checked
check-vonage:
    bash scripts/mcp/with-env.sh --require=VONAGE_API_KEY --require=VONAGE_API_SECRET --require=VONAGE_VERIFY_TO python3 -I scripts/check_vonage.py
