"""Model finder: asks the local llama-server for the 6 model types in one chunk.

Shared interface (PLAN.md section 0): ``detect(chunk) -> [{"text": ..., "type": ...}]``.

Safety rules (PLAN.md sections 3 and 12, data/labels.md "Safety check in our code"):
- Talks only to llama-server on 127.0.0.1: no proxy from the environment, no redirects.
- Always sends the frozen system prompt, read at runtime from model/shared/job_description.json.
- Temperature 0, thinking off, output capped.
- Drops any entity whose text is not an exact substring of the chunk or whose type is not one of the
  6 model types.
- Invalid JSON: one retry, then no model findings for that chunk (the pattern finder's results
  stand).
- Server down, HTTP error, or a missing or invalid job_description.json: raises DetectorUnavailable,
  so the caller falls back to the pattern finder's results instead of crashing.
- Logs never contain chunk text or entity values: only counts, error kinds and timings.
"""

from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict, ValidationError

log = logging.getLogger(__name__)

HOST = "127.0.0.1"
DEFAULT_PORT = 8080
MAX_TOKENS = 512
TIMEOUT_S = 120.0
JOB_DESCRIPTION = Path(__file__).resolve().parents[2] / "model" / "shared" / "job_description.json"

# The 6 model types from data/labels.md (a test checks the two stay in sync).
MODEL_TYPES = frozenset(
    {
        "PASSWORD",
        "API_KEY_TOKEN",
        "CONNECTION_STRING",
        "INTERNAL_HOST",
        "PERSON",
        "PROMPT_INJECTION",
    }
)

_THINK = re.compile(r"^\s*<think>.*?</think>", re.DOTALL)
_FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL)


class DetectorUnavailable(RuntimeError):
    """The model finder can't run: llama-server failed or the system prompt can't be loaded."""


class _Entity(BaseModel):
    model_config = ConfigDict(strict=True)
    text: str
    type: str


class _Answer(BaseModel):
    model_config = ConfigDict(strict=True)
    entities: list[_Entity]


@dataclass(frozen=True)
class DetectResult:
    entities: list[dict[str, str]]
    valid_json: bool
    attempts: int
    dropped: int
    seconds: float


@lru_cache(maxsize=1)
def system_prompt() -> str:
    """The frozen system prompt the student was trained with. Only a successful read is cached."""
    try:
        data = json.loads(JOB_DESCRIPTION.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:  # missing, unreadable, not UTF-8 or not JSON
        raise DetectorUnavailable(f"cannot load {JOB_DESCRIPTION.name}: {type(e).__name__}") from e
    prompt = data.get("task_description") if isinstance(data, dict) else None
    if not isinstance(prompt, str) or not prompt.strip():
        raise DetectorUnavailable(f"no task_description in {JOB_DESCRIPTION.name}")
    return prompt


def detect(chunk: str, *, port: int = DEFAULT_PORT) -> list[dict[str, str]]:
    """Model findings for one chunk: a list of {"text": str, "type": str}."""
    return detect_with_info(chunk, port=port).entities


def detect_with_info(
    chunk: str, *, port: int = DEFAULT_PORT, transport: httpx.BaseTransport | None = None
) -> DetectResult:
    """Like detect(), plus what the eval needs: valid JSON, attempts, dropped entities, seconds."""
    start = time.perf_counter()
    if not chunk.strip():
        return DetectResult([], True, 0, 0, 0.0)
    system_prompt()  # fail before any request if the prompt can't be loaded
    max_tokens = MAX_TOKENS
    with _client(port, transport) as client:
        for attempt in (1, 2):
            content, finish_reason = _complete(client, chunk, max_tokens)
            parsed = parse_entities(content, chunk)
            if parsed is not None:
                entities, dropped = parsed
                if dropped:
                    log.warning(
                        "detect: dropped %d entities (text not in chunk or unknown type)", dropped
                    )
                return DetectResult(entities, True, attempt, dropped, time.perf_counter() - start)
            log.warning(
                "detect: invalid JSON from model (attempt %d, finish_reason=%s, %d chars)",
                attempt,
                finish_reason,
                len(content),
            )
            if finish_reason == "length":
                max_tokens *= 2
    log.error("detect: invalid JSON twice, no model findings for this chunk")
    return DetectResult([], False, 2, 0, time.perf_counter() - start)


def parse_entities(content: str, chunk: str) -> tuple[list[dict[str, str]], int] | None:
    """Validate a model answer and apply the anti-hallucination guard.

    Returns (entities, dropped count), or None if the answer is not valid JSON in our schema.
    """
    text = _THINK.sub("", content, count=1).strip()
    fenced = _FENCE.match(text)
    if fenced:
        text = fenced.group(1)
    try:
        answer = _Answer.model_validate_json(text)
    except ValidationError:
        return None
    kept: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    dropped = 0
    for entity in answer.entities:
        if entity.type not in MODEL_TYPES or not entity.text.strip() or entity.text not in chunk:
            dropped += 1
            continue
        key = (entity.text, entity.type)
        if key not in seen:
            seen.add(key)
            kept.append({"text": entity.text, "type": entity.type})
    return kept, dropped


def _client(port: int, transport: httpx.BaseTransport | None) -> httpx.Client:
    if not isinstance(port, int) or not 0 < port < 65536:
        raise ValueError(f"invalid port: {port!r}")
    return httpx.Client(
        base_url=f"http://{HOST}:{port}/v1",
        transport=transport,
        trust_env=False,
        follow_redirects=False,
        timeout=TIMEOUT_S,
    )


def _complete(client: httpx.Client, chunk: str, max_tokens: int) -> tuple[str, str | None]:
    body = {
        "model": "local",
        "messages": [
            {"role": "system", "content": system_prompt()},
            {"role": "user", "content": chunk},
        ],
        "temperature": 0,
        "max_tokens": max_tokens,
        "stream": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    try:
        response = client.post("/chat/completions", json=body)
        response.raise_for_status()
        choice = response.json()["choices"][0]
        return choice["message"].get("content") or "", choice.get("finish_reason")
    except httpx.HTTPStatusError as e:
        raise DetectorUnavailable(f"llama-server returned HTTP {e.response.status_code}") from e
    except httpx.HTTPError as e:
        raise DetectorUnavailable(
            f"llama-server on {client.base_url.host}:{client.base_url.port} unreachable: "
            f"{type(e).__name__}"
        ) from e
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as e:
        raise DetectorUnavailable("llama-server returned an unexpected response shape") from e
