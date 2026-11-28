import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from engagement import (
    DB_HOST,
    GITHUB_PAT,
    INJECTION,
    REGEX_SECRETS,
    TICKET_SENTENCE_PW,
    build,
    tfstate,
)

from tofu_redact import cli
from tofu_redact.regions import code_outside, hcl_regions

INPUT_FILES = {"main.tf", "prod.tfvars", "ci.log", "notes/ticket.md", "client.tfstate"}


def _files(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): p.read_text() for p in root.rglob("*") if p.is_file()}


def _stub(monkeypatch, detect=None):
    """Use a fake model step, so tests never depend on detect.py or llama-server."""
    fn = detect or (lambda chunk: [])
    monkeypatch.setattr(cli, "load_detect", lambda: (fn, "fake"))


def _run(args: list[str]) -> int:
    return cli.main([*args, "--no-betterleaks"])


@pytest.fixture
def engagement(tmp_path: Path) -> Path:
    return build(tmp_path / "engagement")


def test_scan_writes_a_redacted_copy(engagement, monkeypatch, capsys):
    _stub(monkeypatch)
    assert _run(["scan", str(engagement)]) == cli.EXIT_OK
    out = engagement.with_name("engagement.redacted")
    files = _files(out)
    assert set(files) == INPUT_FILES | {cli.MARKER}
    for name, text in files.items():
        for secret in REGEX_SECRETS:
            assert secret not in text, (name, "leaked")
    json.loads(files["client.tfstate"])
    for name in ("main.tf", "prod.tfvars"):
        original = (engagement / name).read_text().replace("​", "")
        assert code_outside(files[name], hcl_regions(files[name])) == code_outside(
            original, hcl_regions(original)
        )
    assert "​" not in files["main.tf"]
    err = capsys.readouterr().err
    assert "redacted copy:" in err and "hidden unicode stripped ×1" in err
    for secret in REGEX_SECRETS:
        assert secret not in err


def test_scan_with_the_model_also_catches_context_findings(engagement, monkeypatch):
    entities = [
        (INJECTION, "PROMPT_INJECTION"),
        (DB_HOST, "INTERNAL_HOST"),
        (TICKET_SENTENCE_PW, "PASSWORD"),
    ]
    _stub(monkeypatch, lambda chunk: [{"text": t, "type": ty} for t, ty in entities if t in chunk])
    assert _run(["scan", str(engagement)]) == cli.EXIT_OK
    files = _files(engagement.with_name("engagement.redacted"))
    for name, text in files.items():
        for secret in [*REGEX_SECRETS, INJECTION, DB_HOST, TICKET_SENTENCE_PW]:
            assert secret not in text, (name, "leaked")
    assert "[PROMPT_INJECTION_1]" in files["main.tf"]
    assert "db-host-1" in files["notes/ticket.md"] and "db-host-1" in files["client.tfstate"]


def test_model_failure_masks_and_exits_2(engagement, monkeypatch, capsys):
    def broken(chunk):
        raise ConnectionError("llama-server down")

    _stub(monkeypatch, broken)
    assert _run(["scan", str(engagement)]) == cli.EXIT_PARTIAL
    files = _files(engagement.with_name("engagement.redacted"))
    assert TICKET_SENTENCE_PW not in files["notes/ticket.md"]
    json.loads(files["client.tfstate"])
    assert "model failed on" in capsys.readouterr().err


