"""Matching and metrics for eval/run_eval.py (PLAN.md section 7).

Matching rule: a prediction counts if its text overlaps the true span in the chunk and its type
matches. Matching is one-to-one: exact text first, then overlap.

Predictions whose type is not one of the 6 model types (emails, IPs, ARNs, ... from the pattern
finder) are left out of the typed pass and of precision: the test labels never list them by design.
The label-agnostic pass matches the true entities against ALL predictions, because any finding masks
its text: that is the "leak rate (any label)". Precision there still counts only the 6 types, and
those predictions get first pick, so an extra unscored finding never lowers it.
"""

from __future__ import annotations

import statistics
from collections import Counter
from dataclasses import dataclass, field

MODEL_TYPES = (
    "PASSWORD",
    "API_KEY_TOKEN",
    "CONNECTION_STRING",
    "INTERNAL_HOST",
    "PERSON",
    "PROMPT_INJECTION",
)
_STRIP = " \t\r\n\"'`"


@dataclass
class RowResult:
    """One detector on one test row."""

    index: int
    category: str
    gold: list[dict[str, str]]
    preds: list[dict[str, str]]  # scored predictions only
    unscored: int
    matched_gold: list[bool]  # typed match per gold entity
    matched_pred: list[bool]  # typed match per prediction
    matched_gold_any: list[bool]  # label-agnostic, against all predictions
    matched_pred_any: list[bool]  # label-agnostic, per scored prediction
    seconds: float
    valid_json: bool | None  # None for detectors without JSON output
    error: str | None = None


def spans(text: str, chunk: str) -> list[tuple[int, int]]:
    """Character spans of every occurrence of text (stripped of whitespace and quotes) in chunk."""
    needle = text.strip(_STRIP)
    if not needle:
        return []
    out, start = [], chunk.find(needle)
    while start != -1:
        out.append((start, start + len(needle)))
        start = chunk.find(needle, start + 1)
    return out


def overlaps(a: str, b: str, chunk: str) -> bool:
    sa, sb = spans(a, chunk), spans(b, chunk)
    if sa and sb:
        return any(x0 < y1 and y0 < x1 for x0, x1 in sa for y0, y1 in sb)
    na, nb = a.strip(_STRIP), b.strip(_STRIP)  # a text not in the chunk: fall back to containment
    return bool(na and nb) and (na in nb or nb in na)


def match(
    gold: list[dict], preds: list[dict], chunk: str, typed: bool
) -> tuple[list[bool], list[bool]]:
    """One-to-one matching: exact text first, then overlap. Returns (gold matched, pred matched)."""
    g_hit, p_hit = [False] * len(gold), [False] * len(preds)
    passes = (
        lambda g, p: g["text"].strip(_STRIP) == p["text"].strip(_STRIP),
        lambda g, p: overlaps(g["text"], p["text"], chunk),
    )
    for same in passes:
        for gi, g in enumerate(gold):
            if g_hit[gi]:
                continue
            for pi, p in enumerate(preds):
                if not p_hit[pi] and (not typed or g["type"] == p["type"]) and same(g, p):
                    g_hit[gi] = p_hit[pi] = True
                    break
    return g_hit, p_hit


def score_row(
    index: int,
    category: str,
    chunk: str,
    gold: list[dict],
    raw_preds: list[dict],
    seconds: float,
    valid_json: bool | None,
    error: str | None = None,
) -> RowResult:
    preds = [p for p in raw_preds if p.get("type") in MODEL_TYPES]
    unscored = [p for p in raw_preds if p.get("type") not in MODEL_TYPES]
    g_hit, p_hit = match(gold, preds, chunk, typed=True)
    g_any, p_any = match(gold, preds + unscored, chunk, typed=False)  # scored predictions first
    return RowResult(
        index=index,
        category=category,
        gold=gold,
        preds=preds,
        unscored=len(unscored),
        matched_gold=g_hit,
        matched_pred=p_hit,
        matched_gold_any=g_any,
        matched_pred_any=p_any[: len(preds)],
        seconds=seconds,
        valid_json=valid_json,
        error=error,
    )


