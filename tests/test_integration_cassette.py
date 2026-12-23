from __future__ import annotations

from pathlib import Path

import pytest

from llm_regression_testing.adapters.callable_adapter import CallableAdapter
from llm_regression_testing.adapters.cassette import CassetteAdapter
from llm_regression_testing.runner import Runner
from llm_regression_testing.suite import load_suite
from tests.conftest import make_suite


@pytest.mark.integration
@pytest.mark.asyncio
async def test_cassette_replay_matches_recorded_suite(tmp_path: Path) -> None:
    suite = make_suite()
    cassette_path = tmp_path / "demo.json"
    inner = CallableAdapter(lambda case: case.expected_answer or "ok", model="stub")
    recorder = CassetteAdapter(cassette_path, inner=inner, mode="record", model="stub")
    runner = Runner(recorder, concurrency=1, retries=0)
    recorded = await runner.run(suite)
    await recorder.aclose()

    replay = CassetteAdapter(cassette_path, mode="replay", model="stub")
    replayed = await Runner(replay, concurrency=1, retries=0).run(suite)
    assert replayed.cases[0].generation.text == recorded.cases[0].generation.text
    assert replayed.aggregates.pass_rate == recorded.aggregates.pass_rate


@pytest.mark.integration
def test_banking_suite_file_is_loadable() -> None:
    suite = load_suite("datasets/banking_rag_v1.yaml")
    assert suite.name == "banking-rag"
    assert len(suite.cases) >= 200
