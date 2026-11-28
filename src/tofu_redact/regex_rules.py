"""Pattern finder: hidden Unicode, high-precision secret patterns and .tfstate sensitive values.

Runs on a whole file (not per chunk), so a multi-line private key can't be split by the chunker.
Pure functions, no I/O, no network.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from tofu_redact.types import Span

# --- hidden Unicode -------------------------------------------------------------------------------

# Zero-width chars, bidi controls, invisible operators, BOM, soft hyphen, variation selectors and
# tag characters (used for "ASCII smuggling"). All are invisible to a human reviewer.
_HIDDEN = re.compile(
    "[\u00ad\u180e\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufeff\ufe00-\ufe0f"
    "\U000e0000-\U000e007f\U000e0100-\U000e01ef]"
)
# The same characters written as JSON \u escapes (tag chars are surrogate pairs \udb40\udcXX).
_HIDDEN_JSON_ESCAPE = re.compile(
    r"(?<!\\)((?:\\\\)*)\\u(?:00ad|180e|200[b-f]|202[a-e]|206[0-4]|206[6-9a-f]|feff|fe0[0-9a-f]"
    r"|db40\\udc[0-7][0-9a-f])",
    re.IGNORECASE,
)


def strip_hidden_unicode(text: str) -> tuple[str, int]:
    """Remove hidden characters. Returns the clean text and how many were removed."""
    return _HIDDEN.subn("", text)


def strip_hidden_json_escapes(text: str) -> tuple[str, int]:
    """Remove hidden characters written as \\u escapes. Only for JSON text (keeps it valid)."""
    return _HIDDEN_JSON_ESCAPE.subn(r"\1", text)


# --- values that are not secrets ----------------------------------------------------------------

_NOT_A_VALUE = re.compile(
    r"""^(?:
        .*\$\{.*                                  # interpolation ${...}
      | .*%\{.*                                   # template directive %{...}
      | \(sensitive(?:\ value)?\) | \(known\ after\ apply\) | \(redacted\)
      | \*+ | x{4,} | X{4,} | \.{3,} | <[^>]*> | %s
      | \[[A-Z][A-Z0-9_]*\]                       # our own placeholders, e.g. [PASSWORD_1]
      | (?i:redacted|null|none|nil|true|false|undefined|string|sensitive)
    )$""",
    re.VERBOSE,
)
# Unquoted Terraform/HCL references: var.x, local.y, aws_db_instance.main.password, module.db.pw[0]
_REFERENCE = re.compile(r"^[A-Za-z_][\w-]*(?:\.[\w*-]+|\[[^\]]*\])+$")


def _is_value(value: str, *, quoted: bool, min_len: int) -> bool:
    if len(value) < min_len or _NOT_A_VALUE.match(value):
        return False
    return quoted or not _REFERENCE.match(value)


# --- patterns -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Rule:
    name: str
    type: str
    pattern: re.Pattern[str]
    group: int | str = 0  # which group holds the secret value


def _rx(p: str, flags: int = 0) -> re.Pattern[str]:
    return re.compile(p, flags)


# Prefix-shaped tokens and fixed shapes. Each is high precision on its own.
SHAPE_RULES: tuple[Rule, ...] = (
    Rule(
        "private-key",
        "PRIVATE_KEY",
        _rx(
            r"-----BEGIN[A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----[\s\S]*?"
            r"-----END[A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----"
        ),
    ),
    Rule(
        "aws-access-key-id", "API_KEY_TOKEN", _rx(r"\b((?:AKIA|ASIA|ABIA|ACCA)[A-Z0-9]{16})\b"), 1
    ),
    Rule(
        "aws-secret-access-key",
        "API_KEY_TOKEN",
        _rx(r"(?i)aws.{0,20}?(?:secret|sk).{0,20}?[\"'\s:=]+([A-Za-z0-9/+]{40})(?![A-Za-z0-9/+=])"),
        1,
    ),
    Rule(
        "github-token",
        "API_KEY_TOKEN",
        _rx(r"\b((?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,255})\b"),
        1,
    ),
    Rule(
        "github-fine-grained-pat", "API_KEY_TOKEN", _rx(r"\b(github_pat_[A-Za-z0-9_]{20,255})\b"), 1
    ),
    Rule("gitlab-pat", "API_KEY_TOKEN", _rx(r"\b(glpat-[A-Za-z0-9_-]{20,})"), 1),
    Rule("slack-token", "API_KEY_TOKEN", _rx(r"\b(xox[abposr]-[A-Za-z0-9-]{10,})"), 1),
    Rule(
        "webhook-url",
        "API_KEY_TOKEN",
        _rx(
            r"(https://(?:hooks\.slack\.com/services/[A-Za-z0-9/_-]{20,}"
            r"|(?:discord|discordapp)\.com/api/webhooks/\d+/[A-Za-z0-9_-]{20,}))"
        ),
        1,
    ),
    Rule(
        "stripe-secret-key",
        "API_KEY_TOKEN",
        _rx(r"\b((?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,})\b"),
        1,
    ),
    Rule("google-api-key", "API_KEY_TOKEN", _rx(r"\b(AIza[0-9A-Za-z_-]{35})(?![0-9A-Za-z_-])"), 1),
    Rule("anthropic-key", "API_KEY_TOKEN", _rx(r"\b(sk-ant-[A-Za-z0-9_-]{20,})"), 1),
    Rule("openai-key", "API_KEY_TOKEN", _rx(r"\b(sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,})"), 1),
    Rule(
        "jwt",
        "API_KEY_TOKEN",
        _rx(r"\b(eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})"),
        1,
    ),
    # A bearer token must contain a digit, so "Bearer authentication" is not a finding.
    Rule(
        "bearer-token",
        "API_KEY_TOKEN",
        _rx(r"(?i)\bbearer\s+((?=[A-Za-z0-9._~+/-]*\d)[A-Za-z0-9._~+/-]{8,}=*)"),
        1,
    ),
    Rule(
        "basic-auth-header",
        "API_KEY_TOKEN",
        _rx(r"(?i)\bauthorization\s*[:=]\s*[\"']?basic\s+([A-Za-z0-9+/]{8,}={0,2})"),
        1,
    ),
    Rule(
        "email",
        "EMAIL",
        _rx(r"(?<![\w.+%-])([A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b"),
        1,
    ),
    Rule(
        "private-ipv4",
        "IP_ADDRESS",
        _rx(
            r"(?<![\d.])((?:10(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}"
            r"|172\.(?:1[6-9]|2\d|3[01])(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){2}"
            r"|192\.168(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){2}))(?!\.?\d)"
        ),
        1,
    ),
    Rule(
        "aws-account-id-arn", "AWS_ACCOUNT_ID", _rx(r"\barn:aws[\w-]*:[\w-]+:[\w-]*:(\d{12}):"), 1
    ),
    Rule("aws-account-id-ecr", "AWS_ACCOUNT_ID", _rx(r"\b(\d{12})\.dkr\.ecr\."), 1),
    Rule(
        "aws-account-id-key",
        "AWS_ACCOUNT_ID",
        _rx(r"(?i)\b(?:account[_-]?id|owner[_-]?id|aws_account)[\"']?\s*[:=]\s*[\"']?(\d{12})\b"),
        1,
    ),
)

# key = "value" / key: value / KEY=value / --key=value, for credential-like key names.
_KV_VALUE = (
    r"""["']?\s*(?:[:=]|=>)\s*(?:"(?P<dq>[^"\\\n]*(?:\\.[^"\\\n]*)*)"|'(?P<sq>[^'\n]*)'"""
    r"""|(?P<bare>[^\s"'`,;{}()\[\]<>]++)(?!\())"""  # possessive: a function call is not a value
)
_PASSWORD_KEY = _rx(
    r"(?i)(?<![\w.-])[\"']?(?:[\w.-]*?(?:password|passwd|passphrase|pwd)|(?:[\w.-]*[_.-])?pass|db_auth)"
    + _KV_VALUE
)
_TOKEN_KEY = _rx(
    r"(?i)(?<![\w.-])[\"']?[\w.-]*?(?:secret|token|api[_-]?key|apikey|access[_-]?key|auth[_-]?key"
    r"|signing[_-]?key|private[_-]?key)" + _KV_VALUE
)
_CLI_FLAG = _rx(
    r"(?i)(?<![\w-])--(?P<flag>password|passwd|pwd|token|secret|api-key)[ =](?P<bare>[^\s\"']+)"
)

# scheme://user:password@host... (standard connection string with a credential)
_CONN_URL = _rx(
    r"\b(?P<all>[a-z][a-z0-9+.-]{1,30}://(?P<user>[^\s:/@\"'<>]*):(?P<pw>[^\s@\"'<>]+)@[^\s\"'<>]+)",
    re.IGNORECASE,
)


def _shape_spans(text: str) -> Iterator[Span]:
    for rule in SHAPE_RULES:
        for m in rule.pattern.finditer(text):
            start, end = m.span(rule.group)
            if rule.name == "email" and m.group(1).lower().startswith("git@"):
                continue  # ssh remote (git@github.com:org/repo), not a person
            yield Span(start, end, rule.type, "regex")


def _kv_spans(text: str, pattern: re.Pattern[str], type_: str, min_len: int) -> Iterator[Span]:
    for m in pattern.finditer(text):
        for group, quoted in (("dq", True), ("sq", True), ("bare", False)):
            value = m.group(group)
            if value is not None:
                if _is_value(value, quoted=quoted, min_len=min_len):
                    yield Span(m.start(group), m.end(group), type_, "regex")
                break


def _cli_spans(text: str) -> Iterator[Span]:
    for m in _CLI_FLAG.finditer(text):
        type_ = (
            "PASSWORD"
            if m.group("flag").lower() in {"password", "passwd", "pwd"}
            else "API_KEY_TOKEN"
        )
        if _is_value(m.group("bare"), quoted=False, min_len=4):
            yield Span(m.start("bare"), m.end("bare"), type_, "regex")


def _conn_spans(text: str) -> Iterator[Span]:
    for m in _CONN_URL.finditer(text):
        if not _is_value(m.group("pw"), quoted=True, min_len=1):
            continue
        start, end = m.span("all")
        while end > start and text[end - 1] in ".,;:)]}":
            end -= 1  # trailing punctuation from the sentence, not the URL
        yield Span(start, end, "CONNECTION_STRING", "regex")


def pattern_spans(text: str) -> list[Span]:
    """All pattern findings in one file's text (positions in `text`)."""
    spans: list[Span] = []
    spans += _shape_spans(text)
    spans += _kv_spans(text, _PASSWORD_KEY, "PASSWORD", 4)
    spans += _kv_spans(text, _TOKEN_KEY, "API_KEY_TOKEN", 8)
    spans += _cli_spans(text)
    spans += _conn_spans(text)
    return spans


# --- .tfstate -------------------------------------------------------------------------------------

# Attribute names that hold a secret in any resource (AWS, Azure, GCP, Kubernetes, TLS, random).
# (A whitespace-separated list, so secret scanners don't read `"token", "api_key"` as key=value.)
SECRET_ATTRIBUTES: frozenset[str] = frozenset(
    """
    password master_password admin_password root_password ses_smtp_password_v4
    secret secret_string secret_binary client_secret webhook_secret
    private_key private_key_pem private_key_openssh private_key_pkcs8 client_key
    token auth_token access_token bootstrap_token api_key sas sas_token
    primary_access_key secondary_access_key
    connection_string primary_connection_string secondary_connection_string
    kube_config_raw kube_admin_config_raw
    """.split()  # noqa: SIM905 - see the comment above
)
_RANDOM_SECRET_TYPES = frozenset({"random_password", "random_string"})
_JSON_STRING = re.compile(r'"(?:[^"\\\n]|\\.)*"')


def _type_for_attribute(name: str) -> str:
    name = name.lower()
    if "password" in name:
        return "PASSWORD"
    if "connection_string" in name:
        return "CONNECTION_STRING"
    if "private_key" in name or name == "client_key":
        return "PRIVATE_KEY"
    return "API_KEY_TOKEN"


def _unwrap(node: Any) -> Any:
    """Dynamic-typed values are stored as {"value": ..., "type": ...} (terraform_data.input)."""
    if isinstance(node, dict) and set(node) == {"value", "type"}:
        return node["value"]
    return node


def _string_leaves(node: Any) -> Iterator[str]:
    node = _unwrap(node)
    if isinstance(node, str):
        if node:
            yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _string_leaves(v)
    elif isinstance(node, list):
        for v in node:
            yield from _string_leaves(v)


def _step_key(step: Any) -> Any:
    """A sensitive_attributes path step: {"type": "get_attr", "value": "password"} or an index."""
    if not isinstance(step, dict):
        return step
    value = step.get("value")
    if step.get("type") == "index" and isinstance(value, dict):
        return value.get("value")
    return value


def _resolve(attrs: dict[str, Any], path: list[Any]) -> tuple[Any, str]:
    """Follow a sensitive path. If it can't be followed to the end, return the deepest node found
    (over-redacting is the safe side). Returns (node, last attribute name)."""
    node: Any = attrs
    name = ""
    for depth, step in enumerate(path):
        key = _step_key(step)
        cur = _unwrap(node)
        if isinstance(cur, dict) and isinstance(key, str) and key in cur:
            node, name = cur[key], key
        elif isinstance(cur, list) and isinstance(key, int) and 0 <= key < len(cur):
            node = cur[key]
        else:
            return (node if depth > 0 else None), name
    return node, name


def _secret_attribute_values(node: Any, resource_type: str) -> Iterator[tuple[str, str]]:
    node = _unwrap(node)
    if isinstance(node, dict):
        for key, value in node.items():
            is_random_result = key == "result" and resource_type in _RANDOM_SECRET_TYPES
            if key.lower() in SECRET_ATTRIBUTES or is_random_result:
                type_ = "PASSWORD" if is_random_result else _type_for_attribute(key)
                for leaf in _string_leaves(value):
                    yield leaf, type_
            else:
                yield from _secret_attribute_values(value, resource_type)
    elif isinstance(node, list):
        for value in node:
            yield from _secret_attribute_values(value, resource_type)


def tfstate_values(state: Any) -> dict[str, str]:
    """Sensitive values in a parsed state: {value: type}. Empty if `state` is not a state."""
    if not (isinstance(state, dict) and isinstance(state.get("resources"), list)):
        return {}
    if "terraform_version" not in state and "lineage" not in state:
        return {}
    found: dict[str, str] = {}
    for resource in state["resources"]:
        if not isinstance(resource, dict):
            continue
        rtype = str(resource.get("type", ""))
        for inst in resource.get("instances") or []:
            if not isinstance(inst, dict):
                continue
            attrs = inst.get("attributes") or {}
            paths = inst.get("sensitive_attributes") or []
            for path in paths if isinstance(paths, list) else []:
                steps = path if isinstance(path, list) else [path]
                node, name = _resolve(attrs, steps)
                for leaf in _string_leaves(node):
                    found.setdefault(leaf, _type_for_attribute(name))
            for leaf, type_ in _secret_attribute_values(attrs, rtype):
                found.setdefault(leaf, type_)
    outputs = state.get("outputs")
    for out in outputs.values() if isinstance(outputs, dict) else []:
        if isinstance(out, dict) and out.get("sensitive") is True:
            for leaf in _string_leaves(out.get("value")):
                found.setdefault(leaf, "API_KEY_TOKEN")
    return found


def tfstate_spans(text: str) -> list[Span]:
    """Spans for every JSON string literal in `text` whose decoded value is a sensitive state value.
    The span covers the literal's content (inside the quotes), so the JSON stays valid."""
    try:
        state = json.loads(text)
    except ValueError:
        return []
    values = tfstate_values(state)
    if not values:
        return []
    spans: list[Span] = []
    for m in _JSON_STRING.finditer(text):
        if m.end() - m.start() <= 2:
            continue
        decoded = json.loads(m.group())
        if decoded in values:
            spans.append(Span(m.start() + 1, m.end() - 1, values[decoded], "tfstate"))
    return spans


def find_spans(text: str) -> list[Span]:
    """The pattern finder for one (already hidden-Unicode-stripped) file."""
    return pattern_spans(text) + tfstate_spans(text)


def find(chunk: str) -> list[dict[str, str]]:
    """Pattern findings in the shared detect() shape: [{"text": ..., "type": ...}].

    Used by the eval on single chunks. Findings are in order of first appearance and each value
    is listed once, so a value matched by two rules is not counted twice.
    """
    found: dict[str, str] = {}
    for sp in sorted(find_spans(chunk), key=lambda s: s.start):
        value = chunk[sp.start : sp.end]
        if value:
            found.setdefault(value, sp.type)
    return [{"text": value, "type": type_} for value, type_ in found.items()]
