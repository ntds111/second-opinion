"""The replacer: merge pattern and model findings and replace them consistently across files.

Two passes over all files of one run:
1. find spans (pattern finder per file, Betterleaks per file, model per chunk) and register every
   found value in one placeholder table;
2. per file, replace the found spans plus every other occurrence of a known value ("sweep"),
   only inside data regions (strings, comments, heredocs), then check the result.

Fail closed: a chunk the model step failed on is fully masked, and a file that fails its checks
is withheld (no output) instead of being passed through.
"""

from __future__ import annotations

import json
import logging
import re
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from tofu_redact.chunker import chunk_text
from tofu_redact.regex_rules import find_spans, strip_hidden_json_escapes, strip_hidden_unicode
from tofu_redact.regions import (
    Region,
    SyntaxCheckError,
    clip,
    code_outside,
    hcl_regions,
    json_regions,
    snap,
)
from tofu_redact.types import MODEL_TYPES, Chunk, Span

log = logging.getLogger(__name__)

DetectFn = Callable[[str], list[dict[str, str]]]
# Betterleaks (optional): returns (secret, rule_id) pairs found in a text.
BetterleaksFn = Callable[[str], list[tuple[str, str]]]

SWEEP_MIN_LEN = 6  # shorter values are only replaced where a finder found them
MASK = "[REDACTED]"
_JSON_SUFFIXES = (".tfstate", ".tfstate.backup", ".json")
_HCL_SUFFIXES = (".tf", ".tfvars", ".hcl")
_PATTERN_SOURCES = frozenset({"regex", "tfstate", "betterleaks"})

# Fixed role hints for host pseudonyms. Never derived from the client's own names.
_HOST_ROLES: tuple[tuple[str, frozenset[str]], ...] = (
    ("db", frozenset({"db", "rds", "postgres", "postgresql", "pg", "mysql", "mariadb", "aurora",
                      "mongo", "mongodb", "sql", "database", "redshift", "dynamodb"})),
    ("cache", frozenset({"cache", "redis", "memcached", "elasticache", "valkey"})),
    ("api", frozenset({"api", "gateway", "gw", "backend"})),
    ("web", frozenset({"web", "www", "frontend", "nginx", "cdn"})),
)  # fmt: skip


def host_role(host: str) -> str:
    tokens = set(re.split(r"[^a-z]+", host.lower()))
    for role, words in _HOST_ROLES:
        if tokens & words:
            return role
    return ""


class PlaceholderTable:
    """One placeholder per distinct value for the whole run: [PASSWORD_1], db-host-1, ..."""

    def __init__(self) -> None:
        self._placeholder: dict[str, str] = {}
        self._type: dict[str, str] = {}
        self._counters: Counter[str] = Counter()
        self.mapping: dict[str, str] = {}  # placeholder -> original; in memory only (vault later)

    def register(self, value: str, type_: str) -> str:
        if value in self._placeholder:
            return self._placeholder[value]
        if type_ == "INTERNAL_HOST":
            role = host_role(value)
            self._counters["host:" + role] += 1
            n = self._counters["host:" + role]
            placeholder = f"{role}-host-{n}" if role else f"host-{n}"
        else:
            self._counters[type_] += 1
            placeholder = f"[{type_}_{self._counters[type_]}]"
        self._placeholder[value] = placeholder
        self._type[value] = type_
        self.mapping[placeholder] = value
        return placeholder

    def alias(self, value: str, of: str) -> None:
        """Another spelling of a registered value (its JSON-escaped form): same placeholder."""
        if of in self._placeholder and value not in self._placeholder:
            self._placeholder[value] = self._placeholder[of]
            self._type[value] = self._type[of]

    def type_of(self, value: str) -> str:
        return self._type[value]

    def sweep_values(self) -> list[str]:
        return [v for v in self._placeholder if len(v) >= SWEEP_MIN_LEN]


@dataclass
class FileResult:
    name: str
    fmt: str
    output: str | None  # None = withheld (fail closed)
    counts: Counter[str] = field(default_factory=Counter)  # type -> replaced occurrences
    sources: Counter[str] = field(default_factory=Counter)
    hidden_unicode: int = 0
    chunks: int = 0
    failed_chunks: int = 0
    dropped_entities: int = 0
    warnings: list[str] = field(default_factory=list)
    withheld: str | None = None


@dataclass
class _Work:
    name: str
    fmt: str
    text: str
    regions: list[Region]  # where edits may happen (data, not code)
    spans: list[Span]  # findings, already clipped to regions
    failed: list[tuple[int, int]]  # char ranges of chunks the model step failed on
    result: FileResult


