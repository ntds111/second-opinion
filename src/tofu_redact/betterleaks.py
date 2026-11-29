"""Optional Betterleaks pass (https://github.com/betterleaks/betterleaks), run as a local binary.

Used only if `betterleaks` is on PATH. Each file's text goes in on stdin and the JSON report comes
back on stdout; nothing is written to disk. Safety:
- validation (live calls to providers with the found secret) is off: it is off by default in both
  v1 and v2, and BETTERLEAKS_VALIDATE=false is set for v2;
- the working directory is a fresh empty temp dir, so a scanned folder can't plant a
  .betterleaksignore or config that hides findings;
- BETTERLEAKS_* / GITLEAKS_* config variables from the environment are dropped.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess  # nosec B404: runs one local binary with a fixed argument list, no shell
import tempfile
from collections.abc import Callable
from typing import Any

TIMEOUT_S = 60
Findings = list[tuple[str, str]]  # (secret, rule id)


class BetterleaksError(RuntimeError):
    pass


def _clean_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("BETTERLEAKS_", "GITLEAKS_"))}
    env["BETTERLEAKS_VALIDATE"] = "false"
    return env


def _run(args: list[str], stdin: str, cwd: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed argv, absolute binary path from shutil.which
        args,
        input=stdin,
        capture_output=True,
        text=True,
        cwd=cwd,
        env=_clean_env(),
        timeout=TIMEOUT_S,
        check=False,
    )


def stdin_args(binary: str, help_text: str) -> list[str]:
    """v1 reports with --report-path/--report-format; v2 with --output (JSON by default)."""
    if "--report-path" in help_text:
        return [binary, "stdin", "--report-path", "-", "--report-format", "json"]
    if "--output" in help_text:
        return [binary, "stdin", "--output", "-"]
    raise BetterleaksError("unknown betterleaks version: no report flag in --help")


def _first(d: dict[str, Any], *keys: str) -> Any:
    for k in keys:
        if d.get(k):
            return d[k]
    return None


def parse_report(stdout: str) -> Findings:
    """Accepts the v1 (list of findings) and v2 ({"findings": [...]}) JSON report shapes."""
    stdout = stdout.strip()
    if not stdout:
        return []
    data = json.loads(stdout)
    items = data.get("findings") if isinstance(data, dict) else data
    if items is None:
        return []
    if not isinstance(items, list):
        raise BetterleaksError("unexpected report shape")
    found: Findings = []
    for f in items:
        if not isinstance(f, dict):
            continue
        match = f.get("match")
        secret = _first(f, "Secret", "secret")
        if secret is None and isinstance(match, dict):
            secret = match.get("value")
        rule = _first(f, "RuleID", "rule_id", "ruleId", "RuleId") or ""
        if isinstance(secret, str) and secret:
            found.append((secret, str(rule)))
    return found


def load(enabled: bool = True) -> tuple[Callable[[str], Findings] | None, str]:
    """A scan function, or None, plus a status line for the summary."""
    if not enabled:
        return None, "off (--no-betterleaks)"
    binary = shutil.which("betterleaks")
    if binary is None:
        return None, "off (not installed)"
    with tempfile.TemporaryDirectory(prefix="tofu-redact-bl-") as cwd:
        try:
            helped = _run([binary, "stdin", "--help"], "", cwd)
            args = stdin_args(binary, helped.stdout + helped.stderr)
        except (OSError, subprocess.SubprocessError, BetterleaksError) as e:
            return None, f"off (unusable: {type(e).__name__})"

    def scan(text: str) -> Findings:
        with tempfile.TemporaryDirectory(prefix="tofu-redact-bl-") as cwd:
            proc = _run(args, text, cwd)
        if proc.returncode not in (0, 1):  # 1 = leaks found
            raise BetterleaksError(f"exit code {proc.returncode}")
        return parse_report(proc.stdout)

    return scan, "on"
