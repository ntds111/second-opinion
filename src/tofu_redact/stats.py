"""Local ClickHouse (chDB) stats and reveal audit trail.

Schema: PLAN.md section 9. chDB is imported lazily, so the rest of `tofu-redact` works without it.
Nothing here stores an original secret value: only labels, counts, file names and metadata.

One row is written per redacted occurrence, because the schema has no `count` column; `stats`
count()s the rows. The detector column is derived from the run's source counts (regex/model/both).
"""

from __future__ import annotations

import csv
import io
import logging
import os
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tofu_redact.redact import FileResult

log = logging.getLogger(__name__)

STATS_DIR_ENV = "TOFU_STATS_DIR"
DEFAULT_STATS_DIR = Path.home() / ".local" / "share" / "tofu-redact" / "chdb"
REVEAL_RESULTS = frozenset({"granted", "denied", "locked_offline"})

_DDL = (
    "CREATE DATABASE IF NOT EXISTS tofu",
    """CREATE TABLE IF NOT EXISTS tofu.redaction_events (
         run_id String, ts DateTime64(3), source LowCardinality(String), file String,
         label LowCardinality(String), detector LowCardinality(String),
         chunk_ms UInt32, model_sha String
       ) ENGINE = MergeTree ORDER BY (ts, run_id)""",
    """CREATE TABLE IF NOT EXISTS tofu.reveal_events (
         run_id String, ts DateTime64(3), placeholder String,
         label LowCardinality(String), result LowCardinality(String)
       ) ENGINE = MergeTree ORDER BY (ts, run_id)""",
)


class StatsUnavailable(RuntimeError):
    """chDB is not installed, so stats cannot be written or queried."""


@dataclass(frozen=True)
class StatsSummary:
    redactions: list[tuple[str, str, int]]  # label, detector, count
    reveals: list[tuple[str, int]]  # result, count


def stats_dir() -> Path:
    """Directory of the embedded database, overridable with TOFU_STATS_DIR."""
    return Path(os.environ.get(STATS_DIR_ENV, str(DEFAULT_STATS_DIR))).expanduser()


def _session() -> Any:
    try:
        from chdb import session as chdb_session
    except ImportError as e:
        raise StatsUnavailable("chDB is not installed; add chdb==4.4.0 to enable stats") from e
    path = stats_dir()
    path.mkdir(parents=True, exist_ok=True)
    return chdb_session.Session(str(path))


def _lit(value: object) -> str:
    """SQL literal. Strings are escaped; file names and labels are untrusted input."""
    if isinstance(value, int):
        return str(value)
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


def _ts(now: datetime | None) -> str:
    dt = now or datetime.now(UTC)
    return dt.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def _init(session: Any) -> None:
    for statement in _DDL:
        session.query(statement)


def _insert(session: Any, table: str, columns: tuple[str, ...], rows: list[tuple]) -> None:
    if not rows:
        return
    values = ",".join("(" + ",".join(_lit(v) for v in row) + ")" for row in rows)
    session.query(f"INSERT INTO {table} ({','.join(columns)}) VALUES {values}")


def _source_for(name: str) -> str:
    """Map a file name to the PLAN section 9 `source` categories."""
    lower = name.lower()
    if lower.endswith(".tfstate"):
        return "tfstate"
    if lower.endswith((".tfvars", ".tfvars.json")):
        return "tfvars"
    if "plan" in Path(lower).stem:
        return "plan"
    if "apply" in Path(lower).stem:
        return "apply"
    if lower.endswith((".tf", ".hcl")):
        return "hcl"
    if lower.endswith(".log"):
        return "ci_log"
    if lower.endswith((".md", ".txt")) or "ticket" in lower or "note" in lower:
        return "notes"
    return "apply"  # remaining generated output, e.g. an apply log


def _detector(sources: Mapping[str, int]) -> str:
    """One detector per file, from the run's replacement counts (the schema is per-event)."""
    keys = set(sources)
    if "both" in keys or {"regex", "model"} <= keys:
        return "both"
    return "model" if "model" in keys else "regex"


def record_scan(
    results: list[FileResult],
    *,
    run_id: str | None = None,
    model_sha: str = "none",
    now: datetime | None = None,
    session: Any = None,
) -> str:
    """Write one redaction event per occurrence. Never writes an original value."""
    rid = run_id or uuid.uuid4().hex[:12]
    ts = _ts(now)
    own = session is None
    sess = session or _session()
    try:
        _init(sess)
        rows = []
        for r in results:
            if r.output is None:  # withheld files have no findings left after fail-closed clearing
                continue
            detector = _detector(r.sources)
            for label, n in sorted(r.counts.items()):
                for _ in range(n):
                    rows.append(
                        (rid, ts, _source_for(r.name), r.name, label, detector, 0, model_sha)
                    )
        _insert(
            sess,
            "tofu.redaction_events",
            ("run_id", "ts", "source", "file", "label", "detector", "chunk_ms", "model_sha"),
            rows,
        )
    finally:
        if own:
            sess.close()
    return rid


def log_reveal(
    placeholder: str,
    label: str,
    result: str,
    *,
    run_id: str | None = None,
    now: datetime | None = None,
    session: Any = None,
) -> None:
    """Audit a `tofu-redact reveal` attempt. Pass the placeholder, never the original value."""
    if result not in REVEAL_RESULTS:
        raise ValueError(f"unknown reveal result: {result!r}")
    rid = run_id or uuid.uuid4().hex[:12]
    own = session is None
    sess = session or _session()
    try:
        _init(sess)
        _insert(
            sess,
            "tofu.reveal_events",
            ("run_id", "ts", "placeholder", "label", "result"),
            [(rid, _ts(now), placeholder, label, result)],
        )
    finally:
        if own:
            sess.close()


def _rows(session: Any, sql: str) -> list[list[str]]:
    out = session.query(sql, "CSV").bytes().decode("utf-8")
    return [row for row in csv.reader(io.StringIO(out)) if row]


def query_stats(run_id: str | None = None, *, session: Any = None) -> StatsSummary:
    """Leaks by label and detector across runs, plus reveal attempts by result."""
    own = session is None
    sess = session or _session()
    try:
        _init(sess)
        where = f"WHERE run_id = {_lit(run_id)}" if run_id else ""
        redactions = [
            (row[0], row[1], int(row[2]))
            for row in _rows(
                sess,
                "SELECT label, detector, count() FROM tofu.redaction_events "
                + where
                + " GROUP BY label, detector ORDER BY count() DESC, label, detector",
            )
        ]
        reveals = [
            (row[0], int(row[1]))
            for row in _rows(
                sess,
                "SELECT result, count() FROM tofu.reveal_events "
                + where
                + " GROUP BY result ORDER BY count() DESC, result",
            )
        ]
        return StatsSummary(redactions, reveals)
    finally:
        if own:
            sess.close()


def format_summary(summary: StatsSummary) -> str:
    """Stable, value-free text for `tofu-redact stats`."""
    lines = ["tofu-redact stats: redacted findings by label and detector"]
    lines += [f"  {label} / {detector}: {n}" for label, detector, n in summary.redactions]
    if not summary.redactions:
        lines.append("  (none)")
    lines.append("reveal attempts")
    lines += [f"  {result}: {n}" for result, n in summary.reveals]
    if not summary.reveals:
        lines.append("  (none)")
    return "\n".join(lines)
