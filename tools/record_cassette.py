"""Record a cassette of the baseline demo assistant for deterministic CI."""

from __future__ import annotations

import asyncio
from pathlib import Path

from demo_rag.app import BankingAssistant
from llm_regression_testing.adapters.callable_adapter import CallableAdapter
from llm_regression_testing.adapters.cassette import CassetteAdapter
from llm_regression_testing.suite import load_suite

ROOT = Path(__file__).resolve().parents[1]


async def main() -> None:
    suite = load_suite(ROOT / "datasets" / "banking_rag_v1.yaml")
    assistant = BankingAssistant(variant="baseline")
    inner = CallableAdapter(lambda case: assistant.answer_case(case), model=assistant.model)
    cassette = CassetteAdapter(
        ROOT / "cassettes" / "banking_rag_baseline.json",
        inner=inner,
        mode="record",
        model=assistant.model,
        prompt_version=suite.prompt_version,
    )
    for case in suite.cases:
        await cassette.generate(case, seed=0)
        print(case.id)
    await cassette.aclose()


if __name__ == "__main__":
    asyncio.run(main())
