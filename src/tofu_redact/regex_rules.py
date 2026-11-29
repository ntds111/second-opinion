"""Deterministic pattern-based secret, sensitive-state, and hidden-Unicode detection."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Span:
    """One detected sensitive span or prompt injection."""

    text: str
    type: str
    detector: str = "regex"


# Hidden Unicode: zero-width spaces/joiners, bidi overrides, BOM, and tag block (U+E0000..E007F).
HIDDEN_UNICODE_RE = re.compile(
    "[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff\U000e0000-\U000e007f]+"
)

PEM_PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"
)

CONNECTION_STRING_RE = re.compile(
    r"(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|rediss|amqps?|mssql|jdbc:[a-z0-9]+)://"
    r"[^\s\"'`;,<>@]*:[^\s\"'`;,<>@]+@[^\s\"'`;,<>]+"
)

PREFIXED_TOKEN_RE = re.compile(
    r"\b(?:"
    r"AKIA[0-9A-Z]{16}"
    r"|ASIA[0-9A-Z]{16}"
    r"|gh[pousr]_[A-Za-z0-9_]{20,}"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|xox[baprs]-[A-Za-z0-9-]{10,}"
    r"|glpat-[A-Za-z0-9_-]{20,}"
    r"|sk_live_[A-Za-z0-9]{16,}"
    r"|whsec_[A-Za-z0-9_]{16,}"
    r"|eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"
    r")\b"
)

ARN_RE = re.compile(
    r"\barn:aws[a-z-]*:[a-z0-9-]+:[a-z0-9-]*:\d{12}:[A-Za-z0-9_./:=,@-]+\b"
)

AWS_ACCOUNT_CONTEXT_RE = re.compile(
    r"(?i)(?:aws_?account_?id|account_?id)\s*[:=]\s*[\"']?(\d{12})[\"']?"
)

EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

PRIVATE_IP_RE = re.compile(
    r"\b(?:"
    r"10\.(?:25[0-5]|2[0-4]\d|1?\d\d?)\.(?:25[0-5]|2[0-4]\d|1?\d\d?)\.(?:25[0-5]|2[0-4]\d|1?\d\d?)"
    r"|172\.(?:1[6-9]|2\d|3[01])\.(?:25[0-5]|2[0-4]\d|1?\d\d?)\.(?:25[0-5]|2[0-4]\d|1?\d\d?)"
    r"|192\.168\.(?:25[0-5]|2[0-4]\d|1?\d\d?)\.(?:25[0-5]|2[0-4]\d|1?\d\d?)"
    r")(?:/\d{1,2})?\b"
)

# High-precision HCL/JSON key=value secret assignments (ignores var.*, local.*, ${...}, masks).
OBVIOUS_HCL_SECRET_RE = re.compile(
    r"(?im)^[ \t~+-]*(?:[\"']?(?:"
    r"(?:db_|master_|admin_|root_)?password"
    r"|passwd"
    r"|secret_key"
    r"|access_secret"
    r"|client_secret"
    r"|api_key"
    r"|webhook_secret"
    r"|private_key"
    r")[\"']?)\s*[:=]\s*\"([^\n\"$]{4,})\""
)

_IGNORED_LITERAL_PREFIXES = (
    "var.",
    "local.",
    "data.",
    "${",
    "(sensitive value)",
    "(known after apply)",
)
_TFSTATE_SECRET_KEYS = {
    "password",
    "master_password",
    "secret",
    "secret_key",
    "access_key",
    "private_key",
    "private_key_pem",
    "client_secret",
    "token",
    "api_key",
    "connection_string",
    "dsn",
}


def _classify_key(key: str) -> str:
    k = key.lower()
    if "private_key" in k:
        return "PRIVATE_KEY"
    if "connection" in k or "dsn" in k:
        return "CONNECTION_STRING"
    if "pass" in k or "pwd" in k:
        return "PASSWORD"
    return "API_KEY_TOKEN"


def _walk_sensitive_path(attrs: Any, path: list[dict[str, Any]]) -> Any:
    cur = attrs
    for step in path:
        if not isinstance(step, dict):
            return None
        stype = step.get("type")
        if stype == "get_attr" and isinstance(cur, dict):
            cur = cur.get(step.get("value"))
        elif stype == "index" and isinstance(cur, (list, dict)):
            idx = step.get("value")
            if isinstance(cur, list) and isinstance(idx, int) and 0 <= idx < len(cur):
                cur = cur[idx]
            elif isinstance(cur, dict) and idx in cur:
                cur = cur[idx]
            else:
                return None
        else:
            return None
    return cur


def _extract_strings(val: Any) -> list[str]:
    out: list[str] = []
    if isinstance(val, str) and len(val) >= 3:
        out.append(val)
    elif isinstance(val, dict):
        for v in val.values():
            out.extend(_extract_strings(v))
    elif isinstance(val, list):
        for v in val:
            out.extend(_extract_strings(v))
    return out


def find_tfstate_sensitive_spans(text: str) -> list[Span]:
    """Extract literal secrets from .tfstate JSON `sensitive_attributes` and known secret fields."""
    stripped = text.lstrip()
    if not stripped.startswith("{"):
        return []
    try:
        doc = json.loads(text)
    except json.JSONDecodeError:
        return []
    if not isinstance(doc, dict) or "resources" not in doc:
        return []

    spans: list[Span] = []
    resources = doc.get("resources")
    if not isinstance(resources, list):
        return []

    for res in resources:
        if not isinstance(res, dict):
            continue
        instances = res.get("instances")
        if not isinstance(instances, list):
            continue
        for inst in instances:
            if not isinstance(inst, dict):
                continue
            attrs = inst.get("attributes")
            if not isinstance(attrs, dict):
                continue

            sens_list = inst.get("sensitive_attributes")
            if isinstance(sens_list, list):
                for path in sens_list:
                    if not isinstance(path, list) or not path:
                        continue
                    target = _walk_sensitive_path(attrs, path)
                    leaf_name = ""
                    for step in reversed(path):
                        if isinstance(step, dict) and step.get("type") == "get_attr":
                            leaf_name = str(step.get("value", ""))
                            break
                    stype = _classify_key(leaf_name)
                    for s in _extract_strings(target):
                        escaped = json.dumps(s)[1:-1]
                        if s in text:
                            spans.append(Span(text=s, type=stype, detector="regex"))
                        elif escaped in text:
                            spans.append(Span(text=escaped, type=stype, detector="regex"))

            for k, v in attrs.items():
                if str(k).lower() in _TFSTATE_SECRET_KEYS and isinstance(v, str) and len(v) >= 3:
                    escaped = json.dumps(v)[1:-1]
                    stype = _classify_key(str(k))
                    if v in text:
                        spans.append(Span(text=v, type=stype, detector="regex"))
                    elif escaped in text:
                        spans.append(Span(text=escaped, type=stype, detector="regex"))

    return spans


def find_betterleaks_spans(text: str) -> list[Span]:
    """Optionally run `betterleaks` CLI offline if installed; returns [] when absent."""
    exe = shutil.which("betterleaks")
    if not exe or not text.strip():
        return []
    try:
        proc = subprocess.run(
            [exe, "stdin", "--no-banner", "--report-format", "json", "--report-path", "-"],
            input=text.encode("utf-8"),
            capture_output=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return []

    if not proc.stdout:
        return []
    try:
        findings = json.loads(proc.stdout.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return []
    if not isinstance(findings, list):
        return []

    spans: list[Span] = []
    for item in findings:
        if isinstance(item, dict):
            secret = item.get("Secret")
            if isinstance(secret, str) and secret and secret in text:
                spans.append(Span(text=secret, type="API_KEY_TOKEN", detector="betterleaks"))
    return spans


def find_regex_spans(text: str, use_betterleaks: bool = True) -> list[Span]:
    """Run all deterministic pattern rules on a chunk or full document."""
    if not text:
        return []

    spans: list[Span] = []

    for m in HIDDEN_UNICODE_RE.finditer(text):
        spans.append(Span(text=m.group(0), type="HIDDEN_UNICODE", detector="regex"))

    for m in PEM_PRIVATE_KEY_RE.finditer(text):
        spans.append(Span(text=m.group(0), type="PRIVATE_KEY", detector="regex"))

    for m in CONNECTION_STRING_RE.finditer(text):
        spans.append(Span(text=m.group(0), type="CONNECTION_STRING", detector="regex"))

    for m in PREFIXED_TOKEN_RE.finditer(text):
        spans.append(Span(text=m.group(0), type="API_KEY_TOKEN", detector="regex"))

    for m in ARN_RE.finditer(text):
        spans.append(Span(text=m.group(0), type="ARN", detector="regex"))

    for m in AWS_ACCOUNT_CONTEXT_RE.finditer(text):
        spans.append(Span(text=m.group(1), type="AWS_ACCOUNT_ID", detector="regex"))

    for m in EMAIL_RE.finditer(text):
        val = m.group(0)
        # Skip user@host part if it sits inside an already-matched connection string
        start = m.start()
        prefix = text[max(0, start - 20) : start]
        if "://" in prefix:
            continue
        spans.append(Span(text=val, type="EMAIL", detector="regex"))

    for m in PRIVATE_IP_RE.finditer(text):
        spans.append(Span(text=m.group(0), type="IP_ADDRESS", detector="regex"))

    for m in OBVIOUS_HCL_SECRET_RE.finditer(text):
        val = m.group(1).strip()
        if not val or val.startswith(_IGNORED_LITERAL_PREFIXES) or set(val) <= {"*"}:
            continue
        key_text = m.group(0).split("=")[0].split(":")[0]
        spans.append(Span(text=val, type=_classify_key(key_text), detector="regex"))

    spans.extend(find_tfstate_sensitive_spans(text))

    if use_betterleaks:
        spans.extend(find_betterleaks_spans(text))

    return _dedupe_spans(spans)


def _dedupe_spans(spans: list[Span]) -> list[Span]:
    seen: set[tuple[str, str]] = set()
    out: list[Span] = []
    for s in spans:
        if not s.text:
            continue
        key = (s.text, s.type)
        if key not in seen:
            seen.add(key)
            out.append(s)
    return out
