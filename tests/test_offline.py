"""Hard rule 1 (PLAN.md section 3): the redaction path runs fully offline."""

import ast
import socket
from pathlib import Path

from engagement import build

from tofu_redact import cli

SRC = Path(__file__).resolve().parent.parent / "src" / "tofu_redact"
# detect.py talks to 127.0.0.1 only (agent C); vault.py and stats.py are allowed online later.
NOT_PIPELINE = {"detect.py", "vault.py", "stats.py"}
NETWORK_MODULES = {
    "socket", "ssl", "http", "urllib", "httpx", "requests", "aiohttp", "ftplib", "smtplib",
    "telnetlib", "websocket", "websockets", "asyncio", "xmlrpc",
}  # fmt: skip


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text())
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def test_pipeline_files_import_no_network_modules():
    files = [p for p in SRC.glob("*.py") if p.name not in NOT_PIPELINE]
    assert len(files) >= 7
    for path in files:
        assert not (_imports(path) & NETWORK_MODULES), path.name


def test_scan_runs_with_the_network_blocked(tmp_path, monkeypatch):
    attempts: list[object] = []

    def blocked(*args, **kwargs):
        attempts.append(args)
        raise OSError("network blocked by test")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    monkeypatch.setattr(cli, "load_detect", lambda: (lambda chunk: [], "fake"))
    engagement = build(tmp_path / "engagement")
    assert cli.main(["scan", str(engagement)]) == cli.EXIT_OK
    assert attempts == []
