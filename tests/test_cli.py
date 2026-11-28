import io
import json
from pathlib import Path

from tofu_redact.cli import main, scan_directory


def test_scan_directory_redacts_files_and_never_modifies_source(tmp_path: Path):
    eng = tmp_path / "engagement"
    (eng / "notes").mkdir(parents=True)
    (eng / "client.tfstate").write_text(
        json.dumps(
            {
                "version": 4,
                "resources": [
                    {
                        "type": "aws_db_instance",
                        "instances": [
                            {
                                "attributes": {"password": "TfstateSecretDemo!9"},
                                "sensitive_attributes": [
                                    [{"type": "get_attr", "value": "password"}]
                                ],
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (eng / "prod.tfvars").write_text(
        'dsn = "postgres://svc:DemoPass123@10.0.2.5:5432/app"\n',
        encoding="utf-8",
    )
    (eng / "notes" / "ticket.md").write_text(
        "CI PAT: ghp_fakeTokenDemo000000000000000001\n",
        encoding="utf-8",
    )

    out_dir, session = scan_directory(eng, use_model=False, use_betterleaks=False)
    assert out_dir == tmp_path / "engagement.redacted"
    assert "TfstateSecretDemo!9" not in (out_dir / "client.tfstate").read_text(encoding="utf-8")
    assert "DemoPass123" not in (out_dir / "prod.tfvars").read_text(encoding="utf-8")
    assert "ghp_fakeTokenDemo000000000000000001" not in (out_dir / "notes" / "ticket.md").read_text(
        encoding="utf-8"
    )
    # Source untouched
    assert "TfstateSecretDemo!9" in (eng / "client.tfstate").read_text(encoding="utf-8")
    assert sum(sum(c.values()) for c in session.findings_by_file.values()) >= 3


def test_cli_scan_and_stdin_do_not_leak_secrets_in_stderr(
    tmp_path: Path, capsys, monkeypatch
):
    eng = tmp_path / "demo"
    eng.mkdir()
    (eng / "ci.log").write_text(
        "Error: failed with AKIAIOSFODNN7EXAMPLE\n",
        encoding="utf-8",
    )
    rc = main(["scan", str(eng), "--no-model", "--no-betterleaks"])
    assert rc == 0
    captured = capsys.readouterr()
    assert "AKIAIOSFODNN7EXAMPLE" not in captured.err
    assert "API_KEY_TOKEN=1" in captured.err

    monkeypatch.setattr("sys.stdin", io.StringIO('secret_key = "MySuperFakeSecret99"\n'))
    rc2 = main(["--no-model", "--no-betterleaks"])
    assert rc2 == 0
    captured2 = capsys.readouterr()
    assert "MySuperFakeSecret99" not in captured2.out
    assert "MySuperFakeSecret99" not in captured2.err
    assert "[API_KEY_TOKEN_1]" in captured2.out