@dataclass
class _Piece:
    start: int
    end: int
    type: str  # a label, or "MASK"
    sources: set[str]


def _stub_detect(chunk: str) -> list[dict[str, str]]:
    return []


def load_detect() -> tuple[DetectFn, str]:
    """tofu_redact.detect.detect if it exists, else a stub that finds nothing.
    Any other import error (a bug in detect.py, a missing dependency) is raised, not hidden."""
    try:
        from tofu_redact.detect import detect
    except ModuleNotFoundError as e:
        if e.name != "tofu_redact.detect":
            raise
        return _stub_detect, "stub (detect.py not present)"
    return detect, "detect.py"


def detect_format(name: str, text: str) -> str:
    lower = name.lower()
    looks_json = lower.endswith(_JSON_SUFFIXES) or text.lstrip()[:1] in ("{", "[")
    if looks_json:
        try:
            json.loads(text)
            return "json"
        except ValueError:
            pass
    if lower.endswith(_HCL_SUFFIXES):
        return "hcl"
    return "text"


def _regions(text: str, fmt: str) -> list[Region]:
    if fmt == "json":
        return json_regions(text)
    if fmt == "hcl":
        return hcl_regions(text)
    return [Region(0, len(text), "text")] if text else []


def _trim(text: str, span: Span) -> Span | None:
    """Drop surrounding whitespace and one matching pair of quotes."""
    s, e = span.start, span.end
    while s < e and text[s].isspace():
        s += 1
    while e > s and text[e - 1].isspace():
        e -= 1
    if e - s >= 2 and text[s] == text[e - 1] and text[s] in "\"'`":
        s, e = s + 1, e - 1
    return Span(s, e, span.type, span.source) if s < e else None


_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*")


def _is_name_only(text: str, start: int, end: int) -> bool:
    """True when the match is a bare key or identifier, not a value to redact.

    Covers `password = ...`, `"password": ...` and `var.password`. A value that happens to be
    a word (e.g. `password = supersecret`) stays: it is not followed by `=`, `:` or preceded by `.`.
    """
    value = text[start:end]
    if not _NAME.fullmatch(value):
        return False
    before = text[start - 1] if start > 0 else ""
    after = text[end] if end < len(text) else ""
    if before == "_" or before.isalnum() or after == "_" or after.isalnum():
        return False  # part of a longer token, e.g. ses_smtp_password_v4
    if before == ".":
        return True
    if before == '"' and after == '"':  # a quoted JSON key: "password":
        j = end + 1
        while j < len(text) and text[j].isspace():
            j += 1
        if j < len(text) and text[j] == ":":
            return True
    j = end
    while j < len(text) and text[j].isspace():
        j += 1
    return j < len(text) and text[j] in ":="


def _model_spans(chunk: Chunk, detect_fn: DetectFn) -> tuple[list[Span], int]:
    """Spans for the model's entities. Re-checks the guard from data/labels.md: an entity must be
    an exact substring of the chunk with one of the 6 types, else it is dropped. Key names and
    identifiers are dropped too: they are syntax, not secrets."""
    result = detect_fn(chunk.text)
    if not isinstance(result, list):
        raise TypeError("detect() must return a list")
    spans: list[Span] = []
    dropped = 0
    for ent in result:
        text = ent.get("text") if isinstance(ent, dict) else None
        type_ = ent.get("type") if isinstance(ent, dict) else None
        if not isinstance(text, str) or not text.strip() or type_ not in MODEL_TYPES:
            dropped += 1
            continue
        idx = chunk.text.find(text)
        if idx < 0:
            dropped += 1
            continue
        while idx >= 0:
            if _is_name_only(chunk.text, idx, idx + len(text)):
                dropped += 1
            else:
                start = chunk.offset + idx
                spans.append(Span(start, start + len(text), str(type_), "model"))
            idx = chunk.text.find(text, idx + len(text))
    return spans, dropped


def _betterleaks_spans(text: str, findings: list[tuple[str, str]]) -> list[Span]:
    spans: list[Span] = []
    for secret, rule in findings:
        if not secret:
            continue
        rule = rule.lower()
        if "private-key" in rule or "private_key" in rule:
            type_ = "PRIVATE_KEY"
        elif "password" in rule:
            type_ = "PASSWORD"
        else:
            type_ = "API_KEY_TOKEN"
        for m in re.finditer(re.escape(secret), text):
            spans.append(Span(m.start(), m.end(), type_, "betterleaks"))
    return spans


