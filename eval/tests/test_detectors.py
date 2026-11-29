# ruff: noqa: S101, S108 - pytest assertions and a deliberately unused fake path
"""Detector wiring: the Betterleaks CLI call and its report parsing (no real scanner needed)."""

import json
import subprocess

from detectors import BetterleaksDetector

# Built at runtime: gitleaks must not see a shaped token in the source or the bytecode.
TOKEN = "ghp_" + str(123456789012345678901234567890123456)


def test_betterleaks_uses_the_1_10_json_report_flags(monkeypatch):
    """Regression: --silent/--output do not exist in Betterleaks 1.10.1."""
    calls = {}

    def fake_run(cmd, **kwargs):
        calls["cmd"], calls["kwargs"] = cmd, kwargs
        return subprocess.CompletedProcess(
            cmd, 1, json.dumps([{"RuleID": "github-pat", "Secret": TOKEN, "Match": TOKEN}]), ""
        )

    monkeypatch.setattr("detectors.subprocess.run", fake_run)
    monkeypatch.setenv("GITLEAKS_CONFIG", "/tmp/must-not-be-loaded")
    monkeypatch.setenv("BETTERLEAKS_CONFIG", "/tmp/must-not-be-loaded")
    detector = BetterleaksDetector()
    detector.bin = "/opt/homebrew/bin/betterleaks"  # the test must not depend on the install

    prediction = detector.predict(TOKEN)

    assert prediction.entities == [{"text": TOKEN, "type": "API_KEY_TOKEN"}]
    assert calls["cmd"] == [
        "/opt/homebrew/bin/betterleaks",
        "stdin",
        "--no-banner",
        "--log-level",
        "error",
        "--report-format",
        "json",
        "--report-path",
        "-",
    ]
    assert calls["kwargs"]["input"] == TOKEN
    assert "GITLEAKS_CONFIG" not in calls["kwargs"]["env"]
    assert "BETTERLEAKS_CONFIG" not in calls["kwargs"]["env"]
