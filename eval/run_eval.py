# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#     "google-genai==3.3.0",
#     "httpx==0.28.1",
#     "pydantic==2.14.3",
# ]
#
# [tool.uv]
# exclude-newer = "2026-11-14T00:00:00Z"
# ///
"""Product evidence: score each detector on a test set (PLAN.md section 7, list B).

    uv run eval/run_eval.py data/test-nurgul.jsonl
    uv run eval/run_eval.py eval/fixtures/test-fixture.jsonl --detectors regex
    bash scripts/with-env.sh --require=GEMINI_API_KEY uv run eval/run_eval.py data/test.jsonl

The test set's categories come from the .meta.jsonl next to it (one {"category": ...} per line, same
order). Writes eval/results.md, eval/results.csv and eval/errors.md, and prints the summary table.
Detectors that can't run (no llama-server on the port, no Betterleaks, no Gemini key) are
skipped and listed with the reason.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import sys
import tomllib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
ROOT = EVAL_DIR.parent
sys.path.insert(0, str(ROOT / "src"))

import detectors as det  # noqa: E402
import scoring  # noqa: E402

ALL_DETECTORS = ("regex", "betterleaks", "base", "trained", "hybrid", "gemini")
SUMMARY_METRICS = (
    "rows",
    "gold",
    "preds",
    "leak_rate",
    "leak_rate_any",
    "precision",
    "recall",
    "f1",
    "recall_any",
    "f1_any",
    "rows_with_false_alarm",
    "valid_json_rate",
    "median_seconds",
    "unscored",
    "errors",
)


@dataclass
class Row:
    line: int
    chunk: str
    gold: list[dict[str, str]]
    category: str


def load_rows(path: Path) -> list[Row]:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        messages = json.loads(line)["messages"]
        chunk = next(m["content"] for m in messages if m["role"] == "user")
        answer = next(m["content"] for m in messages if m["role"] == "assistant")
        gold = json.loads(answer)["entities"]
        rows.append(Row(n, chunk, gold, "uncategorised"))
    meta_path = path.with_name(path.name.removesuffix(".jsonl") + ".meta.jsonl")
    if not meta_path.is_file():
        print(f"warning: no {meta_path.name}, categories are 'uncategorised'", file=sys.stderr)
        return rows
    meta = [json.loads(m) for m in meta_path.read_text(encoding="utf-8").splitlines() if m.strip()]
    if len(meta) != len(rows):
        sys.exit(f"error: {meta_path.name} has {len(meta)} lines, {path.name} has {len(rows)} rows")
    for row, m in zip(rows, meta, strict=True):
        row.category = str(m.get("category") or "uncategorised")
    return rows


def check_labels(rows: list[Row]) -> None:
    bad_type = sum(g["type"] not in scoring.MODEL_TYPES for r in rows for g in r.gold)
    not_in_chunk = sum(g["text"] not in r.chunk for r in rows for g in r.gold)
    if bad_type or not_in_chunk:
        print(
            f"warning: test labels: {bad_type} with an unknown type, "
            f"{not_in_chunk} whose text is not in the chunk",
            file=sys.stderr,
        )


def build_detectors(names: list[str], config: dict) -> list:
    local, gemini = config.get("local", {}), config.get("gemini", {})
    type_map = config.get("type_map", {})
    regex = det.RegexDetector(type_map)
    trained = det.LocalModelDetector("trained model", local.get("trained_port", 8081))
    factory = {
        "regex": lambda: regex,
        "betterleaks": det.BetterleaksDetector,
        "base": lambda: det.LocalModelDetector("base model", local.get("base_port", 8080)),
        "trained": lambda: trained,
        "hybrid": lambda: det.HybridDetector(regex, trained),
        "gemini": lambda: det.GeminiDetector(
            gemini["model"], gemini["fallback_model"], gemini.get("max_output_tokens", 4096)
        ),
    }
    return [factory[n]() for n in names]


def run_detector(d, rows: list[Row]) -> tuple[list[scoring.RowResult], str | None]:
    results, note = [], None
    for i, row in enumerate(rows):
        try:
            p = d.predict(row.chunk)
        except det.QuotaExceeded as e:
            note = f"stopped after {i} of {len(rows)} rows: {e}"
            print(f"  {d.name}: {note}", file=sys.stderr)
            break
        results.append(
            scoring.score_row(
                row.line,
                row.category,
                row.chunk,
                row.gold,
                p.entities,
                p.seconds,
                p.valid_json,
                p.error,
            )
        )
    return results, note


# ---------- formatting ----------


def pct(x: float | None) -> str:
    return "—" if x is None else f"{x * 100:.1f}%"


def num(x: float | None) -> str:
    return "—" if x is None else f"{x:.3f}"


def size(n: int | None) -> str:
    return "—" if not n else f"{n / 1e9:.2f} GB"


def secs(x: float | None) -> str:
    return "—" if x is None else f"{x:.2f}"


def table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def cell(text: str, limit: int = 100) -> str:
    text = text.replace("\n", "⏎").replace("|", "\\|").replace("`", "'")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def hardware() -> str:
    try:
        ram = f"{os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2**30:.0f} GB RAM"
    except (ValueError, OSError, AttributeError):
        ram = "RAM unknown"
    return (
        f"{platform.system()} {platform.release()}, {platform.machine()}, {ram}, "
        f"Python {platform.python_version()}"
    )


def main_table(scored: list[tuple]) -> str:
    header = [
        "Detector",
        "Offline",
        "Leak rate",
        "Leak rate (any label)",
        "Precision",
        "F1",
        "F1 (any label)",
        "Rows with a false alarm",
        "Valid JSON",
        "s/chunk (median)",
        "Size",
        "Not scored",
        "Errors",
    ]
    body = []
    for d, results, note in scored:
        s = scoring.summarize(results)
        body.append(
            [
                d.name + (f" ({note})" if note else ""),
                "yes" if d.offline else "**no**",
                pct(s.leak_rate),
                pct(s.leak_rate_any),
                num(s.precision),
                num(s.f1),
                num(s.f1_any),
                pct(s.rows_with_false_alarm),
                pct(s.valid_json_rate),
                secs(s.median_seconds),
                size(getattr(d, "size_bytes", None)),
                str(s.unscored),
                str(s.errors),
            ]
        )
    return table(header, body)


def type_table(scored: list[tuple]) -> str:
    per = [(d, scoring.summarize(r).per_type) for d, r, _ in scored]
    body = []
    for t in scoring.MODEL_TYPES:
        gold = per[0][1][t]["gold"] if per else 0
        body.append(
            [f"`{t}`", str(gold)]
            + [f"{pct(p[t]['leak_rate'])} / {p[t]['false_alarms']}" for _, p in per]
        )
    return table(["Type", "True entities"] + [d.name for d, _ in per], body)


def category_table(scored: list[tuple]) -> str:
    per = [(d, scoring.by_category(r)) for d, r, _ in scored]
    categories = sorted({c for _, cats in per for c in cats})
    body = []
    for c in categories:
        rows = next((cats[c].rows for _, cats in per if c in cats), 0)
        cells = [
            f"{pct(cats[c].leak_rate)} / {pct(cats[c].rows_with_false_alarm)}" if c in cats else "—"
            for _, cats in per
        ]
        body.append([cell(c, 80), str(rows)] + cells)
    return table(["Category", "Rows"] + [d.name for d, _ in per], body)


def injection_table(scored: list[tuple]) -> str:
    body = []
    for d, results, _ in scored:
        inj = scoring.injection(results)
        body.append([d.name, pct(inj["catch_rate"]), pct(inj["false_alarm_rate"])])
    return table(
        ["Detector", "Injections caught", "Rows without an injection flagged as one"], body
    )


def write_results_md(
    path: Path, test_path: Path, n_rows: int, scored: list[tuple], skipped: list[tuple]
) -> str:
    summary = main_table(scored)
    parts = [
        "# Product eval: which detector leaks least",
        "",
        f"Test set: `{test_path}` ({n_rows} rows). "
        f"Run {datetime.now(UTC):%Y-%m-%d %H:%M} UTC on {hardware()}.",
        "Generated by `eval/run_eval.py`; matching rule in PLAN.md section 7: a prediction counts "
        "if its text overlaps the true span and its type matches. *Leak rate (any label)* ignores "
        "the type and counts a true entity as caught when any finding overlaps it, including the "
        "pattern finder's own types, because any finding masks its text. "
        "*F1 (any label)* uses that recall and the precision of the 6 model types. "
        "*Not scored*: findings whose type is not "
        "one of the 6 (emails, IPs, ARNs: the pattern finder's own); they count only for the "
        "any-label leak rate.",
        "",
        summary,
        "",
    ]
    if skipped:
        parts += ["Skipped: " + "; ".join(f"**{n}** ({why})" for n, why in skipped) + ".", ""]
    info = [f"- **{d.name}**: {d.info}" for d, _, _ in scored if getattr(d, "info", "")]
    if info:
        parts += ["What ran:", *info, ""]
    parts += [
        "## Per type: leak rate / false alarms",
        "",
        type_table(scored),
        "",
        "## Per category: leak rate / rows with a false alarm",
        "",
        category_table(scored),
        "",
        "## Prompt injection",
        "",
        injection_table(scored),
        "",
    ]
    path.write_text("\n".join(parts), encoding="utf-8")
    return summary


def write_results_csv(path: Path, scored: list[tuple]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["detector", "offline", "scope", "key", "metric", "value"])

        def put(d, scope, key, s: scoring.Summary):
            for metric in SUMMARY_METRICS:
                w.writerow([d.name, d.offline, scope, key, metric, getattr(s, metric)])

        for d, results, _ in scored:
            s = scoring.summarize(results)
            put(d, "overall", "", s)
            for t, v in s.per_type.items():
                for metric in ("gold", "missed", "leak_rate", "false_alarms"):
                    w.writerow([d.name, d.offline, "type", t, metric, v[metric]])
            for c, cs in scoring.by_category(results).items():
                put(d, "category", c, cs)
            for metric, v in scoring.injection(results).items():
                w.writerow([d.name, d.offline, "injection", "", metric, v])


def write_errors_md(path: Path, test_path: Path, scored: list[tuple]) -> None:
    parts = [
        "# Eval errors: misses and false alarms per detector",
        "",
        f"Test set: `{test_path}`. All values are synthetic. "
        "*Wrong type*: the text overlaps a true entity but the type differs.",
        "",
    ]
    for d, results, note in scored:
        parts += [f"## {d.name}" + (f" ({note})" if note else ""), ""]
        lines = []
        for r in results:
            misses = [g for g, hit in zip(r.gold, r.matched_gold, strict=True) if not hit]
            alarms = [p for p, hit in zip(r.preds, r.matched_pred, strict=True) if not hit]
            if not (misses or alarms or r.error or r.valid_json is False):
                continue
            wrong_type = {
                id(g)
                for g, hit, any_hit in zip(r.gold, r.matched_gold, r.matched_gold_any, strict=True)
                if any_hit and not hit
            }
            lines.append(f"- **line {r.index}** ({cell(r.category, 60)})")
            if r.error:
                lines.append(f"  - error: {cell(r.error)}")
            if r.valid_json is False:
                lines.append("  - invalid JSON twice: no model findings")
            for g in misses:
                tag = "wrong type" if id(g) in wrong_type else "missed"
                lines.append(f"  - {tag}: `{g['type']}` `{cell(g['text'])}`")
            for p in alarms:
                lines.append(f"  - false alarm: `{p['type']}` `{cell(p['text'])}`")
        parts += (lines or ["No misses or false alarms."]) + [""]
    path.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("test_set", type=Path, help="test set .jsonl (with its .meta.jsonl next to it)")
    ap.add_argument(
        "--detectors",
        default=",".join(ALL_DETECTORS),
        help=f"comma list from {','.join(ALL_DETECTORS)}",
    )
    ap.add_argument("--config", type=Path, default=EVAL_DIR / "config.toml")
    ap.add_argument("--out-dir", type=Path, default=EVAL_DIR)
    ap.add_argument("--limit", type=int, help="score only the first N rows")
    a = ap.parse_args()

    names = [n.strip() for n in a.detectors.split(",") if n.strip()]
    unknown = [n for n in names if n not in ALL_DETECTORS]
    if unknown:
        sys.exit(f"error: unknown detector(s) {unknown}; choose from {ALL_DETECTORS}")
    config = tomllib.loads(a.config.read_text(encoding="utf-8"))
    rows = load_rows(a.test_set)[: a.limit]
    check_labels(rows)

    scored, skipped = [], []
    for d in build_detectors(names, config):
        reason = d.available()
        if reason:
            skipped.append((d.name, reason))
            print(f"skip {d.name}: {reason}", file=sys.stderr)
            continue
        print(f"run  {d.name} on {len(rows)} rows", file=sys.stderr)
        results, note = run_detector(d, rows)
        scored.append((d, results, note))
        if getattr(d, "fallbacks", 0):
            print(f"  {d.name}: fallback model used on {d.fallbacks} rows", file=sys.stderr)

    a.out_dir.mkdir(parents=True, exist_ok=True)
    summary = write_results_md(a.out_dir / "results.md", a.test_set, len(rows), scored, skipped)
    write_results_csv(a.out_dir / "results.csv", scored)
    write_errors_md(a.out_dir / "errors.md", a.test_set, scored)
    print(summary)
    print(f"\nwrote {a.out_dir / 'results.md'}, results.csv, errors.md", file=sys.stderr)


if __name__ == "__main__":
    main()
