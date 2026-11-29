"""Checks against the real Betterleaks binary, when it is installed locally."""

import shutil

import pytest

from tofu_redact.betterleaks import load

# Split so the fake token is never present as one contiguous string in the source (gitleaks).
FAKE_TOKEN = "sk_live_" + "1234567890" + "abcdefghijklmnop"
REAL_BINARY = shutil.which("betterleaks")


@pytest.mark.skipif(REAL_BINARY is None, reason="betterleaks binary not installed")
def test_real_binary_finds_and_parses_a_secret():
    scan, status = load()
    assert status == "on"
    assert scan is not None
    assert any(
        secret == FAKE_TOKEN and rule == "stripe-access-token"
        for secret, rule in scan(f"token = {FAKE_TOKEN}\n")
    )


@pytest.mark.skipif(REAL_BINARY is None, reason="betterleaks binary not installed")
def test_real_binary_reports_no_findings_on_clean_text():
    scan, status = load()
    assert status == "on"
    assert scan is not None
    assert scan("this line has no credentials in it\n") == []
