#!/usr/bin/env bash
# Post a short status update to the team Discord channel.
#   scripts/notify.sh "Started #12: PII regex baseline"
#   just notify "Opened PR #14, needs review"
# Reads DISCORD_WEBHOOK_URL from .env (via with-env.sh). Never prints the URL.
# Mentions are disabled, so a message can't ping @everyone or users.
# Only send short summaries: no secrets, logs, file contents or sample PII.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ -z "${_NOTIFY_ENV_LOADED:-}" ]]; then
  _NOTIFY_ENV_LOADED=1 exec bash "$root/scripts/mcp/with-env.sh" bash "$0" "$@"
fi

if [[ -z "${DISCORD_WEBHOOK_URL:-}" ]]; then
  echo "notify: DISCORD_WEBHOOK_URL not set in .env, skipping." >&2
  exit 0
fi
if [[ $# -eq 0 ]]; then
  echo "usage: scripts/notify.sh \"message\"" >&2
  exit 2
fi

branch="$(git -C "$root" rev-parse --abbrev-ref HEAD 2>/dev/null || echo unknown)"
export NOTIFY_MSG="**[$branch]** $*"

payload="$(python3 -I -c '
import json, os
msg = os.environ["NOTIFY_MSG"][:1900]
print(json.dumps({"username": "tofu-redact agents", "content": msg, "allowed_mentions": {"parse": []}}))
')"

# URL passed via a curl config on stdin, so it never appears in the process list.
if ! code="$(printf 'url = "%s"\n' "$DISCORD_WEBHOOK_URL" | curl -sS -o /dev/null -w '%{http_code}' \
    --config - -H 'Content-Type: application/json' --data-binary "$payload" 2>/dev/null)"; then
  echo "notify: request failed (network?)" >&2
  exit 1
fi
if [[ "$code" != 2* ]]; then
  echo "notify: Discord returned HTTP $code" >&2
  exit 1
fi
