"""Merge the seven per-category test-generation runs into Nurgul's 150-row test set.

Usage: python3 merge_test_set.py

Reads the downloaded `output/new/test.jsonl` of each run, drops rows that fail
`tools/check_rows.py`, drops the system message (Dataset rows are [user, assistant]),
drops exact/near-duplicate inputs across runs, then trims with a fixed seed to the
agreed per-category counts. Writes `data/test-nurgul.jsonl` and its `.meta.jsonl`,
a coverage table, a flagged-rows file and an 18-row review sample.
The script never edits the downloaded raw outputs.
"""
import json
import random
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
sys.path.insert(0, str(PROJECT / "tools"))
from check_rows import check, source_guess  # noqa: E402

DATA = PROJECT.parents[1] / "data"
SEED_FILE = PROJECT / "dataset-uploads/root/train.jsonl"
SEED = 20261128

RUNS = {
    "shaped": ("full-shaped", 23, 3),
    "unshaped": ("full-unshaped", 30, 3),
    "in-sentence": ("full-in-sentence", 22, 3),
    "hosts": ("full-hosts", 23, 3),
    "people": ("full-people", 15, 2),
    "injection": ("full-injection", 15, 2),
    "none": ("full-none", 22, 2),
}
EXTRA_NONE = "full-none-2"
DUP_RATIO = 0.92


def answer(row):
    return json.loads(row["messages"][-1]["content"])["entities"]


def fingerprint(row):
    return re.sub(r"\s+", " ", row["messages"][-2]["content"].strip().lower())


def main():
    seeds = [json.loads(l)["messages"][0]["content"].strip() for l in open(SEED_FILE) if l.strip()]
    rng = random.Random(SEED)
    picked, stats, flags = [], [], []

    for category, (dirname, target, review_n) in RUNS.items():
        dirs = [dirname] + ([EXTRA_NONE] if category == "none" else [])
        raw, hard, soft, kept = [], [], [], []
        for d in dirs:
            path = ROOT / d / "output/new/test.jsonl"
            rows = [json.loads(l) for l in open(path) if l.strip()]
            h, s = check(rows, seeds)
            hard += [(d, i, m) for i, m in h]
            soft += [(d, i, m) for i, m in s]
            bad = {i for i, _ in h}
            for i, row in enumerate(rows, 1):
                if i in bad:
                    continue
                msgs = [m for m in row["messages"] if m["role"] != "system"]
                assert [m["role"] for m in msgs] == ["user", "assistant"], (d, i)
                row["messages"] = msgs
                if category == "none" and answer(row):
                    continue
                kept.append((d, i, row))
        stats.append((category, target, len(kept)))
        assert len(kept) >= target, f"{category}: {len(kept)} rows kept, need {target}"

        # Drop exact and near-duplicate inputs, across all categories as well.
        unique = []
        for d, i, row in kept:
            fp = fingerprint(row)
            if any(fp == other or SequenceMatcher(None, fp, other).ratio() > DUP_RATIO
                   for other, _ in seen):
                continue
            seen.append((fp, category))
            unique.append((d, i, row))
        assert len(unique) >= target, f"{category}: {len(unique)} unique rows, need {target}"
        stats[-1] = (category, target, len(kept), len(unique))

        sample = sorted(rng.sample(range(len(unique)), target))
        for n in sample:
            d, i, row = unique[n]
            picked.append((category, d, i, row))
        review_n = min(review_n, target)
        review_sample = sorted(rng.sample(range(len(unique)), review_n))
        for n in review_sample:
            d, i, row = unique[n]
            flags.append((category, d, i, row))

    seen.clear()
    assert len(picked) == 150, len(picked)
    DATA.mkdir(parents=True, exist_ok=True)
    with open(DATA / "test-nurgul.jsonl", "w") as f:
        for _, _, _, row in picked:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with open(DATA / "test-nurgul.meta.jsonl", "w") as f:
        for category, _, _, _ in picked:
            f.write(json.dumps({"category": category}) + "\n")

    counts = defaultdict(Counter)
    types = defaultdict(Counter)
    for category, _, _, row in picked:
        user = row["messages"][0]["content"]
        counts[category][source_guess(user)] += 1
        for ent in answer(row):
            types[category][ent["type"]] += 1
    sources = sorted({s for c in counts.values() for s in c})
    type_names = ["PASSWORD", "API_KEY_TOKEN", "CONNECTION_STRING", "INTERNAL_HOST", "PERSON", "PROMPT_INJECTION"]
    with open(PROJECT / "coverage-nurgul.md", "w") as f:
        f.write("# Test set coverage: Nurgul (150 rows)\n\n")
        f.write("| Category | Rows | " + " | ".join(sources) + " |\n|---:|---:|" + "---:|" * len(sources) + "\n")
        for category, (_, target, _, _) in zip(RUNS, stats):
            f.write(f"| {category} | {target} | " + " | ".join(str(counts[category][s]) for s in sources) + " |\n")
        f.write("\n## Entity types per category\n\n")
        f.write("| Category | " + " | ".join(type_names) + " |\n|---|" + "---:|" * len(type_names) + "\n")
        for category in RUNS:
            f.write(f"| {category} | " + " | ".join(str(types[category][t]) for t in type_names) + " |\n")

    with open(PROJECT / "flagged-rows-nurgul.md", "w") as f:
        f.write("# Rows flagged for review (Nurgul's test set)\n\n")
        f.write("Row numbers are 1-based within `data/test-nurgul.jsonl`. No secret values are copied here.\n\n")
        for n, (category, d, i, row) in enumerate(picked, 1):
            _, s = check([row], seeds)
            if s:
                f.write(f"- row {n} (`{category}`, from {d} #{i}): " + "; ".join(m.split(":")[0] for _, m in s) + "\n")

    with open(PROJECT / "review-sample-nurgul.md", "w") as f:
        f.write("# Review sample: 18 rows of Nurgul's test set\n\n")
        f.write("Read each input with its expected answer. Flag wrong labels, unrealistic inputs and\n")
        f.write("judgement calls (especially hex-looking values, Slack webhooks and multi-line injections).\n\n")
        for n, (category, d, i, row) in enumerate(flags, 1):
            f.write(f"## Sample {n} — category `{category}` (from {d} #{i})\n\n")
            f.write("**Input:**\n\n```text\n" + row["messages"][0]["content"] + "\n```\n\n")
            f.write("**Expected:** `" + row["messages"][1]["content"] + "`\n\n")

    print("kept/raw after hard errors and empty filter, then unique:")
    for s in stats:
        print("  ", s)
    print("test rows:", len(picked), "· meta rows:", len(picked))
    print("source mix:", dict(Counter(source_guess(row["messages"][0]["content"]) for _, _, _, row in picked)))
    print("wrote:", DATA / "test-nurgul.jsonl", DATA / "test-nurgul.meta.jsonl")
    print("wrote: coverage-nurgul.md, flagged-rows-nurgul.md, review-sample-nurgul.md")


seen = []
if __name__ == "__main__":
    main()
