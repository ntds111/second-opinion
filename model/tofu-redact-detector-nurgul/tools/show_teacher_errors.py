"""Print the teacher's wrong answers from a distil predictions file.

Usage: python3 tools/show_teacher_errors.py <predictions.jsonl> [--limit N] [--metric NAME]

A row is wrong when its primary metric score is < 1 (default metric: llm-as-a-judge).
Prints the input, the reference entities and the predicted entities, plus a short
missing/extra/type-mismatch summary. Never prints secrets outside the input file.
"""
import argparse
import json
from collections import Counter


def content(value):
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        if "content" in value:
            return content(value["content"])
        if "role" in value:
            return content(value.get("text", ""))
    if isinstance(value, list):
        return "\n".join(content(v) for v in value)
    return ""


def user_text(prompt):
    if isinstance(prompt, list):
        return "\n".join(content(m) for m in prompt if (m.get("role") if isinstance(m, dict) else None) == "user")
    return content(prompt)


def entities(value):
    try:
        obj = json.loads(content(value))
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get("entities"), list):
        return None
    return obj["entities"]


def key(ent):
    if not isinstance(ent, dict):
        return (str(ent), "")
    return (str(ent.get("text", "")), str(ent.get("type", "")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("predictions")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--metric", default="llm-as-a-judge")
    args = ap.parse_args()

    rows = [json.loads(l) for l in open(args.predictions) if l.strip()]
    if not rows:
        print("no rows")
        return
    scores = [k for k in rows[0] if isinstance(rows[0][k], (int, float))]
    print("numeric fields in first row:", scores)
    metric = args.metric if args.metric in rows[0] else None
    if metric is None:
        candidates = [k for k in scores if "judge" in k]
        metric = candidates[0] if candidates else (scores[0] if scores else None)
    print("metric used:", metric)

    bad = []
    for i, row in enumerate(rows, 1):
        score = row.get(metric) if metric else None
        if score is not None and score < 1:
            bad.append((i, score, row))
    print(f"rows: {len(rows)} · wrong (<1): {len(bad)}")
    for i, score, row in bad[:args.limit or len(bad)]:
        ref = entities(row.get("completion"))
        pred = entities(row.get("prediction"))
        print(f"\n--- row {i} · score {score} ---")
        print("INPUT:\n" + user_text(row.get("prompt"))[:1800])
        print("REFERENCE: " + json.dumps(ref, ensure_ascii=False))
        print("PREDICTED: " + json.dumps(entities(row.get("prediction")), ensure_ascii=False))
        if ref is None or pred is None:
            print("ISSUE: unparseable JSON")
            continue
        c_ref, c_pred = Counter(map(key, ref)), Counter(map(key, pred))
        missing = list((c_ref - c_pred).elements())
        extra = list((c_pred - c_ref).elements())
        same_text_diff_type = [
            (r, p) for r in ref for p in pred
            if r.get("text") == p.get("text") and r.get("type") != p.get("type")
        ]
        print("MISSING: " + json.dumps(missing, ensure_ascii=False))
        print("EXTRA: " + json.dumps(extra, ensure_ascii=False))
        if same_text_diff_type:
            print("TYPE MISMATCH: " + json.dumps(same_text_diff_type, ensure_ascii=False))


if __name__ == "__main__":
    main()