def test_git_symlinks_and_binaries_are_not_copied(engagement, tmp_path, monkeypatch, capsys):
    _stub(monkeypatch)
    (engagement / ".git").mkdir()
    (engagement / ".git" / "config").write_text(f"url = https://x:{GITHUB_PAT}@github.com/a/b\n")
    outside = tmp_path / "outside.txt"
    outside.write_text("not part of the engagement\n")
    (engagement / "link.txt").symlink_to(outside)
    (engagement / "linked-dir").symlink_to(tmp_path, target_is_directory=True)
    (engagement / "logo.png").write_bytes(b"\x89PNG\x00\x00binary")
    (engagement / "latin1.txt").write_bytes("caf\xe9".encode("latin-1"))
    assert _run(["scan", str(engagement)]) == cli.EXIT_PARTIAL
    files = _files(engagement.with_name("engagement.redacted"))
    assert set(files) == INPUT_FILES | {cli.MARKER}
    lines = {
        ln.split()[0]: ln for ln in capsys.readouterr().err.splitlines() if ln.startswith("  ")
    }
    assert lines["logo.png"].endswith("WITHHELD (binary)")
    assert lines["latin1.txt"].endswith("WITHHELD (not UTF-8 text)")
    assert lines["link.txt"].endswith("skipped (symlink, not followed)")
    assert lines["linked-dir"].endswith("skipped (symlink, not followed)")
    assert lines[".git/"].endswith("skipped (git metadata)")


def test_existing_output_needs_force_and_our_marker(engagement, monkeypatch):
    _stub(monkeypatch)
    out = engagement.with_name("engagement.redacted")
    assert _run(["scan", str(engagement)]) == cli.EXIT_OK
    assert _run(["scan", str(engagement)]) == cli.EXIT_FATAL
    (out / "stale.txt").write_text("old")
    assert _run(["scan", str(engagement), "--force"]) == cli.EXIT_OK
    assert not (out / "stale.txt").exists()
    assert not [p for p in out.parent.iterdir() if p.name.startswith(".engagement")]  # no temp dirs

    foreign = engagement.with_name("other.redacted")
    foreign.mkdir()
    (foreign / "keep.txt").write_text("mine")
    other = build(engagement.with_name("other"))
    assert _run(["scan", str(other), "--force"]) == cli.EXIT_FATAL
    assert (foreign / "keep.txt").read_text() == "mine"


def test_no_model_before_the_subcommand_is_honoured(engagement, monkeypatch):
    def fail():
        raise AssertionError("model step must not load with --no-model")

    monkeypatch.setattr(cli, "load_detect", fail)
    assert _run(["--no-model", "scan", str(engagement)]) == cli.EXIT_OK


def test_scan_of_a_missing_dir_is_fatal(tmp_path):
    assert _run(["scan", str(tmp_path / "nope"), "--no-model"]) == cli.EXIT_FATAL


def _stdin(data: bytes, cwd: Path) -> subprocess.CompletedProcess[bytes]:
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    return subprocess.run(
        [sys.executable, "-m", "tofu_redact.cli", "--no-model", "--no-betterleaks"],
        input=data,
        capture_output=True,
        cwd=cwd,
        env=env,
        check=False,
        timeout=60,
    )


def test_stdin_state_pull_to_stdout(tmp_path):
    proc = _stdin(json.dumps(tfstate(), indent=2).encode(), tmp_path)
    assert proc.returncode == 0
    out = proc.stdout.decode()
    data = json.loads(out)
    assert data["outputs"]["db_password"]["value"] == "[PASSWORD_1]"
    for secret in REGEX_SECRETS:
        assert secret not in out and secret not in proc.stderr.decode()


def test_stdin_plan_output(tmp_path):
    plan = (
        "  # aws_db_instance.app will be updated in-place\n"
        '  ~ resource "aws_db_instance" "app" {\n'
        "      ~ password = (sensitive value)\n"
        f'        url      = "postgres://app:{TICKET_SENTENCE_PW}@{DB_HOST}/app"\n'
        "    }\n"
    )
    proc = _stdin(plan.encode(), tmp_path)
    assert proc.returncode == 0
    out = proc.stdout.decode()
    assert TICKET_SENTENCE_PW not in out and "[CONNECTION_STRING_1]" in out
    assert "(sensitive value)" in out


def test_stdin_binary_input_writes_nothing(tmp_path):
    proc = _stdin(b"\x00\x01binary", tmp_path)
    assert proc.returncode == cli.EXIT_FATAL and proc.stdout == b""
