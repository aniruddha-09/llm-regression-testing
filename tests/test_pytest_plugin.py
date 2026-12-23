from __future__ import annotations

from pathlib import Path

from llm_regression_testing.models import EvalCase
from llm_regression_testing.pytest_plugin import _load_target, run_case_sync
from llm_regression_testing.suite import dump_suite
from tests.conftest import make_case, make_suite


def demo_target(case: EvalCase) -> str:
    return case.expected_answer or "ok"


def test_plugin_helpers(tmp_path: Path) -> None:
    suite = make_suite()
    dump_suite(suite, tmp_path / "suite.yaml")
    loaded = _load_target("tests.test_pytest_plugin:demo_target")
    run_case_sync(suite, make_case(), loaded)
    assert callable(loaded)
