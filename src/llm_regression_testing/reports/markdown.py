"""Markdown summary suitable for a pull-request comment."""

from __future__ import annotations

from pathlib import Path

from llm_regression_testing.models import ComparisonResult, RunResult


def render_markdown_summary(
    run: RunResult,
    comparison: ComparisonResult | None = None,
) -> str:
    lines = [
        f"## llm-regression-testing: `{run.metadata.suite_name}`",
        "",
        f"- Run: `{run.metadata.run_id}`",
        f"- Model: `{run.metadata.model}`",
        f"- Prompt version: `{run.metadata.prompt_version}`",
        f"- Dataset hash: `{run.metadata.dataset_hash[:12]}`",
        f"- Git SHA: `{run.metadata.git_sha[:12]}`",
        f"- Strict pass rate: **{run.aggregates.strict_pass_rate:.1%}** "
        f"({run.aggregates.n_passed}/{run.aggregates.n_cases})",
        f"- Weighted pass rate: **{run.aggregates.weighted_pass_rate:.1%}** "
        f"({run.aggregates.n_weighted_passed}/{run.aggregates.n_cases})",
        "",
        "### Aggregate scores",
        "",
        "| Metric | Mean |",
        "| --- | ---: |",
    ]
    for name, value in sorted(run.aggregates.means.items()):
        lines.append(f"| {name} | {value:.3f} |")
    if comparison is not None:
        status = "passed" if comparison.gate_passed else "failed"
        lines.extend(["", f"### Baseline gate: **{status}**", ""])
        lines.extend(
            [
                "| Slice | Metric | Baseline | Candidate | Delta | p-value | Failed |",
                "| --- | --- | ---: | ---: | ---: | ---: | --- |",
            ]
        )
        for delta in comparison.metric_deltas:
            if delta.slice_name != "overall" and not delta.failed:
                continue
            lines.append(
                f"| {delta.slice_name} | {delta.metric} | {delta.baseline:.3f} | "
                f"{delta.candidate:.3f} | {delta.delta:+.3f} | {delta.p_value:.4f} | "
                f"{'yes' if delta.failed else 'no'} |"
            )
        if comparison.reasons:
            lines.extend(["", "Reasons:"])
            for reason in comparison.reasons:
                lines.append(f"- {reason}")
    failing = [case for case in run.cases if not case.passed][:12]
    if failing:
        lines.extend(["", "### Failing cases", ""])
        for case in failing:
            failed = ", ".join(score.name for score in case.scores if not score.passed) or (
                case.error or "error"
            )
            lines.append(f"- `{case.case_id}` ({case.severity.value}): {failed}")
    lines.append("")
    return "\n".join(lines)


def write_markdown_report(
    path: str | Path,
    run: RunResult,
    comparison: ComparisonResult | None = None,
) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_markdown_summary(run, comparison), encoding="utf-8")
