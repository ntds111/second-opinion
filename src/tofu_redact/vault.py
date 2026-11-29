"""Encrypted placeholder map and Vonage-gated `tofu-redact reveal`.

PLAN.md section 4/9: the mapping {placeholder: original} is written to a local Fernet-encrypted
file outside the repo, and every reveal attempt is logged to ClickHouse as granted/denied/
locked_offline. This is the only module that may go online; without Vonage keys (or with
TOFU_OFFLINE=1) reveal stays locked. Vonage API calls come from scripts/check_vonage.py.
"""

from __future__ import annotations

import getpass
import importlib.util
import json
import os
import re
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path
from types import ModuleType
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from tofu_redact import stats

VAULT_KEY_ENV = "TOFU_VAULT_KEY"  # Fernet key, generated once and kept only in .env
VAULT_FILE_ENV = "TOFU_VAULT_FILE"  # absolute path outside the repo
DEFAULT_VAULT_FILE = Path.home() / ".local" / "share" / "tofu-redact" / "vault.enc"
REPO_ROOT = Path(__file__).resolve().parents[2]
_VONAGE_SCRIPT = REPO_ROOT / "scripts" / "check_vonage.py"

LogReveal = Callable[[str, str, str], None]
_vonage: ModuleType | None = None


class VaultError(RuntimeError):
    """Base class: nothing original is printed when one of these is raised."""


class VaultLocked(VaultError):
    """No key, offline, or Vonage unreachable: the mapping stays locked."""


class VaultDenied(VaultError):
    """Vonage rejected the code."""


class VaultNotFound(VaultError):
    """The placeholder is not in the encrypted mapping."""


def vonage() -> ModuleType:
    """Load the shared Vonage implementation once. Tests replace the module's `call`."""
    global _vonage
    if _vonage is None:
        spec = importlib.util.spec_from_file_location("tofu_check_vonage", _VONAGE_SCRIPT)
        if spec is None or spec.loader is None:
            raise VaultLocked(f"cannot load the Vonage helper: {_VONAGE_SCRIPT}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _vonage = module
    return _vonage


def vault_path(path: str | Path | None = None) -> Path:
    """Resolve the vault file, refusing any path inside the repository."""
    raw = path if path is not None else os.environ.get(VAULT_FILE_ENV, str(DEFAULT_VAULT_FILE))
    result = Path(raw).expanduser().resolve()
    try:
        result.relative_to(REPO_ROOT)
    except ValueError:
        return result
    raise VaultLocked("the vault file must live outside the repository")


def _fernet(key: str | None = None) -> Fernet:
    raw = key if key is not None else os.environ.get(VAULT_KEY_ENV, "")
    if not raw:
        raise VaultLocked(f"{VAULT_KEY_ENV} is missing; the vault is locked")
    try:
        return Fernet(raw.encode("utf-8"))
    except (ValueError, TypeError) as e:
        raise VaultLocked(f"{VAULT_KEY_ENV} is not a valid Fernet key") from e


def _read(path: Path, fernet: Fernet) -> dict[str, str]:
    try:
        blob = path.read_bytes()
    except FileNotFoundError:
        return {}
    try:
        data = json.loads(fernet.decrypt(blob))
    except InvalidToken as e:
        raise VaultLocked("vault file cannot be decrypted with this key") from e
    except (ValueError, UnicodeDecodeError) as e:
        raise VaultLocked("vault file is corrupt") from e
    if (
        not isinstance(data, dict)
        or data.get("version") != 1
        or not isinstance(data.get("entries"), dict)
    ):
        raise VaultLocked("vault file has an unknown format")
    return {str(k): str(v) for k, v in data["entries"].items()}


def save_mapping(
    mapping: Mapping[str, str], *, path: str | Path | None = None, key: str | None = None
) -> Path | None:
    """Merge and encrypt the run's placeholders. Never stores plaintext in the repo."""
    if not mapping:
        return None
    target = vault_path(path)
    fernet = _fernet(key)
    entries = _read(target, fernet)
    entries.update({str(k): str(v) for k, v in mapping.items()})
    payload = json.dumps({"version": 1, "entries": entries}, sort_keys=True).encode("utf-8")
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, name = tempfile.mkstemp(prefix=target.name + ".", dir=target.parent)  # mode 0600
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(fernet.encrypt(payload))
        os.replace(tmp, target)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    return target


def load_mapping(*, path: str | Path | None = None, key: str | None = None) -> dict[str, str]:
    """Decrypt the mapping. Raises VaultLocked instead of returning partial data."""
    return _read(vault_path(path), _fernet(key))


def label_for(placeholder: str) -> str:
    """Recover the label from [PASSWORD_1] or db-host-1, for the audit row only."""
    name = placeholder.strip()
    if name.startswith("[") and name.endswith("]"):
        name = name[1:-1]
    if re.fullmatch(r"(?:[a-z]+-)?host-\d+", name, re.IGNORECASE):
        return "INTERNAL_HOST"
    m = re.match(r"^(.*?)_\d+$", name)
    return (m.group(1) if m else name).upper() or "UNKNOWN"


def _offline() -> bool:
    if os.environ.get("TOFU_OFFLINE", "").lower() in {"1", "true", "yes"}:
        return True
    return not (os.environ.get("VONAGE_API_KEY") and os.environ.get("VONAGE_API_SECRET"))


def reveal(
    placeholder: str,
    code: str | None = None,
    *,
    path: str | Path | None = None,
    key: str | None = None,
    logger: LogReveal | None = None,
    client: Any = None,
) -> str:
    """Verify a Vonage code, then return one original value. Logs every attempt.

    `logger(placeholder, label, result)` defaults to stats.log_reveal; the CLI wraps it so a
    missing ClickHouse never blocks reveal. `client` is an httpx client, for a fake transport.
    """
    log = logger or stats.log_reveal
    label = label_for(placeholder)
    if _offline():
        log(placeholder, label, "locked_offline")
        raise VaultLocked("offline: reveal is locked (Vonage needs keys and a connection)")
    try:
        entries = load_mapping(path=path, key=key)
    except VaultLocked:
        log(placeholder, label, "locked_offline")
        raise
    if placeholder not in entries:
        log(placeholder, label, "denied")
        raise VaultNotFound("placeholder is not in the vault")

    try:
        to = vonage().normalize_number(os.environ["VONAGE_VERIFY_TO"])
    except (KeyError, ValueError) as e:
        log(placeholder, label, "locked_offline")
        raise VaultLocked("VONAGE_VERIFY_TO is missing or invalid in .env") from e
    status, data = vonage().start_verify(to, client=client)
    if status not in (200, 202) or "request_id" not in data:
        log(placeholder, label, "locked_offline")
        raise VaultLocked("Vonage could not start verification: " + vonage().explain(status, data))

    supplied = code if code is not None else getpass.getpass("Vonage code: ")
    status, data = vonage().check_verify(str(data["request_id"]), supplied.strip(), client=client)
    if status == 200 and data.get("status") == "completed":
        log(placeholder, label, "granted")
        return entries[placeholder]
    log(placeholder, label, "denied")
    raise VaultDenied("Vonage code rejected; nothing was revealed")
