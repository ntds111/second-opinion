#!/usr/bin/env bash
# Starts an MCP server with the repo's .env loaded, so the committed MCP configs never contain secrets.
#   with-env.sh [--require=VAR ...] <command> [args...]
# Works in every git worktree, because Orca copies .env into each one (.worktreeinclude).
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
envfile="$root/.env"

if [[ -f "$envfile" ]]; then
  # Parse KEY=VALUE lines WITHOUT executing the file (no `source`). Variables already set in the environment win.
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%$'\r'}"
    [[ "$line" =~ ^[[:space:]]*(export[[:space:]]+)?([A-Za-z_][A-Za-z0-9_]*)=(.*)$ ]] || continue
    key="${BASH_REMATCH[2]}"
    val="${BASH_REMATCH[3]}"
    if [[ "$val" =~ ^\"(.*)\"$ || "$val" =~ ^\'(.*)\'$ ]]; then val="${BASH_REMATCH[1]}"; fi
    if [[ -z "${!key:-}" && -n "$val" ]]; then export "$key=$val"; fi
  done < "$envfile"
fi

missing=()
while [[ $# -gt 0 && "$1" == --require=* ]]; do
  var="${1#--require=}"
  shift
  [[ -n "${!var:-}" ]] || missing+=("$var")
done
if (( ${#missing[@]} )); then
  echo "MCP server not started: ${missing[*]} missing. Add it to $envfile (see .env.example)." >&2
  exit 1
fi
exec "$@"
