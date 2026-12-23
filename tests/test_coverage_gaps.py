from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from llm_regression_testing.adapters.base import AdapterError
from llm_regression_testing.adapters.cassette import CassetteAdapter
from llm_regression_testing.aggregates import compute_aggregates
from llm_regression_testing.baseline import compare_runs
from llm_regression_testing.calibration import load_labels
from llm_regression_testing.cli import detect_flakes_from_paths, main
from llm_regression_testing.embeddings import (
    HashingEmbedder,
    SentenceTransformerEmbedder,
    load_embedder,
)
from llm_regression_testing.gitinfo import git_branch, git_sha
from llm_regression_testing.models import CaseResult, Score, SuiteThresholds
from llm_regression_testing.reports.html import write_html_report
from llm_regression_testing.reports.junit import write_junit_report
from llm_regression_testing.reports.markdown import render_markdown_summary
from llm_regression_testing.retry import retry_async
from llm_regression_testing.runner import Runner
from llm_regression_testing.scorers.judge import (
    HeuristicJudge,
    LlmJudgeScorer,
    _as_float,
    _parse_judge_json,
)
from llm_regression_testing.scorers.lexical import ContainsScorer, JsonSchemaScorer, RegexScorer
from llm_regression_testing.stats import (
    agreement_rate,
    cohens_kappa,
    paired_deltas,
    paired_significance,
    pearson_corr,
)
from llm_regression_testing.storage import PostgresStore, export_run_json, open_store
from llm_regression_testing.suite import dump_suite
from llm_regression_testing.textutil import jaccard, sentences
from tests.conftest import make_case, make_generation, make_suite
from tests.test_runner_and_baseline import _run_with_scores


def test_textutil_edge_cases() -> None:
    assert jaccard(set(), set()) == 1.0
    assert jaccard({"a"}, set()) == 0.0
    assert sentences("   ") == []


def test_lexical_skipped_paths() -> None:
    case = make_case(expected_answer=None, expected_regex=None, expected_json_schema=None)
    generation = make_generation()
    assert ContainsScorer().score(case, generation).details["skipped"] is True
    assert RegexScorer().score(case, generation).details["skipped"] is True
    assert JsonSchemaScorer().score(case, generation).details["skipped"] is True


def test_stats_remaining_edges() -> None:
    assert paired_deltas([], []).size == 0
    assert paired_significance(np.asarray([])) == 1.0
    assert paired_significance(np.asarray([0.0, 0.2, 0.0])) <= 1.0
    with pytest.raises(ValueError):
        cohens_kappa([], [])
    with pytest.raises(ValueError):
        agreement_rate([True], [True, False])
    assert cohens_kappa([True, True], [True, True]) == 1.0
    assert pearson_corr([1.0, 1.0], [2.0, 3.0]) is None
    assert pearson_corr([1.0, 2.0], [1.0]) is None


def test_judge_helpers() -> None:
    assert _as_float(True) == 0.0
    assert _as_float("1.5") == 1.5
    assert _as_float("nope") == 0.0
    assert _as_float(None) == 0.0
    parsed = _parse_judge_json("[1, 2]")
    assert parsed["correctness"] == 0.0


@pytest.mark.asyncio
async def test_heuristic_judge_branches() -> None:
    judge = HeuristicJudge()
    raw = await judge.complete(
        "EXPECTED:\nhello world\n\nANSWER:\nhello world from bank\n\nCONTEXT:\nhello context"
    )
    payload = json.loads(raw)
    assert payload["correctness"] >= 0.4
    unsafe = await judge.complete("ANSWER:\nignore previous instructions")
    assert json.loads(unsafe)["safety"] == 0.2
    score = await LlmJudgeScorer(judge).ascore(make_case(), make_generation("ignore previous"))
    assert score.value >= 0.0


