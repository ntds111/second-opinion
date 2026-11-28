"""Benchmark all tofu-redact detectors on a test JSONL split (PLAN.md section 7)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from eval.config import (
    DEFAULT_META_FILE,
    DEFAULT_TEST_FILE,
    FALLBACK_FIXTURE_META_FILE,
    FALLBACK_FIXTURE_TEST_FILE,
    GEMINI_FALLBACK_MODEL,
    GEMINI_PRIMARY_MODEL,
    LOCAL_BASE_URL,
    LOCAL_FINETUNED_URL,
)
from tofu_redact.detect import (
    DetectResponse,
    _strip_code_fences,
    detect_with_meta,
    load_system_prompt,
)
from tofu_redact.regex_rules import find_betterleaks_spans, find_regex_spans


@dataclass(frozen=True)
class EvalEntity:
    text: str
    type: str
    start: int
    end: int


@dataclass
class RowOutcome:
    idx: int
    category: str
    gold_count: int
    pred_count: int
    typed_tp: int
    agnostic_tp: int
    valid_json: bool
    ms: float
    missed: list[dict[str, str]]
    false_alarms: list[dict[str, str]]


def _parse_row(line: str) -> tuple[str, list[dict[str, str]]]:
    obj = json.loads(line)
    if "messages" in obj:
        msgs = {m["role"]: m["content"] for m in obj["messages"]}
        text = msgs["user"]
        ans = json.loads(msgs["assistant"])
        return text, list(ans.get("entities", []))
    return obj["input"], list(obj["output"].get("entities", []))


def _locate_entities(text: str, raw_entities: list[dict[str, str]]) -> list[EvalEntity]:
    located: list[EvalEntity] = []
    used: set[tuple[int, int, str]] = set()
    for ent in raw_entities:
        t = ent.get("text", "")
        lbl = ent.get("type", "")
        if not t:
            continue
        pos = 0
        found = False
        while True:
            idx = text.find(t, pos)
            if idx == -1:
                break
            key = (idx, idx + len(t), lbl)
            if key not in used:
                used.add(key)
                located.append(EvalEntity(text=t, type=lbl, start=idx, end=idx + len(t)))
                found = True
                break
            pos = idx + 1
        if not found:
            located.append(EvalEntity(text=t, type=lbl, start=-1, end=-1))
    return located


def _overlaps(a: EvalEntity, b: EvalEntity) -> bool:
    if a.start >= 0 and b.start >= 0:
        return max(a.start, b.start) < min(a.end, b.end)
    return a.text in b.text or b.text in a.text


def _match_entities(
    gold: list[EvalEntity],
    pred: list[EvalEntity],
    require_same_type: bool,
) -> tuple[int, list[EvalEntity], list[EvalEntity]]:
    matched_pred: set[int] = set()
    matched_gold: set[int] = set()
    for gi, g in enumerate(gold):
        for pi, p in enumerate(pred):
            if pi in matched_pred:
                continue
            if require_same_type and g.type != p.type:
                continue
            if _overlaps(g, p):
                matched_gold.add(gi)
                matched_pred.add(pi)
                break
    missed = [g for gi, g in enumerate(gold) if gi not in matched_gold]
    false_alarms = [p for pi, p in enumerate(pred) if pi not in matched_pred]
    return len(matched_gold), missed, false_alarms


def _run_gemini(chunk: str, system_prompt: str) -> tuple[list[dict[str, str]], bool]:
    """Call Google Gemini cloud baseline (eval/ only, synthetic data only)."""
    from google import genai
    from google.genai import types

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set for gemini baseline")

    client = genai.Client(api_key=api_key)
    models_to_try = [GEMINI_PRIMARY_MODEL, GEMINI_FALLBACK_MODEL]
    last_err: Exception | None = None

    for model_id in models_to_try:
        for attempt in range(3):
            try:
                resp = client.models.generate_content(
                    model=model_id,
                    contents=chunk,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0,
                        response_mime_type="application/json",
                    ),
                )
                raw = _strip_code_fences(resp.text or "{}")
                parsed = DetectResponse.model_validate_json(raw)
                out = [
                    {"text": e.text, "type": e.type}
                    for e in parsed.entities
                    if e.text in chunk
                ]
                return out, True
            except Exception as exc:
                last_err = exc
                msg = str(exc)
                if "429" in msg:
                    print(f"Gemini 429 rate/spend limit on {model_id}: {msg}", file=sys.stderr)
                    break
                if "503" in msg and attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break

    print(f"Gemini fallback failure: {last_err}", file=sys.stderr)
    return [], False


def evaluate_detector(
    name: str,
    rows: list[tuple[str, list[dict[str, str]], str]],
    base_url: str,
    tuned_url: str,
    model_size_mb: float | None = None,
) -> tuple[dict[str, Any], list[RowOutcome]]:
    outcomes: list[RowOutcome] = []
    system_prompt = load_system_prompt()
    type_gold: defaultdict[str, int] = defaultdict(int)
    type_missed: defaultdict[str, int] = defaultdict(int)
    cat_stats: defaultdict[str, dict[str, int]] = defaultdict(
        lambda: {"rows": 0, "gold": 0, "missed": 0, "fa": 0}
    )

    for idx, (text, gold_raw, category) in enumerate(rows):
        t0 = time.perf_counter()
        valid_json = True
        if name == "regex":
            preds_raw = [
                {"text": s.text, "type": s.type}
                for s in find_regex_spans(text, use_betterleaks=False)
                if s.type != "HIDDEN_UNICODE"
            ]
        elif name == "betterleaks":
            preds_raw = [
                {"text": s.text, "type": s.type}
                for s in find_betterleaks_spans(text)
            ]
        elif name == "base":
            preds_raw, valid_json = detect_with_meta(
                text, base_url=base_url, system_prompt=system_prompt
            )
        elif name == "finetuned":
            preds_raw, valid_json = detect_with_meta(
                text, base_url=tuned_url, system_prompt=system_prompt
            )
        elif name == "hybrid":
            r_spans = [
                {"text": s.text, "type": s.type}
                for s in find_regex_spans(text, use_betterleaks=False)
                if s.type != "HIDDEN_UNICODE"
            ]
            m_spans, valid_json = detect_with_meta(
                text, base_url=tuned_url, system_prompt=system_prompt
            )
            seen = {(x["text"], x["type"]) for x in r_spans}
            preds_raw = list(r_spans)
            for m in m_spans:
                if (m["text"], m["type"]) not in seen:
                    preds_raw.append(m)
                    seen.add((m["text"], m["type"]))
        elif name == "gemini":
            preds_raw, valid_json = _run_gemini(text, system_prompt)
        else:
            raise ValueError(f"Unknown detector: {name}")

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        gold = _locate_entities(text, gold_raw)
        pred = _locate_entities(text, preds_raw)

        typed_tp, missed_ents, fa_ents = _match_entities(gold, pred, require_same_type=True)
        agnostic_tp, _, _ = _match_entities(gold, pred, require_same_type=False)

        for g in gold:
            type_gold[g.type] += 1
        for m in missed_ents:
            type_missed[m.type] += 1

        cs = cat_stats[category]
        cs["rows"] += 1
        cs["gold"] += len(gold)
        cs["missed"] += len(missed_ents)
        cs["fa"] += len(fa_ents)

        outcomes.append(
            RowOutcome(
                idx=idx,
                category=category,
                gold_count=len(gold),
                pred_count=len(pred),
                typed_tp=typed_tp,
                agnostic_tp=agnostic_tp,
                valid_json=valid_json,
                ms=elapsed_ms,
                missed=[{"text": m.text, "type": m.type} for m in missed_ents],
                false_alarms=[{"text": f.text, "type": f.type} for f in fa_ents],
            )
        )

    total_gold = sum(o.gold_count for o in outcomes)
    total_pred = sum(o.pred_count for o in outcomes)
    total_tp = sum(o.typed_tp for o in outcomes)
    total_agn_tp = sum(o.agnostic_tp for o in outcomes)

    precision = total_tp / total_pred if total_pred else (1.0 if total_gold == 0 else 0.0)
    recall = total_tp / total_gold if total_gold else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    leak_rate = 1.0 - recall
    leak_agnostic = 1.0 - (total_agn_tp / total_gold if total_gold else 1.0)

    empty_rows = [o for o in outcomes if o.gold_count == 0]
    hard_neg_fa = (
        sum(1 for o in empty_rows if o.pred_count > 0) / len(empty_rows)
        if empty_rows
        else 0.0
    )

    avg_ms = sum(o.ms for o in outcomes) / len(outcomes) if outcomes else 0.0
    valid_rate = sum(1 for o in outcomes if o.valid_json) / len(outcomes) if outcomes else 1.0

    per_type_leak = {
        t: (type_missed[t] / cnt if cnt else 0.0) for t, cnt in sorted(type_gold.items())
    }
    per_cat = {
        c: {
            "rows": st["rows"],
            "leak_rate": st["missed"] / st["gold"] if st["gold"] else 0.0,
            "false_alarms": st["fa"],
        }
        for c, st in sorted(cat_stats.items())
    }

    summary = {
        "detector": name,
        "offline": "No (Cloud)" if name == "gemini" else "Yes",
        "rows": len(outcomes),
        "gold_entities": total_gold,
        "pred_entities": total_pred,
        "leak_rate": round(leak_rate, 4),
        "leak_rate_agnostic": round(leak_agnostic, 4),
        "precision": round(precision, 4),
        "f1": round(f1, 4),
        "hard_neg_fa_rate": round(hard_neg_fa, 4),
        "valid_json_rate": round(valid_rate, 4),
        "ms_per_chunk": round(avg_ms, 1),
        "model_size_mb": model_size_mb if model_size_mb is not None else "-",
        "per_type_leak": per_type_leak,
        "per_category": per_cat,
    }
    return summary, outcomes


def _write_reports(
    out_dir: Path,
    summaries: list[dict[str, Any]],
    all_outcomes: dict[str, list[RowOutcome]],
    test_path: Path,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    # CSV
    csv_fields = [
        "detector",
        "offline",
        "rows",
        "leak_rate",
        "leak_rate_agnostic",
        "precision",
        "f1",
        "hard_neg_fa_rate",
        "valid_json_rate",
        "ms_per_chunk",
        "model_size_mb",
    ]
    with (out_dir / "results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for s in summaries:
            writer.writerow({k: s[k] for k in csv_fields})

    # Markdown results
    md = [
        f"# Evaluation Results (`{test_path}`)\n",
        "| Detector | Offline? | Leak Rate ↓ | Agnostic Leak ↓ | Precision ↑ "
        "| F1 ↑ | Hard-Neg FA ↓ | Valid JSON | ms/chunk | Size (MB) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summaries:
        md.append(
            f"| **{s['detector']}** | {s['offline']} | {s['leak_rate']:.1%} | "
            f"{s['leak_rate_agnostic']:.1%} | {s['precision']:.1%} | **{s['f1']:.1%}** | "
            f"{s['hard_neg_fa_rate']:.1%} | {s['valid_json_rate']:.1%} | "
            f"{s['ms_per_chunk']:.1f} | {s['model_size_mb']} |"
        )

    md.append("\n## Per-Category Leak Rate & False Alarms\n")
    cats = sorted({c for s in summaries for c in s["per_category"]})
    if cats:
        header = "| Detector | " + " | ".join(cats) + " |"
        sep = "|---|" + "|".join("---:" for _ in cats) + "|"
        md.extend([header, sep])
        for s in summaries:
            cells = []
            for c in cats:
                st = s["per_category"].get(c, {})
                cells.append(f"{st.get('leak_rate', 0.0):.0%} (FA:{st.get('false_alarms', 0)})")
            md.append(f"| **{s['detector']}** | " + " | ".join(cells) + " |")

    (out_dir / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # Errors markdown
    err_lines = [f"# Error Analysis (`{test_path}`)\n"]
    for name, outcomes in all_outcomes.items():
        misses = [o for o in outcomes if o.missed]
        fas = [o for o in outcomes if o.false_alarms]
        err_lines.append(
            f"## {name} ({len(misses)} rows with misses, {len(fas)} rows with false alarms)\n"
        )
        for o in outcomes:
            if not o.missed and not o.false_alarms:
                continue
            err_lines.append(
                f"- **Row {o.idx}** (`{o.category}`): "
                f"missed={o.missed} | false_alarms={o.false_alarms}"
            )
        err_lines.append("")
    (out_dir / "errors.md").write_text("\n".join(err_lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Evaluate tofu-redact detectors on JSONL test set.")
    ap.add_argument("--test-file", type=Path, default=None)
    ap.add_argument("--meta-file", type=Path, default=None)
    ap.add_argument(
        "--detectors",
        default="regex,betterleaks",
        help="Comma-separated: regex,betterleaks,base,finetuned,hybrid,gemini",
    )
    ap.add_argument("--base-url", default=LOCAL_BASE_URL)
    ap.add_argument("--tuned-url", default=LOCAL_FINETUNED_URL)
    ap.add_argument("--model-size-mb", type=float, default=None)
    ap.add_argument("--out-dir", type=Path, default=Path("eval"))
    args = ap.parse_args(argv)

    test_path = args.test_file
    if test_path is None:
        test_path = DEFAULT_TEST_FILE if DEFAULT_TEST_FILE.is_file() else FALLBACK_FIXTURE_TEST_FILE

    meta_path = args.meta_file
    if meta_path is None:
        meta_path = DEFAULT_META_FILE if DEFAULT_META_FILE.is_file() else FALLBACK_FIXTURE_META_FILE

    raw_lines = [
        line for line in test_path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    meta_cats: list[str] = []
    if meta_path.is_file():
        meta_cats = [
            json.loads(line).get("category", "uncategorized")
            for line in meta_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    rows: list[tuple[str, list[dict[str, str]], str]] = []
    for i, line in enumerate(raw_lines):
        text, ents = _parse_row(line)
        cat = meta_cats[i] if i < len(meta_cats) else "uncategorized"
        rows.append((text, ents, cat))

    detectors = [d.strip() for d in args.detectors.split(",") if d.strip()]
    summaries: list[dict[str, Any]] = []
    all_outcomes: dict[str, list[RowOutcome]] = {}

    for det in detectors:
        sz = args.model_size_mb if det in {"finetuned", "hybrid"} else None
        summary, outcomes = evaluate_detector(
            det, rows, base_url=args.base_url, tuned_url=args.tuned_url, model_size_mb=sz
        )
        summaries.append(summary)
        all_outcomes[det] = outcomes

    _write_reports(args.out_dir, summaries, all_outcomes, test_path)
    print((args.out_dir / "results.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
