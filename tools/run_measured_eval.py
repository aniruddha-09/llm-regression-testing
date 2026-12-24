"""Run measured evaluations against the local demo assistant."""

from __future__ import annotations

import argparse
import asyncio
import json
import platform
import time
from pathlib import Path

from demo_rag.app import BankingAssistant
from llm_regression_testing.adapters.callable_adapter import CallableAdapter
from llm_regression_testing.baseline import compare_runs
from llm_regression_testing.embeddings import HashingEmbedder
from llm_regression_testing.reports.html import write_html_report
from llm_regression_testing.reports.markdown import write_markdown_report
from llm_regression_testing.runner import Runner
from llm_regression_testing.scorers import LlmJudgeScorer, build_scorers
from llm_regression_testing.storage import export_run_json
from llm_regression_testing.suite import load_suite

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


async def run_variant(variant: str, suite_path: Path, out_path: Path, concurrency: int) -> None:
    suite = load_suite(suite_path)
    assistant = BankingAssistant(variant=variant)
    adapter = CallableAdapter(lambda case: assistant.answer_case(case), model=assistant.model)
    scorers = build_scorers(
        [name for name in suite.scorers if name != "judge"], embedder=HashingEmbedder()
    )
    runner = Runner(
        adapter,
        scorers=scorers,
        judge=LlmJudgeScorer(),
        concurrency=concurrency,
        retries=1,
        cache_dir=ROOT / ".llmrt" / "cache" / variant,
        seed=0,
    )
    started = time.perf_counter()
    result = await runner.run(suite)
    elapsed = time.perf_counter() - started
    result.metadata.extra.update(
        {
            "variant": variant,
            "elapsed_s": round(elapsed, 3),
            "hardware": {
                "platform": platform.platform(),
                "processor": platform.processor(),
                "python": platform.python_version(),
            },
        }
    )
    export_run_json(result, out_path)
    write_html_report(out_path.with_suffix(".html"), result)
    write_markdown_report(out_path.with_suffix(".md"), result)
    print(f"{variant}: pass_rate={result.aggregates.pass_rate:.3f} elapsed_s={elapsed:.1f}")


def compare_all(
    baseline_path: Path, variant_paths: dict[str, Path], suite_path: Path
) -> dict[str, object]:
    suite = load_suite(suite_path)
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    from llm_regression_testing.models import RunResult

    baseline_run = RunResult.model_validate(baseline)
    summary: dict[str, object] = {"baseline": str(baseline_path), "variants": {}}
    for name, path in variant_paths.items():
        candidate = RunResult.model_validate_json(path.read_text(encoding="utf-8"))
        comparison = compare_runs(baseline_run, candidate, suite.thresholds)
        summary["variants"][name] = {
            "gate_passed": comparison.gate_passed,
            "reasons": comparison.reasons,
            "pass_rate": candidate.aggregates.pass_rate,
            "means": candidate.aggregates.means,
        }
        (RESULTS / f"compare_{name}.json").write_text(
            comparison.model_dump_json(indent=2) + "\n", encoding="utf-8"
        )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite", default=str(ROOT / "datasets" / "banking_rag_v1.yaml"))
    parser.add_argument("--concurrency", type=int, default=1)
    parser.add_argument("--variants", nargs="+", default=["baseline"])
    parser.add_argument("--repeats", type=int, default=1)
    args = parser.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    suite_path = Path(args.suite)
    for variant in args.variants:
        repeats = args.repeats if variant == "baseline" else 1
        for index in range(repeats):
            if args.repeats > 1:
                suffix = "" if index == 0 else f"_repeat{index + 1}"
                # Keep the original baseline.json when collecting extra repeats.
                if index == 0 and (RESULTS / "baseline.json").exists() and args.repeats > 1:
                    continue
            else:
                suffix = ""
            out = RESULTS / f"{variant}{suffix}.json"
            asyncio.run(run_variant(variant, suite_path, out, args.concurrency))


if __name__ == "__main__":
    main()
