"""Recompute scores for stored generations after a scorer or suite change."""

from __future__ import annotations

import asyncio
from pathlib import Path

from llm_regression_testing.aggregates import compute_aggregates
from llm_regression_testing.embeddings import HashingEmbedder
from llm_regression_testing.models import RunResult
from llm_regression_testing.scorers import LlmJudgeScorer, build_scorers
from llm_regression_testing.storage import export_run_json
from llm_regression_testing.suite import load_suite, suite_dataset_hash

ROOT = Path(__file__).resolve().parents[1]


async def rescore(path: Path) -> None:
    suite = load_suite(ROOT / "datasets" / "banking_rag_v1.yaml")
    run = RunResult.model_validate_json(path.read_text(encoding="utf-8"))
    cases = {case.id: case for case in suite.cases}
    scorers = build_scorers([name for name in suite.scorers if name != "judge"], HashingEmbedder())
    judge = LlmJudgeScorer()
    rescored = []
    for result in run.cases:
        case = cases[result.case_id]
        scores = [scorer.score(case, result.generation) for scorer in scorers]
        scores.append(await judge.ascore(case, result.generation))
        rescored.append(result.model_copy(update={"scores": scores, "tags": list(case.tags)}))
    updated = run.model_copy(
        update={
            "cases": rescored,
            "aggregates": compute_aggregates(rescored),
            "metadata": run.metadata.model_copy(update={"dataset_hash": suite_dataset_hash(suite)}),
        }
    )
    export_run_json(updated, path)
    print(f"{path.name}: pass_rate={updated.aggregates.pass_rate:.3f}")


async def main() -> None:
    for path in sorted((ROOT / "results").glob("*.json")):
        if path.name.startswith("compare_") or path.name == "summary.json":
            continue
        payload = path.read_text(encoding="utf-8")
        if '"cases"' not in payload:
            continue
        await rescore(path)


if __name__ == "__main__":
    asyncio.run(main())
