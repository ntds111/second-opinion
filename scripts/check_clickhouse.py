"""Offline check that ClickHouse (chDB, embedded in-process) works on this laptop.

Run: just check-clickhouse
Creates the PLAN.md section 9 table in a temporary directory, writes one fake row, reads it back.
No network, no server, no credentials. Never stores secret values: only labels and counts.
"""

import tempfile

import chdb
from chdb import session

print("chDB engine:", chdb.query("SELECT version()", "CSV").bytes().decode().strip())

with tempfile.TemporaryDirectory() as path:
    s = session.Session(path)
    s.query("CREATE DATABASE IF NOT EXISTS tofu")
    s.query(
        """
        CREATE TABLE IF NOT EXISTS tofu.redaction_events (
          run_id String, ts DateTime64(3), source LowCardinality(String), file String,
          label LowCardinality(String), detector LowCardinality(String),
          chunk_ms UInt32, model_sha String
        ) ENGINE = MergeTree ORDER BY (ts, run_id)
        """
    )
    s.query(
        "INSERT INTO tofu.redaction_events VALUES "
        "('check-1', now64(3), 'tfstate', 'client.tfstate', 'PASSWORD', 'model', 42, 'none')"
    )
    out = s.query(
        "SELECT label, detector, count() FROM tofu.redaction_events GROUP BY label, detector", "CSV"
    )
    print("query result:", out.bytes().decode().strip())
    s.close()

print("ClickHouse OK: table created, row written and read back, fully offline.")
