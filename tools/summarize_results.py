"""Write measured summary tables from committed run JSON files."""

from __future__ import annotations

import json
import platform
from pathlib import Path

from llm_regression_testing.baseline import compare_runs, detect_flaky_cases
from llm_regression_testing.calibration import calibrate, load_labels
from llm_regression_testing.models import RunResult
from llm_regression_testing.suite import load_suite

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def load_run(name: str) -> RunResult:
    return RunResult.model_validate_json((RESULTS / f"{name}.json").read_text(encoding="utf-8"))


def main() -> None:
    suite = load_suite(ROOT / "datasets" / "banking_rag_v1.yaml")
    baseline = load_run("baseline")
    variants = ["worse_retriever", "changed_prompt", "small_model", "injection_vulnerable"]
    rows = []
    gate = {}
    for name in ["baseline", *variants]:
        path = RESULTS / f"{name}.json"
        if not path.exists():
            continue
        run = load_run(name)
        comparison = None if name == "baseline" else compare_runs(baseline, run, suite.thresholds)
        rows.append(
            {
                "variant": name,
                "model": run.metadata.model,
                "pass_rate": run.aggregates.pass_rate,
                "n_cases": run.aggregates.n_cases,
                "n_errors": run.aggregates.n_errors,
                "means": run.aggregates.means,
                "gate_passed": None if comparison is None else comparison.gate_passed,
                "reasons": [] if comparison is None else comparison.reasons,
            }
        )
        if comparison is not None:
            gate[name] = comparison.gate_passed
            (RESULTS / f"compare_{name}.json").write_text(
                comparison.model_dump_json(indent=2) + "\n", encoding="utf-8"
            )

    repeats = [baseline]
    for extra in sorted(RESULTS.glob("baseline_repeat*.json")):
        repeats.append(RunResult.model_validate_json(extra.read_text(encoding="utf-8")))
    false_positives = 0
    repeat_gates = []
    for run in repeats[1:]:
        comparison = compare_runs(baseline, run, suite.thresholds)
        repeat_gates.append(comparison.gate_passed)
        if not comparison.gate_passed:
            false_positives += 1
    flakes = detect_flaky_cases(repeats, std_threshold=suite.thresholds.flake_std_threshold)

    labels = load_labels(ROOT / "datasets" / "calibration" / "judge_labels.yaml")
    judge_scores = {
        case.case_id: case.score_map()["judge"]
        for case in baseline.cases
        if "judge" in case.score_map()
    }
    calibration = calibrate(labels, judge_scores, labels_source="repository author labels")

    summary = {
        "hardware": {
            "platform": platform.platform(),
            "processor": platform.processor() or "Intel Xeon",
            "cpu_count_note": "4 vCPU cloud VM",
            "python": platform.python_version(),
        },
        "baseline_model": baseline.metadata.model,
        "dataset_hash": baseline.metadata.dataset_hash,
        "n_cases": baseline.aggregates.n_cases,
        "variants": rows,
        "gate": gate,
        "repeat_runs": len(repeats),
        "false_positive_gates": false_positives,
        "false_positive_rate": (false_positives / max(1, len(repeats) - 1)),
        "repeat_gates_passed": repeat_gates,
        "flaky_cases": flakes,
        "calibration": calibration.model_dump(mode="json"),
    }
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
