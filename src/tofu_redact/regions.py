"""Where a redaction may edit a file without breaking its syntax.

A *region* is a character range [start, end) holding data, not code: the content of a string
literal, a comment, or a heredoc body. Placeholders only ever replace text inside regions, so
the code outside them (and therefore the parse) stays byte-identical.
"""

from __future__ import annotations

import json
import re
from bisect import bisect_right
from dataclasses import dataclass


class SyntaxCheckError(ValueError):
    """The text is not valid HCL/JSON as far as our lexer can tell."""


@dataclass(frozen=True)
class Region:
    start: int
    end: int
    kind: str  # "string" | "comment" | "heredoc" | "text"


JSON_STRING = re.compile(r'"(?:[^"\\\n]|\\.)*"')
_HEREDOC = re.compile(r"<<(-?)([A-Za-z_][\w-]*)[ \t]*\r?\n")


def json_regions(text: str) -> list[Region]:
    """String literal contents of a valid JSON document, except object keys.

    Keys are syntax, not data: redacting them would rename fields (e.g. `password` inside
    `ses_smtp_password_v4`), so they stay in the part of the file we never edit.
    """
    json.loads(text)  # raises ValueError if not JSON
    matches = [m for m in JSON_STRING.finditer(text) if m.end() - m.start() > 2]
    regions: list[Region] = []
    for m in matches:
        after = m.end()
        while after < len(text) and text[after].isspace():
            after += 1
        if after < len(text) and text[after] == ":":  # a key, followed by its value
            continue
        regions.append(Region(m.start() + 1, m.end() - 1, "string"))
    return regions


# --- HCL ------------------------------------------------------------------------------------------


def hcl_regions(text: str) -> list[Region]:
    """String contents (minus ${...} / %{...} templates), comments and heredoc bodies of HCL."""
    regions: list[Region] = []
    _scan_code(text, 0, regions, in_template=False)
    regions.sort(key=lambda r: r.start)
    return regions


def _add(regions: list[Region], start: int, end: int, kind: str) -> None:
    if end > start:
        regions.append(Region(start, end, kind))


def _scan_code(text: str, i: int, regions: list[Region], *, in_template: bool) -> int:
    """Scan code from i. In a template, stop after the matching '}' and return its index + 1."""
    depth = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == "#" or text.startswith("//", i):
            start = i + (1 if c == "#" else 2)
            end = text.find("\n", start)
            end = n if end < 0 else end
            _add(regions, start, end, "comment")
            i = end
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end < 0:
                raise SyntaxCheckError("unterminated /* comment")
            _add(regions, i + 2, end, "comment")
            i = end + 2
        elif c == '"':
            i = _scan_string(text, i + 1, regions)
        elif c == "<" and (m := _HEREDOC.match(text, i)):
            i = _scan_heredoc(text, m, regions)
        else:
            if in_template and c == "{":
                depth += 1
            elif in_template and c == "}":
                if depth == 0:
                    return i + 1
                depth -= 1
            i += 1
    if in_template:
        raise SyntaxCheckError("unterminated template")
    return i


def _scan_template_text(text: str, i: int, end: int, regions: list[Region], kind: str) -> int:
    """Template text (string or heredoc body) from i up to `end` or the closing quote."""
    start = i
    while i < end:
        c = text[i]
        if kind == "string" and c == "\\":
            i += 2
        elif kind == "string" and c == '"':
            _add(regions, start, i, kind)
            return i + 1
        elif kind == "string" and c == "\n":
            raise SyntaxCheckError("newline in string")
        elif c in "$%" and text.startswith(c + c + "{", i):
            i += 3  # $${ and %%{ are literal text
        elif c in "$%" and text.startswith("{", i + 1):
            _add(regions, start, i, kind)
            i = _scan_code(text, i + 2, regions, in_template=True)
            if i > end:
                raise SyntaxCheckError("template runs past the end of its text")
            start = i
        else:
            i += 1
    if kind == "string":
        raise SyntaxCheckError("unterminated string")
    _add(regions, start, end, kind)
    return end


def _scan_string(text: str, i: int, regions: list[Region]) -> int:
    return _scan_template_text(text, i, len(text), regions, "string")


def _scan_heredoc(text: str, m: re.Match[str], regions: list[Region]) -> int:
    marker = m.group(2)
    body_start = pos = m.end()
    while pos <= len(text):
        nl = text.find("\n", pos)
        line_end = len(text) if nl < 0 else nl
        if text[pos:line_end].strip() == marker:
            _scan_template_text(text, body_start, pos, regions, "heredoc")
            return line_end
        if nl < 0:
            break
        pos = nl + 1
    raise SyntaxCheckError("unterminated heredoc")


# --- helpers used by the redactor -----------------------------------------------------------------


def code_outside(text: str, regions: list[Region]) -> str:
    """Everything that is not in a region: the part of the file that must never change."""
    parts: list[str] = []
    pos = 0
    for r in regions:
        parts.append(text[pos : r.start])
        pos = r.end
    parts.append(text[pos:])
    return "\x00".join(parts)


def clip(regions: list[Region], start: int, end: int) -> list[tuple[int, int, Region]]:
    """The parts of [start, end) that lie inside regions (regions are sorted and disjoint)."""
    starts = [r.start for r in regions]
    k = max(bisect_right(starts, start) - 1, 0)
    out: list[tuple[int, int, Region]] = []
    for r in regions[k:]:
        if r.start >= end:
            break
        s, e = max(start, r.start), min(end, r.end)
        if s < e:
            out.append((s, e, r))
    return out


def _escape_len(text: str, i: int, fmt: str) -> int:
    nxt = text[i + 1 : i + 2]
    if nxt == "u":
        return 6
    if nxt == "U" and fmt == "hcl":
        return 10
    return 2


def snap(text: str, region: Region, start: int, end: int, fmt: str) -> tuple[int, int]:
    """Widen [start, end) so it never cuts an escape sequence (\\n, \\", \\u0041) in a string."""
    if region.kind != "string" or "\\" not in text[region.start : region.end]:
        return start, end
    i = region.start
    new_start = start
    while i < region.end:
        step = _escape_len(text, i, fmt) if text[i] == "\\" else 1
        nxt = min(i + step, region.end)
        if i <= start < nxt:
            new_start = i
        if i < end <= nxt:
            return new_start, nxt
        i = nxt
    return new_start, end
