"""Pytest plugin that turns YAML suite cases into pytest tests."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from llm_regression_testing.adapters.callable_adapter import CallableAdapter
from llm_regression_testing.models import EvalCase, Suite
from llm_regression_testing.runner import Runner
from llm_regression_testing.suite import load_suite


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("llmrt")
    group.addoption("--llmrt-suite", action="store", default=None, help="Path to a YAML suite")
    group.addoption(
        "--llmrt-target",
        action="store",
        default=None,
        help="Dotted path to a callable target, e.g. demo_rag.app:answer",
    )


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    suite_path = metafunc.config.getoption("--llmrt-suite")
    if not suite_path or "llmrt_case" not in metafunc.fixturenames:
        return
    suite = load_suite(suite_path)
    metafunc.parametrize("llmrt_case", suite.cases, ids=[case.id for case in suite.cases])


@pytest.fixture
def llmrt_suite(pytestconfig: pytest.Config) -> Suite | None:
    suite_path = pytestconfig.getoption("--llmrt-suite")
    if not suite_path:
        return None
    return load_suite(suite_path)


def _load_target(path: str) -> Any:
    module_name, _, attr = path.partition(":")
    if not module_name or not attr:
        raise pytest.UsageError("--llmrt-target must look like package.module:callable")
    module = __import__(module_name, fromlist=[attr])
    return getattr(module, attr)


@pytest.mark.asyncio
async def test_llmrt_case(llmrt_case: EvalCase, pytestconfig: pytest.Config) -> None:
    target_path = pytestconfig.getoption("--llmrt-target")
    suite_path = pytestconfig.getoption("--llmrt-suite")
    if not target_path or not suite_path:
        pytest.skip("llmrt plugin requires --llmrt-suite and --llmrt-target")
    suite = load_suite(suite_path)
    adapter = CallableAdapter(_load_target(target_path), model="pytest-target")
    runner = Runner(adapter, concurrency=1, retries=0)
    mini = suite.model_copy(update={"cases": [llmrt_case]})
    result = await runner.run(mini)
    case_result = result.cases[0]
    assert case_result.error is None, case_result.error
    failed = [score.name for score in case_result.scores if not score.passed]
    assert not failed, f"{llmrt_case.id} failed scorers: {failed}"


def run_case_sync(suite: Suite, case: EvalCase, target: Any) -> None:
    adapter = CallableAdapter(target)
    runner = Runner(adapter, concurrency=1, retries=0)
    mini = suite.model_copy(update={"cases": [case]})
    result = asyncio.run(runner.run(mini))
    assert result.cases[0].passed
