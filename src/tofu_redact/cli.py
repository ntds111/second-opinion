"""`tofu-redact` command line.

    tofu-redact scan <dir>     redacted copy in <dir>.redacted/, summary on stderr
    tofu-redact < in > out     stdin to stdout (e.g. `tofu plan -no-color | tofu-redact`)
    tofu-redact reveal <ph>    verify a Vonage code, then show one original value
    tofu-redact stats          query local ClickHouse counts and reveal attempts

The summary never contains original values. Exit codes: 0 ok, 1 fatal error (nothing written),
2 done, but something failed closed (a file withheld or a chunk masked) or a warning.
"""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import stat
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO

from tofu_redact import betterleaks, stats, vault
from tofu_redact.redact import FileResult, Redactor, load_detect

MARKER = ".tofu-redact-output"
MAX_BYTES = 20 * 1024 * 1024
SKIP_DIRS = frozenset({".git"})

log = logging.getLogger(__name__)

EXIT_OK, EXIT_FATAL, EXIT_PARTIAL = 0, 1, 2


@dataclass
class Collected:
    files: dict[str, str] = field(default_factory=dict)
    withheld: list[tuple[str, str]] = field(default_factory=list)  # not copied: fail closed
    skipped: list[tuple[str, str]] = field(default_factory=list)  # not copied by design


