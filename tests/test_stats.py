import sys
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from engagement import build

from tofu_redact import cli, stats
from tofu_redact.redact import FileResult


class FakeResult:
    def __init__(self, text: str):
        self.text = text

    def bytes(self) -> bytes:
        return self.text.encode("utf-8")


class FakeSession:
    """Records SQL and returns canned CSV, so tests need no chDB dependency."""

    def __init__(self, path: str):
        self.path = path
        self.queries: list[str] = []
        self.closed = False

    def query(self, sql: str, fmt: str | None = None) -> FakeResult:
        self.queries.append(sql)
        if sql.startswith("SELECT label, detector"):
            return FakeResult("PASSWORD,both,2\nAPI_KEY_TOKEN,regex,1\n")
        if sql.startswith("SELECT result"):
            return FakeResult("denied,1\n")
        return FakeResult("")

    def close(self) -> None:
        self.closed = True


@pytest.fixture
def fake_chdb(monkeypatch):
    monkeypatch.setitem(
        sys.modules,
        "chdb",
        SimpleNamespace(session=SimpleNamespace(Session=FakeSession)),
    )
    return FakeSession


NOW = datetime(2026, 11, 29, 10, 0, 0, tzinfo=UTC)


def test_source_categories():
    assert stats._source_for("client.tfstate") == "tfstate"
    assert stats._source_for("prod.tfvars") == "tfvars"
    assert stats._source_for("main.tf") == "hcl"
    assert stats._source_for("ci.log") == "ci_log"
    assert stats._source_for("notes/ticket.md") == "notes"
    assert stats._source_for("plan/tofu-plan.txt") == "plan"
    assert stats._source_for("apply.log.txt") == "apply"


def test_detector_from_source_counts():
    assert stats._detector({"regex": 3}) == "regex"
    assert stats._detector({"model": 2}) == "model"
    assert stats._detector({"regex": 1, "both": 2}) == "both"
    assert stats._detector({"regex": 1, "model": 1}) == "both"


def test_record_scan_writes_schema_and_metadata_only(fake_chdb):
    session = fake_chdb("fake-stats-dir")
    results = [
        FileResult(
            name="client.tfstate",
            fmt="json",
            output="{}",
            counts={"PASSWORD": 2},
            sources={"regex": 1, "both": 1},
        ),
        FileResult(name="gone.tf", fmt="hcl", output=None, withheld="binary"),
    ]
    assert (
        stats.record_scan(results, run_id="run-1", model_sha="sha-1", now=NOW, session=session)
        == "run-1"
    )
    sql = "\n".join(session.queries)
    assert "CREATE TABLE IF NOT EXISTS tofu.redaction_events" in sql
    assert "CREATE TABLE IF NOT EXISTS tofu.reveal_events" in sql
    insert = next(q for q in session.queries if q.startswith("INSERT INTO tofu.redaction_events"))
    assert insert.count("('run-1'") == 2  # one row per occurrence
    assert "'tfstate'" in insert and "'PASSWORD'" in insert and "'both'" in insert
    assert "gone.tf" not in sql  # withheld files contribute nothing
    assert "2026-11-29 10:00:00.000" in insert


def test_record_scan_escapes_file_names(fake_chdb):
    session = fake_chdb("fake-stats-dir")
    stats.record_scan(
        [FileResult(name="we'ird.tf", fmt="hcl", output="x", counts={"PASSWORD": 1})],
        run_id="r",
        session=session,
    )
    insert = next(q for q in session.queries if q.startswith("INSERT INTO tofu.redaction_events"))
    assert "we\\'ird.tf" in insert


def test_log_reveal_stores_placeholder_not_a_value(fake_chdb):
    session = fake_chdb("fake-stats-dir")
    stats.log_reveal("[PASSWORD_1]", "PASSWORD", "denied", run_id="r", now=NOW, session=session)
    insert = next(q for q in session.queries if q.startswith("INSERT INTO tofu.reveal_events"))
    assert "'[PASSWORD_1]'" in insert and "'denied'" in insert
    with pytest.raises(ValueError):
        stats.log_reveal("[PASSWORD_1]", "PASSWORD", "maybe", session=session)


def test_query_stats_parses_csv(fake_chdb):
    summary = stats.query_stats(session=fake_chdb("fake-stats-dir"))
    assert summary.redactions == [("PASSWORD", "both", 2), ("API_KEY_TOKEN", "regex", 1)]
    assert summary.reveals == [("denied", 1)]
    text = stats.format_summary(summary)
    assert "PASSWORD / both: 2" in text and "denied: 1" in text


def test_query_stats_can_filter_a_run(fake_chdb):
    session = fake_chdb("fake-stats-dir")
    stats.query_stats("run-1", session=session)
    assert all("run_id = 'run-1'" in q for q in session.queries if q.startswith("SELECT"))


def test_cli_stats_needs_no_model(monkeypatch, capsys, tmp_path):
    monkeypatch.setitem(
        sys.modules,
        "chdb",
        SimpleNamespace(session=SimpleNamespace(Session=FakeSession)),
    )
    monkeypatch.setenv("TOFU_STATS_DIR", str(tmp_path / "stats"))
    monkeypatch.setattr(cli, "load_detect", lambda: pytest.fail("stats must not load the model"))
    assert cli.main(["stats"]) == cli.EXIT_OK
    out = capsys.readouterr().out
    assert "PASSWORD / both: 2" in out and "reveal attempts" in out


def test_missing_chdb_reports_fatal_for_stats(monkeypatch, capsys):
    def unavailable():
        raise stats.StatsUnavailable("chDB is not installed")

    monkeypatch.setattr(stats, "_session", unavailable)
    assert cli.main(["stats"]) == cli.EXIT_FATAL
    assert "chDB is not installed" in capsys.readouterr().err


def test_scan_succeeds_without_chdb(tmp_path, monkeypatch, capsys):
    def unavailable(*args, **kwargs):
        raise stats.StatsUnavailable("chDB is not installed")

    monkeypatch.setattr(stats, "record_scan", unavailable)
    monkeypatch.setattr(cli, "load_detect", lambda: (lambda chunk: [], "fake"))
    folder = build(tmp_path / "engagement")
    assert cli.main(["scan", str(folder), "--no-betterleaks"]) == cli.EXIT_OK
    assert "stats not recorded" not in capsys.readouterr().err
