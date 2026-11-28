"""Central evaluation configuration (model IDs, local endpoints, paths)."""

from pathlib import Path

# Gemini cloud upper-bound baseline (AGENTS.md rule 6; clearly marked 'not offline' in reports)
GEMINI_PRIMARY_MODEL = "gemini-4-carbon"
GEMINI_FALLBACK_MODEL = "gemini-4-hydrogen"

# Local llama-server OpenAI-compatible endpoints (127.0.0.1 only)
LOCAL_FINETUNED_URL = "http://127.0.0.1:8080/v1/chat/completions"
LOCAL_BASE_URL = "http://127.0.0.1:8081/v1/chat/completions"

DEFAULT_TEST_FILE = Path("data/test-shashwat.jsonl")
DEFAULT_META_FILE = Path("data/test-shashwat.meta.jsonl")
FALLBACK_FIXTURE_TEST_FILE = Path("eval/fixtures/sample_test.jsonl")
FALLBACK_FIXTURE_META_FILE = Path("eval/fixtures/sample_test.meta.jsonl")
