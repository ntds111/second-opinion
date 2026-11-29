"""Split a file into model-sized chunks on line boundaries, keeping file and line numbers."""

from __future__ import annotations

from collections.abc import Iterator

from tofu_redact.types import Chunk

MAX_LINES = 40
MAX_CHARS = 1500
LONG_LINE_OVERLAP = 100


def _split_long_line(file: str, line_no: int, offset: int, line: str) -> Iterator[Chunk]:
    """Hard-split a line longer than MAX_CHARS, with overlap so a secret on a cut is still seen."""
    step = MAX_CHARS - LONG_LINE_OVERLAP
    start = 0
    while start < len(line):
        piece = line[start : start + MAX_CHARS]
        yield Chunk(file, line_no, line_no, offset + start, piece)
        if start + MAX_CHARS >= len(line):
            break
        start += step


def chunk_text(file: str, text: str) -> list[Chunk]:
    """Chunks of at most MAX_LINES lines and about MAX_CHARS chars; together they cover `text`."""
    chunks: list[Chunk] = []
    buf: list[str] = []
    buf_start_line = 1
    buf_offset = 0
    offset = 0

    def flush() -> None:
        if buf:
            end_line = buf_start_line + len(buf) - 1
            chunks.append(Chunk(file, buf_start_line, end_line, buf_offset, "".join(buf)))
            buf.clear()

    for line_no, line in enumerate(text.splitlines(keepends=True), start=1):
        if len(line) > MAX_CHARS:
            flush()
            chunks.extend(_split_long_line(file, line_no, offset, line))
        else:
            if buf and (len(buf) >= MAX_LINES or sum(map(len, buf)) + len(line) > MAX_CHARS):
                flush()
            if not buf:
                buf_start_line = line_no
                buf_offset = offset
            buf.append(line)
        offset += len(line)
    flush()
    return chunks