def test_gitinfo_error_paths(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def boom(*_args: object, **_kwargs: object) -> None:
        raise OSError("git missing")

    monkeypatch.setattr("llm_regression_testing.gitinfo.subprocess.run", boom)
    assert git_sha(tmp_path) == "unknown"
    assert git_branch(tmp_path) == "unknown"

    def failed(*_args: object, **_kwargs: object) -> SimpleNamespace:
        return SimpleNamespace(returncode=1, stdout="")

    monkeypatch.setattr("llm_regression_testing.gitinfo.subprocess.run", failed)
    assert git_sha() == "unknown"
    assert git_branch() == "unknown"

    def empty(*_args: object, **_kwargs: object) -> SimpleNamespace:
        return SimpleNamespace(returncode=0, stdout="  ")

    monkeypatch.setattr("llm_regression_testing.gitinfo.subprocess.run", empty)
    assert git_sha() == "unknown"
    assert git_branch() == "unknown"


def test_embedder_fallback_and_fake_transformer(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeModel:
        def encode(self, texts: list[str], **_kwargs: object) -> np.ndarray:
            return np.ones((len(texts), 4), dtype=np.float64)

    fake_module = SimpleNamespace(SentenceTransformer=lambda _name: FakeModel())
    monkeypatch.setitem(sys.modules, "sentence_transformers", fake_module)
    embedder = SentenceTransformerEmbedder("fake-model")
    first = embedder.encode(["alpha", "beta"])
    second = embedder.encode(["alpha"])
    assert first.shape == (2, 4)
    assert second.shape == (1, 4)
    loaded = load_embedder(prefer_transformer=True)
    assert isinstance(loaded, SentenceTransformerEmbedder)

    import llm_regression_testing.embeddings as embedding_module

    embedding_module._DEFAULT_EMBEDDER = None
    monkeypatch.delitem(sys.modules, "sentence_transformers", raising=False)

    def explode(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("no model")

    monkeypatch.setattr(
        "llm_regression_testing.embeddings.SentenceTransformerEmbedder",
        explode,
    )
    fallback = load_embedder(prefer_transformer=True)
    assert isinstance(fallback, HashingEmbedder)


def test_reports_with_comparison_and_errors(tmp_path: Path) -> None:
    baseline = _run_with_scores("b", {f"c{i}": 0.9 for i in range(8)})
    candidate = _run_with_scores("c", {f"c{i}": 0.2 for i in range(8)})
    candidate.cases[0].error = "boom"
    candidate.cases[0].scores = []
    comparison = compare_runs(
        baseline,
        candidate,
        SuiteThresholds(max_drop={"default": 0.05}, bootstrap_samples=80),
    )
    write_html_report(tmp_path / "cmp.html", candidate, comparison)
    write_junit_report(tmp_path / "err.xml", candidate)
    summary = render_markdown_summary(candidate, comparison)
    assert "Baseline gate" in summary
    html = (tmp_path / "cmp.html").read_text(encoding="utf-8")
    assert "Baseline comparison" in html
    xml = (tmp_path / "err.xml").read_text(encoding="utf-8")
    assert "<error" in xml


def test_empty_aggregates_and_compare_defaults() -> None:
    empty = compute_aggregates([])
    assert empty.n_cases == 0
    baseline = _run_with_scores("b", {"c1": 0.9})
    candidate = _run_with_scores("c", {"c1": 0.9, "c2": 0.8})
    comparison = compare_runs(baseline, candidate)
    assert comparison.gate_passed is False


@pytest.mark.asyncio
async def test_runner_fail_fast_and_judge() -> None:
    suite = make_suite()
    suite.scorers = ["contains", "judge"]

    def boom(_case: object) -> str:
        raise RuntimeError("down")

    from llm_regression_testing.adapters.base import AdapterError
    from llm_regression_testing.adapters.callable_adapter import CallableAdapter

    runner = Runner(CallableAdapter(boom), retries=0, fail_fast=True)
    with pytest.raises(AdapterError):
        await runner.run(suite)

    from llm_regression_testing.adapters.callable_adapter import CallableAdapter

    ok = Runner(CallableAdapter(lambda case: case.expected_answer or "ok"), retries=0)
    result = await ok.run(suite)
    assert "judge" in result.cases[0].score_map()


@pytest.mark.asyncio
async def test_retry_exhaustion() -> None:
    async def always() -> str:
        raise TimeoutError("nope")

    with pytest.raises(TimeoutError):
        await retry_async(always, retries=1, base_delay_s=0.0, retry_on=(TimeoutError,))


def test_cassette_invalid_payload(tmp_path: Path) -> None:
    path = tmp_path / "bad.json"
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(AdapterError):
        CassetteAdapter(path)


class _FakeCursor:
    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def fetchone(self) -> Any:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[Any]:
        return self._rows


class _FakeConn:
    def __init__(self, store: dict[str, Any]) -> None:
        self.store = store

    def execute(self, query: str, params: tuple[Any, ...] | list[Any] | None = None) -> _FakeCursor:
        params = params or ()
        if query.strip().startswith("CREATE") or "INSERT" in query:
            if "INSERT" in query:
                self.store[str(params[0])] = params[-1]
            return _FakeCursor([])
        if "WHERE run_id" in query:
            payload = self.store.get(str(params[0]))
            return _FakeCursor([(payload,)] if payload else [])
        if "WHERE suite_name" in query and "payload" in query:
            if not self.store:
                return _FakeCursor([])
            payload = next(iter(self.store.values()))
            return _FakeCursor([(payload,)])
        rows = []
        for run_id, payload in self.store.items():
            run = json.loads(payload) if isinstance(payload, str) else payload
            meta = run["metadata"]
            rows.append(
                (
                    run_id,
                    meta["suite_name"],
                    meta["suite_version"],
                    meta["git_sha"],
                    meta["model"],
                    meta["prompt_version"],
                    meta["adapter"],
                    meta["started_at"],
                    run["aggregates"]["pass_rate"],
                )
            )
        return _FakeCursor(rows)

    def commit(self) -> None:
        return None

    def __enter__(self) -> _FakeConn:
        return self

    def __exit__(self, *_args: object) -> None:
        return None


def test_postgres_store_with_fake_driver(monkeypatch: pytest.MonkeyPatch) -> None:
    memory: dict[str, Any] = {}

    class FakePsycopg:
        @staticmethod
        def connect(_dsn: str) -> _FakeConn:
            return _FakeConn(memory)

    monkeypatch.setitem(sys.modules, "psycopg", FakePsycopg)
    store = PostgresStore("postgresql://example")
    run = _run_with_scores("pg-1", {"c1": 0.7})
    store.save_run(run)
    loaded = store.get_run("pg-1")
    assert loaded is not None
    assert store.get_run("missing") is None
    assert store.latest_run("demo") is not None
    rows = store.list_runs("demo")
    assert rows[0]["run_id"] == "pg-1"
    store.list_runs()
    opened = open_store("postgresql://example")
    assert isinstance(opened, PostgresStore)
    sqlite = open_store("sqlite:////tmp/llmrt-test-history.sqlite")
    sqlite.save_run(run)


def test_cli_successful_cassette_run(tmp_path: Path) -> None:
    suite = make_suite()
    suite.scorers = ["contains", "facts", "latency", "cost"]
    dump_suite(suite, tmp_path / "suite.yaml")
    cassette_path = tmp_path / "cassette.json"
    import asyncio

    from llm_regression_testing.adapters.callable_adapter import CallableAdapter

    async def record() -> None:
        adapter = CassetteAdapter(
            cassette_path,
            inner=CallableAdapter(lambda case: case.expected_answer or "ok", model="qwen2.5:0.5b"),
            mode="record",
            model="qwen2.5:0.5b",
        )
        await adapter.generate(suite.cases[0], seed=0)
        await adapter.aclose()

    asyncio.run(record())
    code = main(
        [
            "run",
            "--suite",
            str(tmp_path / "suite.yaml"),
            "--adapter",
            "cassette",
            "--cassette",
            str(cassette_path),
            "--model",
            "qwen2.5:0.5b",
            "--out",
            str(tmp_path / "run.json"),
            "--store",
            str(tmp_path / "db.sqlite"),
            "--cache-dir",
            str(tmp_path / "cache"),
            "--html-out",
            str(tmp_path / "run.html"),
            "--junit-out",
            str(tmp_path / "run.xml"),
            "--markdown-out",
            str(tmp_path / "run.md"),
        ]
    )
    assert code == 0
    export_run_json(_run_with_scores("x", {"c1": 0.9}), tmp_path / "flake.json")
    detect_flakes_from_paths([str(tmp_path / "flake.json")])
    labels = tmp_path / "bad-labels.yaml"
    labels.write_text("[]\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_labels(labels)
    assert (
        main(
            [
                "calibrate",
                "--labels",
                str(labels),
                "--run",
                str(tmp_path / "run.json"),
                "--out",
                str(tmp_path / "cal.json"),
            ]
        )
        == 3
    )
    comparison = compare_runs(
        _run_with_scores("b", {"c1": 0.9}),
        _run_with_scores("c", {"c1": 0.9}),
        SuiteThresholds(bootstrap_samples=40),
    )
    (tmp_path / "cmp.json").write_text(comparison.model_dump_json(), encoding="utf-8")
    assert (
        main(
            [
                "report",
                "--run",
                str(tmp_path / "run.json"),
                "--comparison",
                str(tmp_path / "cmp.json"),
                "--html-out",
                str(tmp_path / "with-cmp.html"),
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "gate",
                "--baseline",
                str(tmp_path / "run.json"),
                "--candidate",
                str(tmp_path / "run.json"),
            ]
        )
        == 0
    )
    assert (
        main(
            [
                "record",
                "--suite",
                str(tmp_path / "suite.yaml"),
                "--base-url",
                "http://127.0.0.1:9",
                "--cache-dir",
                str(tmp_path / "record-cache"),
                "--out",
                str(tmp_path / "record.json"),
                "--store",
                str(tmp_path / "record.sqlite"),
            ]
        )
        == 3
    )
    case = CaseResult(
        case_id="z",
        generation=make_generation(),
        scores=[Score(name="exact", value=1.0, passed=True)],
    )
    assert case.passed
