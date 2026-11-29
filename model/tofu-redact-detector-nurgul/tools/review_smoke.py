"""Write a 10-row, human-readable review sample from a train-generation smoke.

Usage: python3 tools/review_smoke.py synthetic-data-generation-train/smoke-2

Diffs the downloaded smoke train split against the parent's split to isolate the new rows,
then selects a spread: 2 empty answers, 2 with an injection, and 6 varied findings. Output
stays local: generated rows contain synthetic secret-shaped values and are not committed.
"""

import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
new = (root / "output/new/train.jsonl").read_text().splitlines()
parent = (root / "output/parent/train.jsonl").read_text().splitlines()
rows = [json.loads(line) for line in new[len(parent):]]


def answer(row):
    try:
        return json.loads(row["messages"][-1]["content"])["entities"]
    except Exception:
        return []


def kind(row):
    ents = answer(row)
    if not ents:
        return "none"
    if any(e["type"] == "PROMPT_INJECTION" for e in ents):
        return "injection"
    if sum(e["type"] == "INTERNAL_HOST" for e in ents) >= 2:
        return "hosts"
    if any(e["text"].startswith(("AKIA", "ghp_", "xoxb-", "eyJ")) for e in ents):
        return "shaped"
    if any(e["type"] == "PERSON" for e in ents):
        return "people"
    return "unshaped"


buckets: dict[str, list[int]] = {}
for i, row in enumerate(rows, 1):
    buckets.setdefault(kind(row), []).append(i)

picked: list[int] = []
for k in ("none", "injection", "shaped", "hosts", "people"):
    picked.extend(buckets.get(k, [])[:2])
for i in range(1, len(rows) + 1):
    if len(picked) >= 10:
        break
    if i not in picked:
        picked.append(i)
picked = picked[:10]

out = root / "review-10.md"
lines = [
    f"# Training smoke review — {len(rows)} rows added, 10 shown",
    "",
    "Local only: synthetic secret-shaped values, do not commit.",
    "",
]
for n in picked:
    row = rows[n - 1]
    user = row["messages"][-2]["content"]
    ans = row["messages"][-1]["content"]
    lines += [f"## {n} ({kind(row)})", "", "Input:", "", "```text", user, "```", "", "Answer:", "", "```json", ans, "```", ""]
out.write_text("\n".join(lines))
print(f"wrote {out} with rows {picked}")
print("kinds:", {k: len(v) for k, v in buckets.items()})
