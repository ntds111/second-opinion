"""The detectors eval/run_eval.py compares (PLAN.md section 7, list B).

Each detector has a name, an offline flag, available() -> None or the reason it can't run, and
predict(chunk) -> Prediction. Only GeminiDetector goes online; it sees only synthetic test rows.
"""

from __future__ import annotations

import importlib
import json
import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import httpx
import regex_stub

from tofu_redact.detect import (
    HOST,
    MODEL_TYPES,
    DetectorUnavailable,
    detect_with_info,
    parse_entities,
    system_prompt,
)


@dataclass
class Prediction:
    entities: list[dict[str, str]]
    seconds: float
    valid_json: bool | None = None  # None: the detector has no JSON output, or the call failed
    error: str | None = None


class QuotaExceeded(RuntimeError):
    """Gemini returned 429: rate limit or spend cap. A human has to raise the cap."""


def _entities(raw: list, type_map: dict[str, str]) -> list[dict[str, str]]:
    out = []
    for e in raw:
        text, type_ = e.get("text"), e.get("type")
        if isinstance(text, str) and isinstance(type_, str):
            out.append({"text": text, "type": type_map.get(type_, type_)})
    return out


def _load_regex_find():
    """Agent B's tofu_redact.regex_rules.find(chunk), or None and the reason it's missing."""
    try:
        module = importlib.import_module("tofu_redact.regex_rules")
    except ModuleNotFoundError as e:
        if e.name in ("tofu_redact", "tofu_redact.regex_rules"):
            return None, "tofu_redact.regex_rules not found"
        raise
    find = getattr(module, "find", None)
    if not callable(find):
        return None, "tofu_redact.regex_rules has no find()"
    return find, None


class RegexDetector:
    offline = True

    def __init__(self, type_map: dict[str, str]):
        self.type_map = type_map
        find, missing = _load_regex_find()
        self.find = find or regex_stub.find
        self.name = "regex" if find else "regex (stub)"
        self.info = "tofu_redact.regex_rules.find" if find else f"eval/regex_stub.py ({missing})"

    def available(self) -> str | None:
        return None

    def predict(self, chunk: str) -> Prediction:
        start = time.perf_counter()
        found = self.find(chunk)
        return Prediction(_entities(found, self.type_map), time.perf_counter() - start)


def _betterleaks_type(rule_id: str) -> str:
    rule = rule_id.lower()
    if "private-key" in rule:
        return "PRIVATE_KEY"  # pattern finder's own type: not scored
    if "password" in rule or "passwd" in rule:
        return "PASSWORD"
    if any(
        w in rule
        for w in ("connection", "uri", "dsn", "jdbc", "postgres", "mysql", "mongodb", "redis")
    ):
        return "CONNECTION_STRING"
    return "API_KEY_TOKEN"


def _betterleaks_findings(stdout: str) -> list[dict[str, str]]:
    """Parse a Betterleaks v2 JSON report ({"findings": [...]}) or a gitleaks-style v1 list."""
    data = json.loads(stdout) if stdout.strip() else {"findings": []}
    raw = (data.get("findings") or []) if isinstance(data, dict) else data
    out = []
    for f in raw:
        if "match" in f:  # v2: rule_id, match.value, match.full
            rule, text = f.get("rule_id", ""), (f["match"].get("value") or f["match"].get("full"))
        else:  # v1: RuleID, Secret, Match
            rule, text = f.get("RuleID", ""), (f.get("Secret") or f.get("Match"))
        if text:
            out.append({"text": text, "type": _betterleaks_type(rule)})
    return out


class BetterleaksDetector:
    name = "betterleaks"
    offline = True

    def __init__(self):
        self.bin = shutil.which("betterleaks")
        self.info = self.bin or ""

    def available(self) -> str | None:
        return None if self.bin else "betterleaks not on PATH"

    def predict(self, chunk: str) -> Prediction:
        start = time.perf_counter()
        # Betterleaks 1.10.1: JSON report to stdout, no banner or log lines on stdout.
        # External config/validation env vars must not change the baseline on a scanned chunk.
        env = {
            k: v for k, v in os.environ.items() if not k.startswith(("BETTERLEAKS_", "GITLEAKS_"))
        }
        proc = subprocess.run(  # noqa: S603 - fixed argv, binary resolved by shutil.which
            [
                self.bin,
                "stdin",
                "--no-banner",
                "--log-level",
                "error",
                "--report-format",
                "json",
                "--report-path",
                "-",
            ],
            input=chunk,
            capture_output=True,
            text=True,
            timeout=60,
            env=env,
            check=False,
        )
        seconds = time.perf_counter() - start
        if proc.returncode not in (0, 1):  # 1 = findings
            return Prediction([], seconds, error=f"betterleaks exit {proc.returncode}")
        try:
            return Prediction(_betterleaks_findings(proc.stdout), seconds)
        except (ValueError, AttributeError, TypeError):
            return Prediction([], seconds, error="betterleaks output is not a JSON report")