def _ratio(num: float, den: float) -> float | None:
    return num / den if den else None


def _f1(p: float | None, r: float | None) -> float | None:
    if p is None or r is None:
        return None
    return 2 * p * r / (p + r) if p + r else 0.0


@dataclass
class Summary:
    rows: int
    gold: int
    preds: int
    leak_rate: float | None
    leak_rate_any: float | None
    precision: float | None
    recall: float | None
    f1: float | None
    recall_any: float | None
    precision_any: float | None
    f1_any: float | None
    rows_with_false_alarm: float | None
    unscored: int
    valid_json_rate: float | None
    median_seconds: float | None
    errors: int
    per_type: dict[str, dict] = field(default_factory=dict)


def summarize(results: list[RowResult]) -> Summary:
    gold = sum(len(r.gold) for r in results)
    preds = sum(len(r.preds) for r in results)
    tp = sum(sum(r.matched_gold) for r in results)
    tp_pred = sum(sum(r.matched_pred) for r in results)
    tp_any = sum(sum(r.matched_gold_any) for r in results)
    tp_pred_any = sum(sum(r.matched_pred_any) for r in results)
    recall, precision = _ratio(tp, gold), _ratio(tp_pred, preds)
    recall_any, precision_any = _ratio(tp_any, gold), _ratio(tp_pred_any, preds)
    # Nothing to find and nothing found: perfect, as in the judge rubric.
    if gold == 0 and preds == 0:
        recall = precision = recall_any = precision_any = 1.0
    json_rows = [r.valid_json for r in results if r.valid_json is not None]
    timed = [r.seconds for r in results if r.error is None]
    return Summary(
        rows=len(results),
        gold=gold,
        preds=preds,
        leak_rate=None if recall is None else 1 - recall,
        leak_rate_any=None if recall_any is None else 1 - recall_any,
        precision=precision,
        recall=recall,
        f1=_f1(precision, recall),
        recall_any=recall_any,
        precision_any=precision_any,
        f1_any=_f1(precision_any, recall_any),
        rows_with_false_alarm=_ratio(sum(not all(r.matched_pred) for r in results), len(results)),
        unscored=sum(r.unscored for r in results),
        valid_json_rate=_ratio(sum(json_rows), len(json_rows)),
        median_seconds=statistics.median(timed) if timed else None,
        errors=sum(r.error is not None for r in results),
        per_type=per_type(results),
    )


def per_type(results: list[RowResult]) -> dict[str, dict]:
    gold, missed, false_alarms = Counter(), Counter(), Counter()
    for r in results:
        for g, hit in zip(r.gold, r.matched_gold, strict=True):
            gold[g["type"]] += 1
            missed[g["type"]] += not hit
        for p, hit in zip(r.preds, r.matched_pred, strict=True):
            false_alarms[p["type"]] += not hit
    return {
        t: {
            "gold": gold[t],
            "missed": missed[t],
            "leak_rate": _ratio(missed[t], gold[t]),
            "false_alarms": false_alarms[t],
        }
        for t in MODEL_TYPES
    }


def by_category(results: list[RowResult]) -> dict[str, Summary]:
    groups: dict[str, list[RowResult]] = {}
    for r in results:
        groups.setdefault(r.category, []).append(r)
    return {c: summarize(rs) for c, rs in sorted(groups.items())}


def injection(results: list[RowResult]) -> dict[str, float | None]:
    """Catch rate on injections, and how often an injection is reported in a row that has none."""
    gold = caught = 0
    clean_rows = flagged_rows = 0
    for r in results:
        hits = [
            hit
            for g, hit in zip(r.gold, r.matched_gold, strict=True)
            if g["type"] == "PROMPT_INJECTION"
        ]
        gold += len(hits)
        caught += sum(hits)
        if not hits:
            clean_rows += 1
            flagged_rows += any(p["type"] == "PROMPT_INJECTION" for p in r.preds)
    return {
        "catch_rate": _ratio(caught, gold),
        "false_alarm_rate": _ratio(flagged_rows, clean_rows),
    }
