import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.run_eval import main as eval_main
from tofu_redact.detect import detect, detect_with_meta


def test_detect_refuses_non_localhost_url():
    with pytest.raises(ValueError, match="offline-only"):
        detect("db_auth = 'x'", base_url="https://api.openai.com/v1/chat/completions")


def test_detect_anti_hallucination_and_retry_on_bad_json():
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "not valid json {{"}}]},
            )
        payload = {
            "entities": [
                {"text": "Summer2024!", "type": "PASSWORD"},
                {"text": "hallucinated-secret", "type": "PASSWORD"},
                {"text": "ami-0c55b159", "type": "INVALID_TYPE"},
            ]
        }
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": f"```json\n{json.dumps(payload)}\n```"}}]},
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    chunk = 'db_auth = "Summer2024!"\nami = "ami-0c55b159"\n'
    ents, valid = detect_with_meta(chunk, client=client)

    assert calls == 2
    assert valid is True
    assert ents == [{"text": "Summer2024!", "type": "PASSWORD"}]


def test_detect_fails_safe_to_empty_after_double_error(capsys):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '{"entities": [{"text": "SECRET_VAL_99", "label": "PASSWORD"}]}'
                        }
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    ents, valid = detect_with_meta('db_auth = "SECRET_VAL_99"', client=client)
    assert valid is False
    assert ents == []
    captured = capsys.readouterr()
    assert "SECRET_VAL_99" not in captured.err


def test_run_eval_writes_results_and_errors_on_fixtures(tmp_path: Path):
    rc = eval_main(
        [
            "--test-file",
            "eval/fixtures/sample_test.jsonl",
            "--meta-file",
            "eval/fixtures/sample_test.meta.jsonl",
            "--detectors",
            "regex,betterleaks",
            "--out-dir",
            str(tmp_path),
        ]
    )
    assert rc == 0
    assert (tmp_path / "results.md").is_file()
    assert (tmp_path / "results.csv").is_file()
    assert (tmp_path / "errors.md").is_file()
    md = (tmp_path / "results.md").read_text(encoding="utf-8")
    assert "| **regex** |" in md
    assert "| **betterleaks** |" in md