class LocalModelDetector:
    """A model served by llama-server on 127.0.0.1, called through tofu_redact.detect."""

    offline = True

    def __init__(self, name: str, port: int):
        self.name, self.port = name, port
        self.info = ""
        self.size_bytes: int | None = None
        self._cache: dict[str, Prediction] = {}

    def available(self) -> str | None:
        with httpx.Client(base_url=f"http://{HOST}:{self.port}", trust_env=False, timeout=5) as c:
            try:
                model_id = c.get("/v1/models").raise_for_status().json()["data"][0]["id"]
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
                return f"no llama-server on {HOST}:{self.port}"
            try:  # model file size, if this llama-server reports its path
                path = c.get("/props").raise_for_status().json().get("model_path")
            except (httpx.HTTPError, ValueError, AttributeError):
                path = None
        self.info = f"{model_id} on :{self.port}"
        if isinstance(path, str) and Path(path).is_file():
            self.size_bytes = Path(path).stat().st_size
        return None

    def predict(self, chunk: str) -> Prediction:
        if chunk not in self._cache:  # the hybrid row reuses the trained row's calls
            try:
                r = detect_with_info(chunk, port=self.port)
                self._cache[chunk] = Prediction(r.entities, r.seconds, r.valid_json)
            except DetectorUnavailable as e:
                return Prediction([], 0.0, error=str(e))
        return self._cache[chunk]


class HybridDetector:
    """Regex ∪ trained model, as the product merges them: the model only adds findings."""

    offline = True

    def __init__(self, regex: RegexDetector, model: LocalModelDetector):
        self.regex, self.model = regex, model
        self.name = f"hybrid: {regex.name} + {model.name}"
        self.info = model.info
        self.size_bytes = None

    def available(self) -> str | None:
        reason = self.model.available()
        self.info, self.size_bytes = self.model.info, self.model.size_bytes
        return reason

    def predict(self, chunk: str) -> Prediction:
        a, b = self.regex.predict(chunk), self.model.predict(chunk)
        texts = {e["text"] for e in a.entities}
        merged = a.entities + [e for e in b.entities if e["text"] not in texts]
        return Prediction(merged, a.seconds + b.seconds, b.valid_json, b.error)


_GEMINI_SCHEMA = {
    "type": "object",
    "properties": {
        "entities": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "type": {"type": "string", "enum": sorted(MODEL_TYPES)},
                },
                "required": ["text", "type"],
            },
        }
    },
    "required": ["entities"],
}


def _status(e: Exception) -> int | None:
    code = getattr(e, "status_code", None) or getattr(e, "code", None)
    return code if isinstance(code, int) else None


class GeminiDetector:
    """The big cloud model, same system prompt and the same guard as detect.py. Not offline."""

    offline = False

    def __init__(self, model: str, fallback_model: str, max_output_tokens: int):
        self.model, self.fallback_model, self.max_output_tokens = (
            model,
            fallback_model,
            max_output_tokens,
        )
        self.name = f"gemini ({model}, not offline)"
        self.info = ""
        self.fallbacks = 0
        self.client = None

    def available(self) -> str | None:
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            return "GEMINI_API_KEY not set (run through scripts/with-env.sh)"
        from google import genai
        from google.genai import types

        retry = types.HttpRetryOptions(
            attempts=4, initial_delay=2, max_delay=30, http_status_codes=[500, 503]
        )
        self.client = genai.Client(api_key=key, http_options=types.HttpOptions(retry_options=retry))
        return None

    def predict(self, chunk: str) -> Prediction:
        start = time.perf_counter()
        for model in (self.model, self.fallback_model):
            try:
                interaction = self.client.interactions.create(
                    model=model,
                    system_instruction=system_prompt(),
                    input=chunk,
                    response_format={
                        "type": "text",
                        "mime_type": "application/json",
                        "schema": _GEMINI_SCHEMA,
                    },
                    generation_config={"max_output_tokens": self.max_output_tokens},
                )
            except Exception as e:  # SDK errors carry the HTTP status as status_code or code
                status = _status(e)
                if status == 429:
                    raise QuotaExceeded(
                        "Gemini 429: rate limit or spend cap reached; raise the cap"
                    ) from e
                if status == 503 and model != self.fallback_model:
                    # Still overloaded after the SDK's retries: try the fallback model.
                    self.fallbacks += 1
                    continue
                return Prediction(
                    [],
                    time.perf_counter() - start,
                    error=f"gemini error {status or type(e).__name__}",
                )
            parsed = parse_entities(interaction.output_text or "", chunk)
            entities = parsed[0] if parsed else []
            return Prediction(entities, time.perf_counter() - start, valid_json=parsed is not None)
        return Prediction([], time.perf_counter() - start, error="gemini 503 on both models")
