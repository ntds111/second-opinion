import pytest


@pytest.fixture(autouse=True)
def _isolated_stats(monkeypatch, tmp_path):
    """Keep every test's ClickHouse database inside the test's temp directory."""
    monkeypatch.setenv("TOFU_STATS_DIR", str(tmp_path / "stats"))
