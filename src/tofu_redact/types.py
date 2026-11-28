"""Shared data types and labels for the redaction pipeline."""

from __future__ import annotations

from dataclasses import dataclass

# The 6 types the model may return (data/labels.md, shared contract).
MODEL_TYPES: frozenset[str] = frozenset(
    {
        "PASSWORD",
        "API_KEY_TOKEN",
        "CONNECTION_STRING",
        "INTERNAL_HOST",
        "PERSON",
        "PROMPT_INJECTION",
    }
)

# Types only the pattern finder emits (fixed shapes, data/labels.md "Who finds what").
PATTERN_TYPES: frozenset[str] = frozenset(
    {"PRIVATE_KEY", "AWS_ACCOUNT_ID", "EMAIL", "IP_ADDRESS", "HIDDEN_UNICODE"}
)

ALL_TYPES: frozenset[str] = MODEL_TYPES | PATTERN_TYPES

# Where a finding came from. "both" is set when regex and model found the same span.
SOURCES: frozenset[str] = frozenset({"regex", "tfstate", "betterleaks", "model", "both", "sweep"})


@dataclass(frozen=True)
class Chunk:
    """A piece of one file for the model. `offset` is the char offset of `text` in the file."""

    file: str
    start_line: int  # 1-based, inclusive
    end_line: int  # 1-based, inclusive
    offset: int
    text: str


@dataclass(frozen=True)
class Span:
    """A finding as a character range [start, end) in one file's (cleaned) text."""

    start: int
    end: int
    type: str
    source: str

    def __post_init__(self) -> None:
        if not 0 <= self.start < self.end:
            raise ValueError("empty or negative span")
        if self.type not in ALL_TYPES:
            raise ValueError(f"unknown type {self.type!r}")
        if self.source not in SOURCES:
            raise ValueError(f"unknown source {self.source!r}")
