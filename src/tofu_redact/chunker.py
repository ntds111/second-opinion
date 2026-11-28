"""Chunk infrastructure files and command output into model-sized blocks."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    """One contiguous slice of an input document with line metadata."""

    file: str
    start_line: int
    end_line: int
    text: str
    source: str


def infer_source_type(path: str | Path, text: str = "") -> str:
    """Classify the source kind for telemetry and heuristics."""
    name = str(path).lower()
    if name.endswith(".tfstate") or name.endswith(".tfstate.backup"):
        return "tfstate"
    if name.endswith(".tfvars") or name.endswith(".tfvars.json"):
        return "tfvars"
    if name.endswith(".tf") or name.endswith(".hcl"):
        return "hcl"
    if name.endswith(".log") or "ci" in Path(name).name.lower():
        return "ci_log"
    if "notes" in name or name.endswith(".md") or name.endswith(".txt"):
        return "notes"
    if "terraform will perform" in text.lower() or "opentofu will perform" in text.lower():
        return "plan"
    if "apply complete!" in text.lower():
        return "apply"
    return "plan"


def _split_long_line(line: str, max_chars: int) -> list[str]:
    if len(line) <= max_chars:
        return [line]
    return [line[i : i + max_chars] for i in range(0, len(line), max_chars)]


def chunk_text(
    text: str,
    file: str = "<stdin>",
    max_lines: int = 40,
    max_chars: int = 1500,
) -> list[Chunk]:
    """Split text into chunks of at most ~max_lines lines and ~max_chars chars.

    Keeps PEM private-key blocks intact when possible and preserves exact content
    so joining chunk.text values reconstructs the input verbatim.
    """
    if not text:
        return []

    source = infer_source_type(file, text)
    lines = text.splitlines(keepends=True)
    chunks: list[Chunk] = []

    buf: list[str] = []
    buf_chars = 0
    chunk_start_line = 1
    in_pem = False

    def flush(end_line: int) -> None:
        nonlocal buf, buf_chars, chunk_start_line
        if not buf:
            return
        chunks.append(
            Chunk(
                file=file,
                start_line=chunk_start_line,
                end_line=end_line,
                text="".join(buf),
                source=source,
            )
        )
        buf = []
        buf_chars = 0
        chunk_start_line = end_line + 1

    for line_no, raw_line in enumerate(lines, start=1):
        if "-----BEGIN " in raw_line and "PRIVATE KEY-----" in raw_line:
            in_pem = True

        if len(raw_line) > max_chars and not in_pem:
            flush(line_no - 1)
            for piece in _split_long_line(raw_line, max_chars):
                chunks.append(
                    Chunk(
                        file=file,
                        start_line=line_no,
                        end_line=line_no,
                        text=piece,
                        source=source,
                    )
                )
            chunk_start_line = line_no + 1
            continue

        would_exceed = not in_pem and buf and (
            len(buf) >= max_lines or buf_chars + len(raw_line) > max_chars
        )
        if would_exceed:
            flush(line_no - 1)

        buf.append(raw_line)
        buf_chars += len(raw_line)

        if in_pem and "-----END " in raw_line and "PRIVATE KEY-----" in raw_line:
            in_pem = False

    flush(len(lines))
    return chunks


def chunk_file(path: Path, max_lines: int = 40, max_chars: int = 1500) -> list[Chunk]:
    """Read a UTF-8 text file and chunk it."""
    content = path.read_text(encoding="utf-8", errors="replace")
    return chunk_text(content, file=str(path), max_lines=max_lines, max_chars=max_chars)
