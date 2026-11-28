"""CLI entry point for tofu-redact (`scan <dir>` and stdin-to-stdout pipe)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tofu_redact.chunker import chunk_text
from tofu_redact.redact import RedactionSession, redact_text
from tofu_redact.regex_rules import Span, find_regex_spans

_SKIP_DIRS = {".git", ".terraform", ".venv", "venv", "__pycache__", "node_modules"}
_TEXT_EXTENSIONS = {
    ".tf",
    ".tfvars",
    ".tfstate",
    ".hcl",
    ".json",
    ".yaml",
    ".yml",
    ".log",
    ".txt",
    ".md",
    ".sh",
    ".env",
}


def _call_model_detect(chunk: str, use_model: bool) -> list[Span]:
    """Call tofu_redact.detect.detect(chunk) if available, otherwise return []."""
    if not use_model:
        return []
    try:
        from tofu_redact.detect import detect  # type: ignore[import-not-found]
    except ImportError:
        return []

    try:
        raw = detect(chunk)
    except Exception as exc:
        print(f"tofu-redact: detect() failed, falling back to regex only: {exc}", file=sys.stderr)
        return []

    spans: list[Span] = []
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                t = item.get("text")
                lbl = item.get("type")
                if isinstance(t, str) and isinstance(lbl, str) and t and t in chunk:
                    spans.append(Span(text=t, type=lbl, detector="model"))
    return spans


def redact_document(
    text: str,
    file: str = "<stdin>",
    session: RedactionSession | None = None,
    use_model: bool = True,
    use_betterleaks: bool = True,
) -> str:
    """Run full-document regex (.tfstate/PEM) + per-chunk model detection and redact."""
    sess = session if session is not None else RedactionSession()
    try:
        doc_regex_spans = find_regex_spans(text, use_betterleaks=use_betterleaks)
        model_spans: list[Span] = []
        if use_model:
            for chunk in chunk_text(text, file=file):
                model_spans.extend(_call_model_detect(chunk.text, use_model=True))

        return redact_text(
            text,
            model_spans=model_spans,
            regex_spans=doc_regex_spans,
            session=sess,
            file=file,
            use_betterleaks=use_betterleaks,
        )
    except Exception:
        return "[REDACTION_ERROR_MASKED]\n"


def _should_scan_file(path: Path) -> bool:
    if not path.is_file():
        return False
    if path.suffix.lower() in _TEXT_EXTENSIONS:
        return True
    name = path.name.lower()
    return name.endswith(".tfstate.backup") or name.endswith(".tfvars.json") or name == "ci.log"


def scan_directory(
    src_dir: Path,
    out_dir: Path | None = None,
    use_model: bool = True,
    use_betterleaks: bool = True,
) -> tuple[Path, RedactionSession]:
    """Scan a directory offline and write a redacted copy without modifying source files."""
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Directory not found: {src_dir}")

    target_dir = out_dir if out_dir is not None else src_dir.parent / f"{src_dir.name}.redacted"
    target_dir.mkdir(parents=True, exist_ok=True)

    session = RedactionSession()
    for path in sorted(src_dir.rglob("*")):
        rel = path.relative_to(src_dir)
        if any(part in _SKIP_DIRS for part in rel.parts):
            continue
        if not path.is_file():
            continue

        dest = target_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if _should_scan_file(path):
            raw = path.read_text(encoding="utf-8", errors="replace")
            redacted = redact_document(
                raw,
                file=str(rel),
                session=session,
                use_model=use_model,
                use_betterleaks=use_betterleaks,
            )
            dest.write_text(redacted, encoding="utf-8")
        else:
            dest.write_bytes(path.read_bytes())

    return target_dir, session


def _print_summary(session: RedactionSession, target_dir: Path | None = None) -> None:
    """Print findings summary to stderr (counts and types only, NEVER original values)."""
    total = sum(sum(c.values()) for c in session.findings_by_file.values())
    header = f"tofu-redact: {total} findings redacted"
    if target_dir is not None:
        header += f" -> {target_dir}"
    print(header, file=sys.stderr)
    for fname, counts in sorted(session.findings_by_file.items()):
        breakdown = ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
        print(f"  {fname}: {breakdown}", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tofu-redact",
        description="Offline redaction for OpenTofu/Terraform code, state, and plan output.",
    )
    parser.add_argument(
        "--no-model",
        action="store_true",
        help="Run pattern finder only (regex + .tfstate + hidden Unicode), skipping local SLM.",
    )
    parser.add_argument(
        "--no-betterleaks",
        action="store_true",
        help="Skip invoking external betterleaks binary even if installed.",
    )

    sub = parser.add_subparsers(dest="command")
    scan_p = sub.add_parser("scan", help="Scan a directory and write a redacted copy.")
    scan_p.add_argument("directory", type=Path, help="Input directory (e.g. ./engagement).")
    scan_p.add_argument(
        "-o",
        "--out",
        type=Path,
        default=None,
        help="Output directory (default: <dir>.redacted).",
    )
    scan_p.add_argument("--no-model", action="store_true", help="Regex-only mode.")
    scan_p.add_argument("--no-betterleaks", action="store_true", help="Skip external betterleaks.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    use_model = not args.no_model
    use_betterleaks = not args.no_betterleaks

    if args.command == "scan":
        try:
            target, session = scan_directory(
                args.directory,
                out_dir=args.out,
                use_model=use_model,
                use_betterleaks=use_betterleaks,
            )
        except Exception as exc:
            print(f"tofu-redact: scan failed: {exc}", file=sys.stderr)
            return 1
        _print_summary(session, target_dir=target)
        return 0

    # Default stdin -> stdout mode (e.g. `tofu plan -no-color | tofu-redact`)
    raw = sys.stdin.read()
    session = RedactionSession()
    out = redact_document(
        raw,
        file="<stdin>",
        session=session,
        use_model=use_model,
        use_betterleaks=use_betterleaks,
    )
    sys.stdout.write(out)
    _print_summary(session)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
