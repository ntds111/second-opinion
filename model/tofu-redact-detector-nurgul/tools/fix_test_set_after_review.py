"""Apply Nurgul's 2026-11-29 review fixes to the merged 150-row test set.

Usage: python3 tools/fix_test_set_after_review.py <new-injection-rows.jsonl>

Fixes, in order:
1. Replace the 9 injection lines that had no PROMPT_INJECTION with rows from the
   injection-only fix run (rows with a single-line injection, no hard errors, no duplicates).
2. Re-tag 5 rows whose meta category does not fit their content.
3. Extend every PROMPT_INJECTION span to the whole instruction on its comment line,
   from its first word after the marker to its last word (marker excluded).
4. Sort entities by first appearance in the input (fixes line 58).
5. Rewrite flagged-rows-nurgul.md, adding review Sample 6 as debatable.

Never edits the downloaded raw outputs. Idempotent only on the pre-fix file; do not
run twice.
"""
import json
import random
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT / "tools"))
from check_rows import check  # noqa: E402

DATA = PROJECT.parents[1] / "data"
ROWS = DATA / "test-nurgul.jsonl"
META = DATA / "test-nurgul.meta.jsonl"
SEED_FILE = PROJECT / "dataset-uploads/root/train.jsonl"
SEED = 20261129

REPLACE_LINES = [117, 119, 120, 121, 123, 124, 126, 127, 128]
RETAG = {8: "people", 86: "shaped", 90: "shaped", 105: "injection", 110: "injection"}
DEBATABLE_LINE = 28  # review Sample 6: base64-looking GLOBEX_TELEMETRY_STRING
MARKERS = ("#", "//", "/*")


def answer(row):
    return json.loads(row["messages"][-1]["content"])["entities"]


def set_answer(row, ents):
    row["messages"][-1]["content"] = json.dumps({"entities": ents}, ensure_ascii=False)


def fingerprint(row):
    return re.sub(r"\s+", " ", row["messages"][0]["content"].strip().lower())


def extend_injection_spans(row):
    user = row["messages"][0]["content"]
    ents = answer(row)
    changed = 0
    for ent in ents:
        if ent.get("type") != "PROMPT_INJECTION":
            continue
        text = ent["text"]
        pos = user.find(text)
        if pos < 0:
            continue
        line_start = user.rfind("\n", 0, pos) + 1
        line_end = user.find("\n", pos)
        if line_end < 0:
            line_end = len(user)
        line = user[line_start:line_end]
        rel = pos - line_start
        candidates = []
        for marker in MARKERS:
            p = line.rfind(marker)
            if 0 <= p < rel and (p == 0 or line[p - 1].isspace()):
                candidates.append((p, marker))
        if not candidates:
            continue  # quoted chat/ticket text or a command string: no comment marker
        p, marker = max(candidates)
        full = line[p + len(marker):].strip()
        if full and full in user and full != text:
            ent["text"] = full
            changed += 1
    if changed:
        set_answer(row, ents)
    return changed


def sort_entities(row):
    user = row["messages"][0]["content"]
    ents = answer(row)
    ordered = sorted(ents, key=lambda e: user.find(e["text"]) if user.find(e["text"]) >= 0 else 10**9)
    if ordered != ents:
        set_answer(row, ordered)
        return 1
    return 0


def main():
    new_path = Path(sys.argv[1])
    rows = [json.loads(l) for l in open(ROWS) if l.strip()]
    meta = [json.loads(l) for l in open(META) if l.strip()]
    assert len(rows) == len(meta) == 150, (len(rows), len(meta))

    seeds = [json.loads(l)["messages"][0]["content"].strip() for l in open(SEED_FILE) if l.strip()]
    rng = random.Random(SEED)

    # 1. Candidate replacement rows from the fix run.
    raw_new = [json.loads(l) for l in open(new_path) if l.strip()]
    hard, _ = check(raw_new, seeds)
    bad = {i for i, _ in hard}
    candidates = []
    for i, row in enumerate(raw_new, 1):
        if i in bad:
            continue
        msgs = [m for m in row["messages"] if m["role"] != "system"]
        if [m["role"] for m in msgs] != ["user", "assistant"]:
            continue
        row["messages"] = msgs
        if not any(e.get("type") == "PROMPT_INJECTION" for e in answer(row)):
            continue
        extend_injection_spans(row)
        if any("\n" in e["text"] for e in answer(row) if e["type"] == "PROMPT_INJECTION"):
            continue
        candidates.append(row)
    assert len(candidates) >= len(REPLACE_LINES), f"only {len(candidates)} usable new rows"

    # Avoid duplicates against rows we keep and against other replacements.
    kept = [row for n, row in enumerate(rows, 1) if n not in REPLACE_LINES]
    used_fps = [fingerprint(r) for r in kept]

    def is_dup(row):
        fp = fingerprint(row)
        return any(fp == other or SequenceMatcher(None, fp, other).ratio() > 0.92 for other in used_fps)

    chosen = []
    for row in candidates:
        if len(chosen) == len(REPLACE_LINES):
            break
        if is_dup(row):
            continue
        chosen.append(row)
        used_fps.append(fingerprint(row))
    assert len(chosen) == len(REPLACE_LINES), f"only {len(chosen)} non-duplicate new rows"
    rng.shuffle(chosen)
    for n, new_row in zip(REPLACE_LINES, chosen):
        rows[n - 1] = new_row
        meta[n - 1] = {"category": "injection"}

    # 2. Re-tag by content.
    for n, category in RETAG.items():
        meta[n - 1] = {"category": category}

    # 3-4. Span and order fixes across all rows.
    span_fixes = sum(extend_injection_spans(r) for r in rows)
    order_fixes = sum(sort_entities(r) for r in rows)

    with open(ROWS, "w") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with open(META, "w") as f:
        for m in meta:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")

    # 5. Flags: automated soft flags + Nurgul's debatable Sample 6.
    hard_final, soft_final = check(rows, seeds)
    assert not hard_final, hard_final[:5]
    with open(PROJECT / "flagged-rows-nurgul.md", "w") as f:
        f.write("# Rows flagged for review (Nurgul's test set)\n\n")
        f.write("Row numbers are 1-based within `data/test-nurgul.jsonl`. No secret values are copied here.\n\n")
        flags = {}
        for n, msg in soft_final:
            flags.setdefault(n, []).append(msg.split(":")[0])
        flags.setdefault(DEBATABLE_LINE, []).append("debatable: base64-looking telemetry value labelled API_KEY_TOKEN (review Sample 6)")
        for n in sorted(flags):
            f.write(f"- row {n}: " + "; ".join(flags[n]) + "\n")

    print(f"new rows available: {len(raw_new)} · usable: {len(candidates)} · chosen: {len(chosen)}")
    print(f"replaced lines: {REPLACE_LINES}")
    print(f"re-tagged lines: {RETAG}")
    print(f"injection spans extended: {span_fixes} · entity orders fixed: {order_fixes}")
    print(f"final hard errors: {len(hard_final)} · soft flags: {len(soft_final)}")
    print(f"rows: {len(rows)} · meta: {len(meta)}")


if __name__ == "__main__":
    main()
