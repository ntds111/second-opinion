#!/usr/bin/env bash
# Shows which tools are installed and which keys are set. Never prints key values.
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ok() { printf '  \033[32mok\033[0m  %s\n' "$*"; }
no() { printf '  \033[31m--\033[0m  %s\n' "$*"; }

echo "Tools"
for c in git gh node pnpm uv docker claude opencode stably-orca just gitleaks trivy tmux gpu-screen-recorder playwright-cli distil; do
  if command -v "$c" >/dev/null 2>&1; then ok "$c"; else no "$c"; fi
done
if [[ -x "$HOME/.safe-chain/bin/safe-chain" ]]; then ok "safe-chain"; else no "safe-chain (bash scripts/setup/install-system.sh)"; fi

echo "Repo"
if [[ "$(git -C "$root" config core.hooksPath 2>/dev/null)" == ".githooks" ]]; then ok "git hooks enabled"; else no "git hooks (run: just setup)"; fi
if [[ -f "$root/.env" ]]; then ok ".env present"; else no ".env missing (cp .env.example .env)"; fi

if [[ -f "$root/.env" ]]; then
  echo "Keys in .env"
  while IFS= read -r line || [[ -n "$line" ]]; do
    [[ "$line" =~ ^[[:space:]]*([A-Za-z_][A-Za-z0-9_]*)=(.*)$ ]] || continue
    if [[ -n "${BASH_REMATCH[2]}" ]]; then ok "${BASH_REMATCH[1]}"; else no "${BASH_REMATCH[1]} (empty)"; fi
  done < "$root/.env"
fi