def _read_text(path: Path) -> tuple[str | None, str]:
    """Read a regular file without following symlinks. Returns (text, reason if not text)."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as e:
        return None, f"cannot open ({e.strerror})"
    with os.fdopen(fd, "rb") as fh:
        st = os.fstat(fh.fileno())
        if not stat.S_ISREG(st.st_mode):
            return None, "not a regular file"
        if st.st_size > MAX_BYTES:
            return None, "too large"
        data = fh.read(MAX_BYTES + 1)
    if b"\x00" in data[:8192]:
        return None, "binary"
    try:
        return data.decode("utf-8"), ""
    except UnicodeDecodeError:
        return None, "not UTF-8 text"


def collect(src: Path) -> Collected:
    """All files under src as text. Never follows symlinks; skips .git/."""
    found = Collected()
    for root, dirs, files in os.walk(src, followlinks=False):
        here = Path(root)
        keep: list[str] = []
        for d in sorted(dirs):
            rel = (here / d).relative_to(src).as_posix()
            if d in SKIP_DIRS:
                found.skipped.append((rel + "/", "git metadata"))
            elif (here / d).is_symlink():
                found.skipped.append((rel, "symlink, not followed"))
            else:
                keep.append(d)
        dirs[:] = keep
        for f in sorted(files):
            path = here / f
            rel = path.relative_to(src).as_posix()
            if path.is_symlink():
                found.skipped.append((rel, "symlink, not followed"))
                continue
            text, reason = _read_text(path)
            if text is None:
                found.withheld.append((rel, reason))
            else:
                found.files[rel] = text
    return found


def _write_tree(tmp: Path, results: list[FileResult]) -> None:
    for r in results:
        if r.output is None:
            continue
        dest = tmp / r.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "x", encoding="utf-8", newline="") as fh:
            fh.write(r.output)
    (tmp / MARKER).write_text("Redacted copy made by tofu-redact. Safe to delete.\n")


def _publish(tmp: Path, out: Path) -> None:
    """Move the finished tree into place. An old output (checked by the caller) is replaced."""
    if out.exists():
        old = Path(tempfile.mkdtemp(prefix=f".{out.name}.old-", dir=out.parent))
        os.rename(out, old / "x")
        os.rename(tmp, out)
        shutil.rmtree(old)
    else:
        os.rename(tmp, out)


def _fmt_counts(counts: Counter[str]) -> str:
    return " ".join(f"{label}×{n}" for label, n in sorted(counts.items()))


def print_summary(
    results: list[FileResult],
    collected: Collected | None,
    status: dict[str, str],
    stream: TextIO,
) -> None:
    """Findings per file and label. Never prints an original value."""
    total: Counter[str] = Counter()
    sources: Counter[str] = Counter()
    for r in results:
        total.update(r.counts)
        sources.update(r.sources)
    chunks = sum(r.chunks for r in results)
    print(
        f"tofu-redact: {len(results)} file(s), {chunks} chunk(s); "
        + "; ".join(f"{k}: {v}" for k, v in status.items()),
        file=stream,
    )
    width = max((len(r.name) for r in results), default=0)
    for r in results:
        if r.withheld:
            print(f"  {r.name:<{width}}  WITHHELD ({r.withheld})", file=stream)
            continue
        notes = []
        if r.hidden_unicode:
            notes.append(f"hidden unicode stripped ×{r.hidden_unicode}")
        if r.failed_chunks:
            notes.append(f"model failed on {r.failed_chunks} chunk(s): masked")
        if r.dropped_entities:
            notes.append(f"{r.dropped_entities} model entity(ies) dropped by the guard")
        notes += r.warnings
        line = _fmt_counts(r.counts) or "nothing found"
        extra = f"  [{'; '.join(notes)}]" if notes else ""
        print(f"  {r.name:<{width}}  {line}{extra}", file=stream)
    if collected:
        for rel, reason in collected.withheld:
            print(f"  {rel:<{width}}  WITHHELD ({reason})", file=stream)
        for rel, reason in collected.skipped:
            print(f"  {rel:<{width}}  skipped ({reason})", file=stream)
    print(
        f"  total: {_fmt_counts(total) or 'nothing found'}"
        + (f"  (by {_fmt_counts(sources)})" if sources else ""),
        file=stream,
    )


def _partial(results: list[FileResult], collected: Collected | None) -> bool:
    if collected and collected.withheld:
        return True
    return any(r.withheld or r.failed_chunks or r.warnings for r in results)


def _record(results: list[FileResult], model_sha: str) -> None:
    """Stats are best-effort: a missing chDB never blocks redaction."""
    try:
        stats.record_scan(results, model_sha=model_sha)
    except stats.StatsUnavailable as e:
        log.debug("stats not recorded: %s", e)


def _save_vault(mapping: dict[str, str]) -> None:
    """The encrypted mapping is best-effort: a missing key must not break redaction."""
    try:
        vault.save_mapping(mapping)
    except vault.VaultError as e:
        log.debug("vault not written: %s", e)


def cmd_scan(
    src_arg: str, redactor: Redactor, status: dict[str, str], force: bool, model_sha: str = "none"
) -> int:
    src = Path(src_arg).resolve()
    if not src.is_dir():
        print(f"tofu-redact: not a directory: {src_arg}", file=sys.stderr)
        return EXIT_FATAL
    if src.parent == src:
        print("tofu-redact: refusing to scan the filesystem root", file=sys.stderr)
        return EXIT_FATAL
    out = src.with_name(src.name + ".redacted")
    if out.exists() or out.is_symlink():
        if not force:
            print(f"tofu-redact: {out} exists; use --force to replace it", file=sys.stderr)
            return EXIT_FATAL
        if out.is_symlink() or not (out / MARKER).is_file():
            print(
                f"tofu-redact: {out} was not made by tofu-redact; not replacing it", file=sys.stderr
            )
            return EXIT_FATAL
    collected = collect(src)
    results = redactor.redact_files(collected.files)
    _record(results, model_sha)
    _save_vault(redactor.mapping)
    tmp = Path(tempfile.mkdtemp(prefix=f".{src.name}.redacting-", dir=src.parent))
    try:
        _write_tree(tmp, results)
        _publish(tmp, out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    print_summary(results, collected, status, sys.stderr)
    print(f"  redacted copy: {out}", file=sys.stderr)
    return EXIT_PARTIAL if _partial(results, collected) else EXIT_OK


def cmd_stdin(redactor: Redactor, status: dict[str, str], model_sha: str = "none") -> int:
    data = sys.stdin.buffer.read()
    if b"\x00" in data[:8192]:
        print("tofu-redact: input looks binary; nothing written", file=sys.stderr)
        return EXIT_FATAL
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        print("tofu-redact: input is not UTF-8 text; nothing written", file=sys.stderr)
        return EXIT_FATAL
    result = redactor.redact_text(text)
    _record([result], model_sha)
    _save_vault(redactor.mapping)
    if result.output is not None:
        sys.stdout.buffer.write(result.output.encode("utf-8"))
        sys.stdout.flush()
    print_summary([result], None, status, sys.stderr)
    return EXIT_PARTIAL if _partial([result], None) else EXIT_OK


def cmd_stats(run_id: str | None) -> int:
    """Query the local ClickHouse; no model, no network, no original values."""
    try:
        summary = stats.query_stats(run_id)
    except stats.StatsUnavailable as e:
        print(f"tofu-redact: {e}", file=sys.stderr)
        return EXIT_FATAL
    print(stats.format_summary(summary))
    return EXIT_OK


def _log_reveal(placeholder: str, label: str, result: str) -> None:
    """Auditing is best-effort: a missing ClickHouse must not block a verified reveal."""
    try:
        stats.log_reveal(placeholder, label, result)
    except stats.StatsUnavailable as e:
        log.debug("reveal not audited: %s", e)


def cmd_reveal(placeholder: str) -> int:
    """One value, only after a Vonage Verify code; every attempt is audited."""
    try:
        value = vault.reveal(placeholder, logger=_log_reveal)
    except vault.VaultNotFound as e:
        print(f"tofu-redact: {e}", file=sys.stderr)
        return EXIT_FATAL
    except (vault.VaultLocked, vault.VaultDenied) as e:
        print(f"tofu-redact: {e}", file=sys.stderr)
        return EXIT_PARTIAL
    print(value)
    return EXIT_OK


def _common_flags(parser: argparse.ArgumentParser, default: object) -> None:
    parser.add_argument(
        "--no-model",
        action="store_true",
        default=default,
        help="pattern finder only, no model step",
    )
    parser.add_argument(
        "--no-betterleaks", action="store_true", default=default, help="don't run Betterleaks"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tofu-redact",
        description="Offline redaction of secrets, internal hosts, names and prompt injections. "
        "Without a command: read stdin, write the redacted text to stdout.",
    )
    _common_flags(parser, False)
    sub = parser.add_subparsers(dest="command")
    scan = sub.add_parser("scan", help="write a redacted copy of a directory")
    # SUPPRESS: a flag given before `scan` is not reset by the subcommand's default.
    _common_flags(scan, argparse.SUPPRESS)
    scan.add_argument("dir", help="folder to scan; the copy goes to <dir>.redacted/")
    scan.add_argument("--force", action="store_true", help="replace an earlier <dir>.redacted/")
    stats_p = sub.add_parser("stats", help="query local redaction stats and reveal attempts")
    stats_p.add_argument("--run-id", help="only this run id (default: all runs)")
    reveal_p = sub.add_parser("reveal", help="show one original value after a Vonage code")
    reveal_p.add_argument("placeholder", help="placeholder printed in the redacted output")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="tofu-redact: %(message)s", stream=sys.stderr)
    if args.command == "stats":
        return cmd_stats(args.run_id)
    if args.command == "reveal":
        return cmd_reveal(args.placeholder)
    if args.no_model:
        detect_fn, model_status = None, "off (--no-model)"
    else:
        try:
            detect_fn, model_status = load_detect()
        except ImportError as e:
            print(f"tofu-redact: cannot load the model step ({e}); try --no-model", file=sys.stderr)
            return EXIT_FATAL
    bl_fn, bl_status = betterleaks.load(enabled=not args.no_betterleaks)
    status = {"model": model_status, "betterleaks": bl_status}
    redactor = Redactor(detect_fn, bl_fn)
    model_sha = "none" if args.no_model else "local"
    if args.command == "scan":
        return cmd_scan(args.dir, redactor, status, args.force, model_sha)
    return cmd_stdin(redactor, status, model_sha)


if __name__ == "__main__":
    sys.exit(main())
