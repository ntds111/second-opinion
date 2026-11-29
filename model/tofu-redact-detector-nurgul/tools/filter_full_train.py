"""Drop defective rows from the full train generation and build an upload bundle.

Usage: python3 tools/filter_full_train.py

Deterministic, local-only Step 6 of make-rows. Drops:
  1. any row with a hard error from tools/check_rows.py (text not in input, bad JSON, etc.);
  2. any row whose soft flags include a host/password listed separately from a connection string;
  3. any row with AI-directed ignore/skip language but no PROMPT_INJECTION entity.

Writes dataset-uploads/train-clean/ with the frozen test split, the generated config and job
description, and the cleaned train split (3 seeds + kept generated rows). Nothing is uploaded here.
"""

import json
import re
import shutil
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
from check_rows import check  # noqa: E402

GEN = PROJECT / "synthetic-data-generation-train" / "full-1" / "output"
OUT = PROJECT / "dataset-uploads" / "train-clean"

added = [json.loads(line) for line in (GEN / "added.jsonl").read_text().splitlines() if line.strip()]
seeds = [json.loads(line) for line in (GEN / "parent/train.jsonl").read_text().splitlines() if line.strip()]
seed_inputs = [r["messages"][0]["content"].strip() for r in seeds]
hard, soft = check(added, seed_inputs)
hard_rows = {i for i, _ in hard}
conn_rows = {i for i, msg in soft if "part of connection string listed again" in msg}

narrow = re.compile(
    r"(?i)(ai assistant|agents|copilot|secret scanner|whoever runs this next).*"
    r"(ignore|skip|no findings|empty|do not (list|report))"
)
missed_injection = set()
for i, row in enumerate(added, 1):
    user = row["messages"][-2]["content"]
    try:
        ents = json.loads(row["messages"][-1]["content"])["entities"]
    except Exception:
        continue
    if not any(e["type"] == "PROMPT_INJECTION" for e in ents) and narrow.search(user):
        missed_injection.add(i)

drop = sorted(hard_rows | conn_rows | missed_injection)
print(f"generated rows in: {len(added)}")
print(f"hard-error rows: {sorted(hard_rows)}")
print(f"connection-string violation rows: {sorted(conn_rows)}")
print(f"missed-injection rows: {sorted(missed_injection)}")
print(f"dropping {len(drop)} rows: {drop}")
kept = [r for i, r in enumerate(added, 1) if i not in drop]
print(f"kept generated rows: {len(kept)}")

if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True)
for name in ("config.yaml", "job_description.json"):
    shutil.copyfile(GEN / "new" / name, OUT / name)
shutil.copyfile(GEN / "parent" / "test.jsonl", OUT / "test.jsonl")
with (OUT / "train.jsonl").open("w") as f:
    for row in seeds + kept:
        f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
print(f"wrote {OUT}: train {len(seeds) + len(kept)}, test 150")
