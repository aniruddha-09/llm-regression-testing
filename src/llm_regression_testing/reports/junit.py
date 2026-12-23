"""JUnit XML report for CI systems."""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from llm_regression_testing.models import RunResult


def write_junit_report(path: str | Path, run: RunResult) -> None:
    failures = sum(1 for case in run.cases if not case.passed)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        (
            f'<testsuite name="{escape(run.metadata.suite_name)}" '
            f'tests="{len(run.cases)}" failures="{failures}" '
            f'errors="{run.aggregates.n_errors}">'
        ),
    ]
    for case in run.cases:
        lines.append(
            f'  <testcase classname="{escape(run.metadata.suite_name)}" '
            f'name="{escape(case.case_id)}" time="{case.generation.latency_ms / 1000.0:.4f}">'
        )
        if case.error:
            lines.append(f'    <error message="{escape(case.error)}" />')
        elif not case.passed:
            failed = [score.name for score in case.scores if not score.passed]
            message = "failed scorers: " + ", ".join(failed)
            body = escape(case.generation.text[:2000])
            lines.append(f'    <failure message="{escape(message)}">{body}</failure>')
        lines.append("  </testcase>")
    lines.append("</testsuite>")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
