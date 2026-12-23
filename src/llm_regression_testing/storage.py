"""SQLite (and optional Postgres) storage plus a small history API."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Protocol

from llm_regression_testing.models import RunResult


class HistoryStore(Protocol):
    def save_run(self, run: RunResult) -> None: ...

    def get_run(self, run_id: str) -> RunResult | None: ...

    def list_runs(self, suite_name: str | None = None, limit: int = 50) -> list[dict[str, Any]]: ...

    def latest_run(self, suite_name: str) -> RunResult | None: ...


SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    suite_name TEXT NOT NULL,
    suite_version TEXT NOT NULL,
    dataset_hash TEXT NOT NULL,
    git_sha TEXT NOT NULL,
    model TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    adapter TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    pass_rate REAL NOT NULL,
    payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_runs_suite_started ON runs (suite_name, started_at);
"""


class SqliteStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def save_run(self, run: RunResult) -> None:
        payload = run.model_dump_json()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO runs (
                    run_id, suite_name, suite_version, dataset_hash, git_sha, model,
                    prompt_version, adapter, started_at, finished_at, pass_rate, payload
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run.metadata.run_id,
                    run.metadata.suite_name,
                    run.metadata.suite_version,
                    run.metadata.dataset_hash,
                    run.metadata.git_sha,
                    run.metadata.model,
                    run.metadata.prompt_version,
                    run.metadata.adapter,
                    run.metadata.started_at.isoformat(),
                    run.metadata.finished_at.isoformat() if run.metadata.finished_at else None,
                    run.aggregates.pass_rate,
                    payload,
                ),
            )

    def get_run(self, run_id: str) -> RunResult | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        if row is None:
            return None
        return RunResult.model_validate_json(row["payload"])

    def list_runs(self, suite_name: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        query = (
            "SELECT run_id, suite_name, suite_version, git_sha, model, prompt_version, "
            "adapter, started_at, pass_rate FROM runs"
        )
        params: list[Any] = []
        if suite_name:
            query += " WHERE suite_name = ?"
            params.append(suite_name)
        query += " ORDER BY started_at DESC LIMIT ?"
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def latest_run(self, suite_name: str) -> RunResult | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM runs WHERE suite_name = ? ORDER BY started_at DESC LIMIT 1",
                (suite_name,),
            ).fetchone()
        if row is None:
            return None
        return RunResult.model_validate_json(row["payload"])


class PostgresStore:
    """Optional Postgres backend. Requires the postgres extra."""

    def __init__(self, dsn: str) -> None:
        try:
            import psycopg
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("install llm-regression-testing[postgres] to use Postgres") from exc
        self._psycopg = psycopg
        self.dsn = dsn
        with self._connect() as conn:
            conn.execute(SCHEMA.replace("REAL", "DOUBLE PRECISION"))
            conn.commit()

    def _connect(self) -> Any:
        return self._psycopg.connect(self.dsn)

    def save_run(self, run: RunResult) -> None:
        payload = run.model_dump_json()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO runs (
                    run_id, suite_name, suite_version, dataset_hash, git_sha, model,
                    prompt_version, adapter, started_at, finished_at, pass_rate, payload
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (run_id) DO UPDATE SET payload = EXCLUDED.payload
                """,
                (
                    run.metadata.run_id,
                    run.metadata.suite_name,
                    run.metadata.suite_version,
                    run.metadata.dataset_hash,
                    run.metadata.git_sha,
                    run.metadata.model,
                    run.metadata.prompt_version,
                    run.metadata.adapter,
                    run.metadata.started_at.isoformat(),
                    run.metadata.finished_at.isoformat() if run.metadata.finished_at else None,
                    run.aggregates.pass_rate,
                    payload,
                ),
            )
            conn.commit()

    def get_run(self, run_id: str) -> RunResult | None:
        with self._connect() as conn:
            row = conn.execute("SELECT payload FROM runs WHERE run_id = %s", (run_id,)).fetchone()
        if row is None:
            return None
        payload = row[0]
        if isinstance(payload, dict):
            return RunResult.model_validate(payload)
        return RunResult.model_validate_json(payload)

    def list_runs(self, suite_name: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        query = (
            "SELECT run_id, suite_name, suite_version, git_sha, model, prompt_version, "
            "adapter, started_at, pass_rate FROM runs"
        )
        params: list[Any] = []
        if suite_name:
            query += " WHERE suite_name = %s"
            params.append(suite_name)
        query += " ORDER BY started_at DESC LIMIT %s"
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        keys = [
            "run_id",
            "suite_name",
            "suite_version",
            "git_sha",
            "model",
            "prompt_version",
            "adapter",
            "started_at",
            "pass_rate",
        ]
        return [dict(zip(keys, row, strict=True)) for row in rows]

    def latest_run(self, suite_name: str) -> RunResult | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM runs WHERE suite_name = %s ORDER BY started_at DESC LIMIT 1",
                (suite_name,),
            ).fetchone()
        if row is None:
            return None
        payload = row[0]
        if isinstance(payload, dict):
            return RunResult.model_validate(payload)
        return RunResult.model_validate_json(payload)


def open_store(url: str) -> HistoryStore:
    if url.startswith("postgres"):
        return PostgresStore(url)
    path = url.removeprefix("sqlite:///") if url.startswith("sqlite:///") else url
    return SqliteStore(path)


def export_run_json(run: RunResult, path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(run.model_dump_json(indent=2) + "\n", encoding="utf-8")


def load_run_json(path: str | Path) -> RunResult:
    return RunResult.model_validate_json(Path(path).read_text(encoding="utf-8"))


def export_history_index(
    store: HistoryStore, path: str | Path, suite_name: str | None = None
) -> None:
    rows = store.list_runs(suite_name=suite_name, limit=500)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
