"""Summarise second-pass measured results, FP rate, and detection."""

from __future__ import annotations

import json
from pathlib import Path

from llm_regression_testing.baseline import compare_runs
from llm_regression_testing.models import RunResult
from llm_regression_testing.stats import wilson_interval
from llm_regression_testing.suite import load_suite

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def load_run(name: str) -> RunResult:
    return RunResult.model_validate_json((RESULTS / f"{name}.json").read_text(encoding="utf-8"))


def row(run: RunResult, gate: bool | None) -> dict[str, object]:
    return {
        "variant": run.metadata.extra.get("variant"),
        "model": run.metadata.model,
        "strict_pass_rate": run.aggregates.strict_pass_rate,
        "weighted_pass_rate": run.aggregates.weighted_pass_rate,
        "means": run.aggregates.means,
        "gate_passed": gate,
        "n_cases": run.aggregates.n_cases,
    }


def main() -> None:
    suite = load_suite(ROOT / "datasets" / "banking_rag_v1.yaml")
    baseline = load_run("baseline")
    variants = [
        "worse_retriever",
        "changed_prompt",
        "small_model",
        "injection_vulnerable",
        "topk_3",
        "mild_prompt",
    ]
    rows = [row(baseline, None)]
    detection: dict[str, object] = {}
    for name in variants:
        run = load_run(name)
        comparison = compare_runs(baseline, run, suite.thresholds)
        rows.append(row(run, comparison.gate_passed))
        detection[name] = {
            "gate_passed": comparison.gate_passed,
            "detected": not comparison.gate_passed,
            "reasons": comparison.reasons,
        }
        (RESULTS / f"compare_{name}.json").write_text(
            comparison.model_dump_json(indent=2) + "\n", encoding="utf-8"
        )

    reference = load_run("baseline_stoch_01")
    fp = 0
    comparisons = []
    for index in range(2, 12):
        candidate = load_run(f"baseline_stoch_{index:02d}")
        comparison = compare_runs(reference, candidate, suite.thresholds)
        failed = not comparison.gate_passed
        fp += int(failed)
        comparisons.append(
            {
                "candidate": candidate.metadata.extra.get("variant"),
                "gate_passed": comparison.gate_passed,
                "reasons": comparison.reasons,
            }
        )
    n = 10
    low, high = wilson_interval(fp, n)
    calibration = json.loads((RESULTS / "judge_calibration.json").read_text(encoding="utf-8"))
    summary = {
        "hardware": {
            "cpu": "Intel Xeon, 4 vCPU",
            "python": "3.12.3",
            "embedder": "sentence-transformers/all-MiniLM-L6-v2",
            "judge_variants": "qwen2.5:1.5b",
            "judge_stochastic": "heuristic",
        },
        "dataset_hash": baseline.metadata.dataset_hash,
        "n_cases": baseline.aggregates.n_cases,
        "variants": rows,
        "detection": detection,
        "false_positive": {
            "reference": "baseline_stoch_01",
            "n_comparisons": n,
            "false_positives": fp,
            "rate": fp / n,
            "wilson_95_low": low,
            "wilson_95_high": high,
            "temperature": 0.7,
            "comparisons": comparisons,
        },
        "calibration": {
            "heuristic": calibration["heuristic"],
            "ollama_qwen2.5_1.5b": calibration["ollama_qwen2.5_1.5b"],
        },
    }
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary["false_positive"], indent=2))
    for item in rows:
        print(
            item["variant"],
            "strict",
            round(float(item["strict_pass_rate"]), 3),
            "weighted",
            round(float(item["weighted_pass_rate"]), 3),
            "gate",
            item["gate_passed"],
        )


if __name__ == "__main__":
    main()
