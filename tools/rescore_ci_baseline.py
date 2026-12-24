"""Rescore the measured baseline with the CI judge so cassette gates stay comparable."""

from __future__ import annotations

import asyncio
from pathlib import Path

from llm_regression_testing.aggregates import compute_aggregates
from llm_regression_testing.embeddings import load_embedder
from llm_regression_testing.models import RunResult
from llm_regression_testing.passing import apply_pass_policy
from llm_regression_testing.scorers import LlmJudgeScorer, build_scorers
from llm_regression_testing.storage import export_run_json
from llm_regression_testing.suite import load_suite

ROOT = Path(__file__).resolve().parents[1]


async def main() -> None:
    suite = load_suite(ROOT / "datasets" / "banking_rag_v1.yaml")
    run = RunResult.model_validate_json((ROOT / "results" / "baseline.json").read_text(encoding="utf-8"))
    cases = {case.id: case for case in suite.cases}
    scorers = build_scorers(
        [name for name in suite.scorers if name != "judge"],
        embedder=load_embedder(prefer_transformer=True),
    )
    judge = LlmJudgeScorer()
    rescored = []
    for result in run.cases:
        case = cases[result.case_id]
        scores = [scorer.score(case, result.generation) for scorer in scorers]
        scores.append(await judge.ascore(case, result.generation))
        updated = result.model_copy(update={"scores": scores})
        rescored.append(apply_pass_policy(updated, suite.pass_policy))
    ci_run = run.model_copy(
        update={
            "cases": rescored,
            "aggregates": compute_aggregates(rescored),
            "metadata": run.metadata.model_copy(
                update={"extra": {**run.metadata.extra, "judge": "heuristic", "purpose": "ci-baseline"}}
            ),
        }
    )
    export_run_json(ci_run, ROOT / "results" / "baseline_ci.json")
    print(
        "baseline_ci",
        ci_run.aggregates.strict_pass_rate,
        ci_run.aggregates.weighted_pass_rate,
    )


if __name__ == "__main__":
    asyncio.run(main())
