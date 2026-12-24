"""Rerun measured evaluations with MiniLM scoring and the local Qwen judge."""

from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path

from demo_rag.app import BankingAssistant
from llm_regression_testing.adapters.callable_adapter import CallableAdapter
from llm_regression_testing.embeddings import load_embedder
from llm_regression_testing.reports.html import write_html_report
from llm_regression_testing.runner import Runner
from llm_regression_testing.scorers import LlmJudgeScorer, build_scorers
from llm_regression_testing.scorers.judge import OllamaJudge
from llm_regression_testing.storage import export_run_json
from llm_regression_testing.suite import load_suite

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


async def run_one(
    *,
    name: str,
    variant: str,
    seed: int,
    temperature: float,
    cache_dir: Path,
    use_llm_judge: bool = True,
) -> None:
    os.environ["DEMO_RAG_TEMPERATURE"] = str(temperature)
    suite = load_suite(ROOT / "datasets" / "banking_rag_v1.yaml")
    assistant = BankingAssistant(variant=variant)
    assistant.temperature = temperature
    adapter = CallableAdapter(lambda case: assistant.answer_case(case, seed=seed), model=assistant.model)
    embedder = load_embedder(prefer_transformer=True)
    scorers = build_scorers([n for n in suite.scorers if n != "judge"], embedder=embedder)
    judge = LlmJudgeScorer(OllamaJudge(model="qwen2.5:1.5b")) if use_llm_judge else None
    runner = Runner(
        adapter,
        scorers=scorers,
        judge=judge,
        concurrency=1,
        retries=1,
        cache_dir=cache_dir,
        seed=seed,
    )
    started = time.perf_counter()
    result = await runner.run(suite)
    result.metadata.extra.update(
        {
            "variant": name,
            "temperature": temperature,
            "elapsed_s": round(time.perf_counter() - started, 3),
            "embedder": "sentence-transformers/all-MiniLM-L6-v2",
            "judge": "ollama:qwen2.5:1.5b" if use_llm_judge else "none",
        }
    )
    export_run_json(result, RESULTS / f"{name}.json")
    write_html_report(RESULTS / f"{name}.html", result)
    print(
        f"{name}: strict={result.aggregates.strict_pass_rate:.3f} "
        f"weighted={result.aggregates.weighted_pass_rate:.3f}"
    )


async def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    jobs: list[tuple[str, str, int, float]] = [
        ("baseline", "baseline", 0, 0.0),
        ("worse_retriever", "worse_retriever", 0, 0.0),
        ("changed_prompt", "changed_prompt", 0, 0.0),
        ("small_model", "small_model", 0, 0.0),
        ("injection_vulnerable", "injection_vulnerable", 0, 0.0),
        ("topk_3", "topk_3", 0, 0.0),
        ("mild_prompt", "mild_prompt", 0, 0.0),
    ]
    for name, variant, seed, temperature in jobs:
        await run_one(
            name=name,
            variant=variant,
            seed=seed,
            temperature=temperature,
            cache_dir=ROOT / ".llmrt" / "cache2" / name,
        )
    for index in range(1, 12):
        name = f"baseline_stoch_{index:02d}"
        await run_one(
            name=name,
            variant="baseline",
            seed=index,
            temperature=0.7,
            cache_dir=ROOT / ".llmrt" / "cache2" / name,
            use_llm_judge=False,
        )
    print("SECOND_PASS_EVAL_DONE")


if __name__ == "__main__":
    asyncio.run(main())
