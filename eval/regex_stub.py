"""Stand-in for the pattern finder until agent B's tofu_redact.regex_rules.find() exists.

tfmask-style: values masked by their key name, plus a few fixed-shape tokens. Used only by
eval/run_eval.py, where its row is labelled "regex (stub)". Not part of the product.
"""

from __future__ import annotations

import re

# Values that are references or masks, never secrets (data/labels.md "Never list").
_NOT_A_VALUE = re.compile(
    r"^(var\.|local\.|data\.|module\.|\$\{|\(sensitive value\)|\(known after apply\)|\*+$)"
)

_KEY_VALUE = r"""(?ix)
    \b[\w.-]*(?:{names})[\w.-]*      # key name
    ["']?\s*(?:=|:|=>)\s*            # = or : (HCL, tfvars, JSON, YAML)
    (?P<q>["']?)(?P<value>[^"'\s,;}}]+)(?P=q)
"""

_RULES: list[tuple[str, re.Pattern[str]]] = [
    (
        "PRIVATE_KEY",
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]+?-----END [A-Z ]*PRIVATE KEY-----"),
    ),
    ("CONNECTION_STRING", re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s:/@\"']+:[^\s@\"']+@[^\s\"'<>]+")),
    ("API_KEY_TOKEN", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    (
        "API_KEY_TOKEN",
        re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}\b"),
    ),
    ("API_KEY_TOKEN", re.compile(r"\bxox[abpr]-[A-Za-z0-9-]{10,}\b")),
    (
        "API_KEY_TOKEN",
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    ),
    ("PASSWORD", re.compile(_KEY_VALUE.format(names="password|passwd|pwd|db_auth"))),
    (
        "API_KEY_TOKEN",
        re.compile(_KEY_VALUE.format(names="secret|token|api_key|apikey|access_key")),
    ),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    (
        "IP_ADDRESS",
        re.compile(
            r"\b(?:10|127)(?:\.\d{1,3}){3}\b|\b192\.168(?:\.\d{1,3}){2}\b|\b172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2}\b"
        ),
    ),
    ("ARN", re.compile(r"\barn:aws[\w-]*:[\w-]+:[\w-]*:\d{12}:[^\s\"',]+")),
]


def find(chunk: str) -> list[dict[str, str]]:
    """Pattern findings for one chunk, in order of first appearance, each value once."""
    hits: list[tuple[int, str, str]] = []
    for type_, pattern in _RULES:
        for m in pattern.finditer(chunk):
            text = m.group("value") if "value" in pattern.groupindex else m.group(0)
            start = m.start("value") if "value" in pattern.groupindex else m.start()
            if text and not _NOT_A_VALUE.match(text):
                hits.append((start, text, type_))
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for _, text, type_ in sorted(hits, key=lambda h: h[0]):
        if text not in seen:
            seen.add(text)
            out.append({"text": text, "type": type_})
    return out
