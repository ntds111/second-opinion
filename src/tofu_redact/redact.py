"""Merge regex + model detections and perform consistent, fail-closed redaction."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field

from tofu_redact.regex_rules import HIDDEN_UNICODE_RE, Span, find_regex_spans


@dataclass(frozen=True)
class MatchedSpan:
    """A concrete non-overlapping character span [start, end) in a chunk/text."""

    start: int
    end: int
    text: str
    type: str
    detector: str  # regex | betterleaks | model | both


@dataclass
class RedactionSession:
    """Maintains consistent placeholders and counts across files in one run."""

    value_to_placeholder: dict[str, str] = field(default_factory=dict)
    type_counters: Counter[str] = field(default_factory=Counter)
    host_role_counters: Counter[str] = field(default_factory=Counter)
    findings_by_file: dict[str, Counter[str]] = field(default_factory=dict)
    findings_by_detector: Counter[str] = field(default_factory=Counter)
    hidden_unicode_stripped: int = 0

    @staticmethod
    def _infer_host_role(host: str) -> str:
        low = host.lower()
        db_tokens = ("pg", "postgres", "mysql", "mariadb", "rds", "sql", "mongo", "db")
        if any(tok in low for tok in db_tokens):
            return "db"
        if any(tok in low for tok in ("redis", "cache", "memcache", "elasticache")):
            return "cache"
        if "api" in low or "graphql" in low or "gateway" in low:
            return "api"
        if "web" in low or "frontend" in low or "ingress" in low:
            return "web"
        return "internal"

    def placeholder_for(self, text: str, entity_type: str) -> str:
        if entity_type == "HIDDEN_UNICODE":
            return ""
        if text in self.value_to_placeholder:
            return self.value_to_placeholder[text]

        if entity_type == "INTERNAL_HOST":
            role = self._infer_host_role(text)
            self.host_role_counters[role] += 1
            placeholder = f"{role}-host-{self.host_role_counters[role]}"
        else:
            self.type_counters[entity_type] += 1
            placeholder = f"[{entity_type}_{self.type_counters[entity_type]}]"

        self.value_to_placeholder[text] = placeholder
        return placeholder

    def record(self, file: str, match: MatchedSpan) -> None:
        if match.type == "HIDDEN_UNICODE":
            self.hidden_unicode_stripped += 1
        elif match.type == "PROMPT_INJECTION" and HIDDEN_UNICODE_RE.search(match.text):
            self.hidden_unicode_stripped += len(HIDDEN_UNICODE_RE.findall(match.text))
        self.findings_by_file.setdefault(file, Counter())[match.type] += 1
        self.findings_by_detector[match.detector] += 1


def _find_all_occurrences(haystack: str, needle: str) -> list[tuple[int, int]]:
    if not needle:
        return []
    spans: list[tuple[int, int]] = []
    start = 0
    while True:
        idx = haystack.find(needle, start)
        if idx == -1:
            break
        spans.append((idx, idx + len(needle)))
        start = idx + len(needle)
    return spans


def merge_spans(
    text: str,
    regex_spans: list[Span],
    model_spans: list[Span],
) -> list[MatchedSpan]:
    """Locate spans in text and merge regex + model findings.

    Hard rule: the model can only add findings, never remove regex findings.
    If both find the exact same interval, mark detector='both'.
    If a model span strictly encloses a regex span (e.g. full CONNECTION_STRING
    around an IP_ADDRESS), keep the enclosing span so every regex character
    remains masked.
    """
    regex_intervals: list[MatchedSpan] = []
    for sp in regex_spans:
        for s, e in _find_all_occurrences(text, sp.text):
            regex_intervals.append(
                MatchedSpan(start=s, end=e, text=sp.text, type=sp.type, detector=sp.detector)
            )

    # Sort regex intervals by start asc, longest first; resolve regex-vs-regex overlaps greedily.
    regex_intervals.sort(key=lambda m: (m.start, -(m.end - m.start)))
    chosen: list[MatchedSpan] = []
    for cand in regex_intervals:
        if any(not (cand.end <= c.start or cand.start >= c.end) for c in chosen):
            continue
        chosen.append(cand)

    model_intervals: list[MatchedSpan] = []
    for sp in model_spans:
        for s, e in _find_all_occurrences(text, sp.text):
            model_intervals.append(
                MatchedSpan(start=s, end=e, text=sp.text, type=sp.type, detector="model")
            )
    model_intervals.sort(key=lambda m: (m.start, -(m.end - m.start)))

    for m in model_intervals:
        overlaps = [c for c in chosen if not (m.end <= c.start or m.start >= c.end)]
        if not overlaps:
            chosen.append(m)
            continue

        # Exact match with an existing regex finding -> upgrade telemetry detector to "both"
        exact = [c for c in overlaps if c.start == m.start and c.end == m.end]
        if exact:
            idx = chosen.index(exact[0])
            chosen[idx] = MatchedSpan(
                start=exact[0].start,
                end=exact[0].end,
                text=exact[0].text,
                type=exact[0].type,
                detector="both",
            )
            continue

        # If CONNECTION_STRING or PROMPT_INJECTION strictly covers smaller inner regex spans
        # (including HIDDEN_UNICODE inside PROMPT_INJECTION), replace them so the full
        # credential URI or injection phrase is masked cleanly without leaking surrounding text.
        if m.type == "CONNECTION_STRING" and all(
            c.start >= m.start and c.end <= m.end and c.type != "HIDDEN_UNICODE" for c in overlaps
        ):
            for c in overlaps:
                chosen.remove(c)
            chosen.append(m)
        elif m.type == "PROMPT_INJECTION" and all(
            c.start >= m.start and c.end <= m.end for c in overlaps
        ):
            for c in overlaps:
                chosen.remove(c)
            chosen.append(m)

    chosen.sort(key=lambda m: m.start)
    return chosen


def redact_text(
    text: str,
    model_spans: list[Span] | None = None,
    regex_spans: list[Span] | None = None,
    session: RedactionSession | None = None,
    file: str = "<stdin>",
    use_betterleaks: bool = True,
) -> str:
    """Redact a text block deterministically. Fails closed on internal errors."""
    if not text:
        return ""

    sess = session if session is not None else RedactionSession()
    try:
        r_spans = (
            regex_spans
            if regex_spans is not None
            else find_regex_spans(text, use_betterleaks=use_betterleaks)
        )
        m_spans = model_spans or []
        merged = merge_spans(text, r_spans, m_spans)

        parts: list[str] = []
        cursor = 0
        for match in merged:
            if match.start < cursor:
                continue
            parts.append(text[cursor : match.start])
            replacement = sess.placeholder_for(match.text, match.type)
            parts.append(replacement)
            sess.record(file, match)
            cursor = match.end
        parts.append(text[cursor:])
        out = "".join(parts)

        # If input was valid JSON (e.g. .tfstate), verify redacted output still parses as JSON.
        if text.lstrip().startswith("{"):
            try:
                json.loads(text)
                was_json = True
            except json.JSONDecodeError:
                was_json = False
            if was_json:
                json.loads(out)

        return out
    except Exception:
        # Fail closed: never return raw unredacted text if redaction fails.
        return "[REDACTION_ERROR_MASKED]\n"
