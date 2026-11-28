#!/usr/bin/env bash
# Claude Code only reads .claude/skills. This mirrors every skill in .agents/skills there as a relative symlink.
# opencode, Codex and Cursor read .agents/skills directly.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p "$root/.claude/skills"
for d in "$root"/.agents/skills/*/; do
  [[ -f "$d/SKILL.md" ]] || continue
  name="$(basename "$d")"
  link="$root/.claude/skills/$name"
  if [[ -e "$link" || -L "$link" ]]; then continue; fi
  ln -s "../../.agents/skills/$name" "$link"
  echo "linked $name"
done