def _merge(pieces: list[_Piece]) -> list[_Piece]:
    """Union of overlapping pieces. The longest member decides the type; a mask always wins."""
    merged: list[_Piece] = []
    best_len: list[int] = []
    for p in sorted(pieces, key=lambda p: (p.start, -p.end)):
        if merged and p.start < merged[-1].end:
            cur = merged[-1]
            if p.type == "MASK" or (cur.type != "MASK" and p.end - p.start > best_len[-1]):
                cur.type = p.type
                best_len[-1] = p.end - p.start
            cur.end = max(cur.end, p.end)
            cur.sources |= p.sources
        else:
            merged.append(_Piece(p.start, p.end, p.type, set(p.sources)))
            best_len.append(p.end - p.start)
    return merged


def _source_label(sources: set[str]) -> str:
    if "model" in sources and sources & _PATTERN_SOURCES:
        return "both"
    for s in ("regex", "tfstate", "betterleaks", "model", "sweep"):
        if s in sources:
            return s
    return "mask"


class Redactor:
    """One run. Keeps the placeholder table, so values are consistent across all its files."""

    def __init__(
        self,
        detect_fn: DetectFn | None = None,
        betterleaks_fn: BetterleaksFn | None = None,
    ) -> None:
        self.detect_fn = detect_fn
        self.betterleaks_fn = betterleaks_fn
        self.table = PlaceholderTable()

    @property
    def mapping(self) -> dict[str, str]:
        return self.table.mapping

    # -- pass 1 ---------------------------------------------------------------------------------

    def _analyse(self, name: str, raw: str) -> _Work:
        text, hidden = strip_hidden_unicode(raw)
        fmt = detect_format(name, text)
        if fmt == "json":
            text, n = strip_hidden_json_escapes(text)
            hidden += n
        result = FileResult(name=name, fmt=fmt, output=None, hidden_unicode=hidden)
        spans = find_spans(text)
        if self.betterleaks_fn is not None:
            try:
                spans += _betterleaks_spans(text, self.betterleaks_fn(text))
            except Exception as e:  # optional extra layer: the regex results still stand
                result.warnings.append(f"betterleaks failed ({type(e).__name__})")
        failed: list[tuple[int, int]] = []
        chunks = chunk_text(name, text)
        result.chunks = len(chunks)
        if self.detect_fn is not None:
            for chunk in chunks:
                try:
                    model, dropped = _model_spans(chunk, self.detect_fn)
                except Exception as e:  # fail closed: this chunk gets fully masked
                    log.warning(
                        "model step failed on %s:%d (%s)", name, chunk.start_line, type(e).__name__
                    )
                    failed.append((chunk.offset, chunk.offset + len(chunk.text)))
                    continue
                spans += model
                result.dropped_entities += dropped
        result.failed_chunks = len(failed)
        try:
            regions = _regions(text, fmt)
        except (SyntaxCheckError, ValueError):
            fmt = result.fmt = "text"  # not valid HCL: there is no syntax to keep
            regions = _regions(text, fmt)
        trimmed = [t for sp in spans if (t := _trim(text, sp)) is not None]
        return _Work(
            name, fmt, text, regions, _clip_spans(text, fmt, regions, trimmed), failed, result
        )

    def _register(self, work: _Work) -> None:
        conns = [sp for sp in work.spans if sp.type == "CONNECTION_STRING"]
        for sp in sorted(work.spans, key=lambda s: s.start):
            if sp.type == "EMAIL" and any(c.start <= sp.start and sp.end <= c.end for c in conns):
                continue  # "pass@host" inside a URL's userinfo is not an email address
            value = work.text[sp.start : sp.end]
            self.table.register(value, sp.type)
            if work.fmt == "json" and "\\" in value:
                try:
                    decoded = json.loads(f'"{value}"')
                except ValueError:
                    continue
                if isinstance(decoded, str) and decoded != value:
                    self.table.register(decoded, sp.type)
                    self.table.alias(value, decoded)

    # -- pass 2 ---------------------------------------------------------------------------------

    def _pieces(self, work: _Work, sweep: re.Pattern[str] | None) -> list[_Piece]:
        text, fmt, regions = work.text, work.fmt, work.regions
        spans = list(work.spans)
        if sweep is not None:
            found = [
                Span(m.start(), m.end(), self.table.type_of(m.group()), "sweep")
                for m in sweep.finditer(text)
            ]
            spans += _clip_spans(text, fmt, regions, found)
        pieces = [_Piece(sp.start, sp.end, sp.type, {sp.source}) for sp in spans]
        mask_regions = regions if fmt != "text" else _line_regions(text)
        for fs, fe in work.failed:
            for s, e, region in clip(mask_regions, fs, fe):
                s, e = snap(text, region, s, e, fmt)
                pieces.append(_Piece(s, e, "MASK", {"mask"}))
        return _merge(pieces)

    def _replace(self, work: _Work, pieces: list[_Piece]) -> tuple[str, list[tuple[int, int]]]:
        text = work.text
        parts: list[str] = []
        inserted: list[tuple[int, int]] = []
        pos = out_len = 0
        for p in pieces:
            if p.type == "MASK":
                placeholder = MASK
            else:
                placeholder = self.table.register(text[p.start : p.end], p.type)
                work.result.counts[p.type] += 1
                work.result.sources[_source_label(p.sources)] += 1
            parts.append(text[pos : p.start])
            out_len += p.start - pos
            parts.append(placeholder)
            inserted.append((out_len, out_len + len(placeholder)))
            out_len += len(placeholder)
            pos = p.end
        parts.append(text[pos:])
        return "".join(parts), inserted

    def _check(
        self,
        work: _Work,
        out: str,
        inserted: list[tuple[int, int]],
        sweep: re.Pattern[str] | None,
    ) -> None:
        """Raises SyntaxCheckError if the output doesn't parse like the input or still leaks."""
        out_regions = _regions(out, work.fmt)  # raises on broken JSON/HCL
        changed = code_outside(work.text, work.regions) != code_outside(out, out_regions)
        if work.fmt == "hcl" and changed:
            raise SyntaxCheckError("HCL code outside strings and comments changed")
        if sweep is None:
            return
        for r in out_regions:
            for m in sweep.finditer(out, r.start, r.end):
                if not any(a <= m.start() and m.end() <= b for a, b in inserted):
                    raise SyntaxCheckError("a known value is still in the output")

    def _apply(self, work: _Work, sweep: re.Pattern[str] | None) -> FileResult:
        result = work.result
        if result.withheld:
            return result
        try:
            pieces = self._pieces(work, sweep)
            out, inserted = self._replace(work, pieces)
            self._check(work, out, inserted, sweep)
        except SyntaxCheckError as e:
            return _withhold(result, f"failed check: {e}")
        except Exception as e:  # fail closed on any bug: never pass the file through
            log.exception("redaction failed for %s", work.name)
            return _withhold(result, f"internal error ({type(e).__name__})")
        result.output = out
        return result

    def _safe_analyse(self, name: str, raw: str) -> _Work:
        try:
            return self._analyse(name, raw)
        except Exception as e:  # fail closed on any bug: the file is withheld
            log.exception("analysis failed for %s", name)
            result = _withhold(FileResult(name=name, fmt="text", output=None), "")
            result.withheld = f"internal error ({type(e).__name__})"
            return _Work(name, "text", "", [], [], [], result)

    # -- public ---------------------------------------------------------------------------------

    def redact_files(self, files: Mapping[str, str]) -> list[FileResult]:
        """Redact several files as one run (consistent placeholders across all of them)."""
        works = [self._safe_analyse(name, text) for name, text in files.items()]
        for work in works:
            self._register(work)
        values = self.table.sweep_values()
        sweep = (
            re.compile(
                r"(?<![A-Za-z0-9_])(?:"
                + "|".join(re.escape(v) for v in sorted(values, key=len, reverse=True))
                + r")(?![A-Za-z0-9_])"
            )
            if values
            else None
        )
        return [self._apply(work, sweep) for work in works]

    def redact_text(self, text: str, name: str = "<stdin>") -> FileResult:
        return self.redact_files({name: text})[0]


def _clip_spans(text: str, fmt: str, regions: list[Region], spans: list[Span]) -> list[Span]:
    """Keep only the parts of each span inside data regions, never cutting an escape sequence."""
    out: list[Span] = []
    for sp in spans:
        for s, e, region in clip(regions, sp.start, sp.end):
            s, e = snap(text, region, s, e, fmt)
            out.append(Span(s, e, sp.type, sp.source))
    return out


def _withhold(result: FileResult, reason: str) -> FileResult:
    result.output = None
    result.withheld = reason
    result.counts.clear()
    result.sources.clear()
    return result


def _line_regions(text: str) -> list[Region]:
    regions: list[Region] = []
    pos = 0
    for line in text.splitlines(keepends=True):
        content = line.rstrip("\r\n")
        if content:
            regions.append(Region(pos, pos + len(content), "text"))
        pos += len(line)
    return regions
