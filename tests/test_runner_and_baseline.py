from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from llm_regression_testing.adapters.callable_adapter import CallableAdapter
from llm_regression_testing.aggregates import compute_aggregates
from llm_regression_testing.baseline import compare_runs, detect_flaky_cases
from llm_regression_testing.cache import GenerationCache
from llm_regression_testing.models import (
    CaseResult,
    EvalCase,
    RunMetadata,
    RunResult,
    Score,
    SuiteThresholds,
)
from llm_regression_testing.ratelimit import RateLimiter
from llm_regression_testing.retry import retry_async
from llm_regression_testing.runner import Runner
from llm_regression_testing.stats import (
    agreement_rate,
    bootstrap_ci,
    cohens_kappa,
    paired_deltas,
    paired_significance,
    pearson_corr,
)
from tests.conftest import make_case, make_generation, make_suite


@pytest.mark.asyncio
async def test_runner_scores_callable_target(tmp_path: Path) -> None:
    suite = make_suite(
        [
            make_case(),
            make_case(
                id="case-2", expected_answer="IMPS is available 24x7.", expected_facts=["IMPS"]
            ),
        ]
    )

    def target(case: EvalCase) -> str:
        return case.expected_answer or "ok"

    runner = Runner(
        CallableAdapter(target, model="stub"),
        concurrency=2,
        retries=0,
        cache_dir=tmp_path / "cache",
        seed=1,
    )
    result = await runner.run(suite)
    assert result.aggregates.n_cases == 2
    assert result.aggregates.pass_rate == 1.0
    cached = await runner.run(suite)
    assert all(case.cached for case in cached.cases)


@pytest.mark.asyncio
async def test_runner_records_errors() -> None:
    suite = make_suite()

    def boom(_case: object) -> str:
        raise RuntimeError("target down")

    runner = Runner(CallableAdapter(boom), retries=0)
    result = await runner.run(suite)
    assert result.cases[0].error
    assert result.aggregates.n_errors == 1


@pytest.mark.asyncio
async def test_retry_and_rate_limiter() -> None:
    calls = {"n": 0}

    async def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 2:
            raise TimeoutError("slow")
        return "ok"

    assert await retry_async(flaky, retries=2, base_delay_s=0.0, retry_on=(TimeoutError,)) == "ok"
    limiter = RateLimiter(None)
    await limiter.acquire()
    limiter = RateLimiter(1000)
    await limiter.acquire()
    await limiter.acquire()


def test_cache_roundtrip(tmp_path: Path) -> None:
    cache = GenerationCache(tmp_path)
    cache.put("abc", make_generation())
    loaded = cache.get("abc")
    assert loaded is not None
    assert loaded.text.startswith("NEFT")
    empty = GenerationCache(None)
    assert empty.get("abc") is None
    empty.put("abc", make_generation())


def _run_with_scores(run_id: str, values: dict[str, float]) -> RunResult:
    cases = []
    for case_id, value in values.items():
        cases.append(
            CaseResult(
                case_id=case_id,
                tags=["factual"],
                generation=make_generation(),
                scores=[Score(name="semantic", value=value, passed=value >= 0.5)],
            )
        )
    return RunResult(
        metadata=RunMetadata(
            run_id=run_id,
            suite_name="demo",
            suite_version="1",
            dataset_hash="abc",
        ),
        cases=cases,
        aggregates=compute_aggregates(cases),
    )


def test_compare_detects_significant_drop() -> None:
    baseline = _run_with_scores("b", {f"c{i}": 0.9 for i in range(12)})
    candidate = _run_with_scores("c", {f"c{i}": 0.4 for i in range(12)})
    comparison = compare_runs(
        baseline,
        candidate,
        SuiteThresholds(max_drop={"semantic": 0.05, "default": 0.05}, bootstrap_samples=200),
    )
    assert comparison.gate_passed is False
    assert comparison.reasons


def test_compare_ignores_tiny_noise() -> None:
    baseline = _run_with_scores("b", {f"c{i}": 0.80 for i in range(12)})
    candidate_vals = {f"c{i}": 0.80 + ((i % 3) - 1) * 0.005 for i in range(12)}
    candidate = _run_with_scores("c", candidate_vals)
    comparison = compare_runs(
        baseline,
        candidate,
        SuiteThresholds(max_drop={"default": 0.05}, bootstrap_samples=200, min_effect=0.01),
    )
    assert comparison.gate_passed is True


def test_compare_missing_cases() -> None:
    baseline = _run_with_scores("b", {"c1": 0.9, "c2": 0.9})
    candidate = _run_with_scores("c", {"c1": 0.9})
    comparison = compare_runs(baseline, candidate, SuiteThresholds(bootstrap_samples=50))
    assert comparison.gate_passed is False


def test_tag_and_severity_thresholds() -> None:
    baseline = _run_with_scores("b", {f"c{i}": 0.9 for i in range(8)})
    candidate = _run_with_scores("c", {f"c{i}": 0.5 for i in range(8)})
    comparison = compare_runs(
        baseline,
        candidate,
        SuiteThresholds(
            max_drop={"default": 0.9},
            per_tag_max_drop={"factual": {"semantic": 0.05}},
            per_severity_max_drop={"medium": {"semantic": 0.05}},
            bootstrap_samples=200,
        ),
    )
    assert any(delta.slice_name.startswith("tag:") for delta in comparison.metric_deltas)


def test_flaky_detection() -> None:
    run_a = _run_with_scores("a", {"stable": 0.9, "flake": 0.9})
    run_b = _run_with_scores("b", {"stable": 0.91, "flake": 0.2})
    run_c = _run_with_scores("c", {"stable": 0.89, "flake": 0.85})
    flaky = detect_flaky_cases([run_a, run_b, run_c], std_threshold=0.15)
    assert "flake" in flaky
    assert detect_flaky_cases([run_a]) == []


def test_stats_helpers() -> None:
    deltas = paired_deltas([0.9, 0.8, 0.7], [0.8, 0.8, 0.6])
    mean, low, high = bootstrap_ci(deltas, samples=100, seed=1)
    assert low <= mean <= high
    assert paired_significance(np.asarray([0.0, 0.0, 0.0])) == 1.0
    assert 0.0 <= paired_significance(np.asarray([-0.2, -0.1, -0.3, -0.25, -0.15, -0.22])) <= 1.0
    assert 0.0 <= paired_significance(np.asarray([-0.2, 0.1, -0.3])) <= 1.0
    assert agreement_rate([True, False], [True, False]) == 1.0
    assert cohens_kappa([True, True, False, False], [True, True, False, False]) == 1.0
    assert pearson_corr([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]) == pytest.approx(1.0)
    assert pearson_corr([1.0], [1.0]) is None
    with pytest.raises(ValueError):
        paired_deltas([1.0], [1.0, 2.0])
    mean, low, high = bootstrap_ci(np.asarray([]))
    assert (mean, low, high) == (0.0, 0.0, 0.0)
