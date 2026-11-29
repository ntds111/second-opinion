import stat
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from engagement import build

from tofu_redact import cli, stats, vault


def _logger(rows):
    return lambda placeholder, label, result: rows.append((placeholder, label, result))


@pytest.fixture
def vault_env(tmp_path, monkeypatch):
    monkeypatch.setenv(vault.VAULT_KEY_ENV, Fernet.generate_key().decode())
    monkeypatch.setenv(vault.VAULT_FILE_ENV, str(tmp_path / "vault.enc"))
    monkeypatch.setenv("VONAGE_API_KEY", "fake-key")
    monkeypatch.setenv("VONAGE_API_SECRET", "fake-secret")
    monkeypatch.setenv("VONAGE_VERIFY_TO", "4915112345678")
    monkeypatch.delenv("TOFU_OFFLINE", raising=False)
    monkeypatch.setattr(vault, "_vonage", None)
    return tmp_path / "vault.enc"


@pytest.fixture
def fake_vonage(monkeypatch):
    calls = []

    def fake_call(method, url, body=None, *, client=None):
        calls.append((method, url, body))
        if url.endswith("/verify") and method == "POST":
            return 200, {"request_id": "req-1"}
        if body and body.get("code") == "123456":
            return 200, {"status": "completed"}
        return 200, {"status": "invalid"}

    module = vault.vonage()  # the shared scripts/check_vonage.py implementation
    monkeypatch.setattr(module, "call", fake_call)
    return calls


def test_vault_file_is_outside_repo(vault_env):
    path = vault.vault_path()
    assert path == vault_env.resolve()
    with pytest.raises(vault.VaultLocked):
        vault.vault_path(Path(vault.REPO_ROOT) / "vault.enc")


def test_save_and_load_are_encrypted_and_merge(vault_env):
    assert vault.save_mapping({"[PASSWORD_1]": "s3cr3t-value"}) == vault_env
    raw = vault_env.read_bytes()
    assert b"s3cr3t-value" not in raw
    assert stat.S_IMODE(vault_env.stat().st_mode) == 0o600
    assert vault.load_mapping() == {"[PASSWORD_1]": "s3cr3t-value"}
    vault.save_mapping({"[PASSWORD_2]": "another-value"})
    assert vault.load_mapping() == {
        "[PASSWORD_1]": "s3cr3t-value",
        "[PASSWORD_2]": "another-value",
    }


def test_missing_key_locks_the_vault(vault_env, monkeypatch):
    monkeypatch.delenv(vault.VAULT_KEY_ENV)
    with pytest.raises(vault.VaultLocked):
        vault.save_mapping({"[PASSWORD_1]": "x"})
    with pytest.raises(vault.VaultLocked):
        vault.load_mapping()


def test_label_for_audit_rows():
    assert vault.label_for("[PASSWORD_1]") == "PASSWORD"
    assert vault.label_for("db-host-2") == "INTERNAL_HOST"
    assert vault.label_for("host-3") == "INTERNAL_HOST"


def test_reveal_granted_logs_and_returns_one_value(vault_env, fake_vonage):
    vault.save_mapping({"[PASSWORD_1]": "s3cr3t-value"})
    rows = []
    assert vault.reveal("[PASSWORD_1]", "123456", logger=_logger(rows)) == "s3cr3t-value"
    assert rows == [("[PASSWORD_1]", "PASSWORD", "granted")]
    assert len(fake_vonage) == 2  # start, then check


def test_reveal_denied_never_returns_the_value(vault_env, fake_vonage):
    vault.save_mapping({"[PASSWORD_1]": "s3cr3t-value"})
    rows = []
    with pytest.raises(vault.VaultDenied):
        vault.reveal("[PASSWORD_1]", "000000", logger=_logger(rows))
    assert rows[-1] == ("[PASSWORD_1]", "PASSWORD", "denied")


def test_reveal_offline_makes_no_vonage_call(vault_env, fake_vonage, monkeypatch):
    monkeypatch.setenv("TOFU_OFFLINE", "1")
    rows = []
    with pytest.raises(vault.VaultLocked):
        vault.reveal("[PASSWORD_1]", "123456", logger=_logger(rows))
    assert rows == [("[PASSWORD_1]", "PASSWORD", "locked_offline")]
    assert fake_vonage == []


def test_cli_reveal_end_to_end(vault_env, fake_vonage, monkeypatch, capsys):
    vault.save_mapping({"[PASSWORD_1]": "s3cr3t-value"})
    monkeypatch.setattr(vault.getpass, "getpass", lambda _: "123456")
    assert cli.main(["reveal", "[PASSWORD_1]"]) == cli.EXIT_OK
    assert capsys.readouterr().out.strip() == "s3cr3t-value"
    assert stats.query_stats().reveals == [("granted", 1)]


def test_scan_writes_encrypted_vault(tmp_path, vault_env, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_detect", lambda: (lambda chunk: [], "fake"))
    folder = build(tmp_path / "engagement")
    assert cli.main(["scan", str(folder), "--no-model", "--no-betterleaks"]) == cli.EXIT_OK
    mapping = vault.load_mapping()
    assert mapping
    original = next(iter(mapping.values()))
    assert original.encode("utf-8") not in vault_env.read_bytes()


def test_scan_without_key_still_succeeds(tmp_path, monkeypatch, vault_env, capsys):
    monkeypatch.delenv(vault.VAULT_KEY_ENV)
    monkeypatch.setattr(cli, "load_detect", lambda: (lambda chunk: [], "fake"))
    folder = build(tmp_path / "engagement")
    assert cli.main(["scan", str(folder), "--no-model", "--no-betterleaks"]) == cli.EXIT_OK
    assert "vault not written" not in capsys.readouterr().err
