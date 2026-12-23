"""JSON run report."""

from __future__ import annotations

from pathlib import Path

from llm_regression_testing.models import ComparisonResult, RunResult


def write_json_report(
    path: str | Path,
    run: RunResult,
    comparison: ComparisonResult | None = None,
) -> None:
    payload = {
        "run": run.model_dump(mode="json"),
        "comparison": comparison.model_dump(mode="json") if comparison else None,
    }
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    import json

    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
