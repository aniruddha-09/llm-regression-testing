"""Aggregate case scores into run-level metrics."""

from __future__ import annotations

from collections import defaultdict

from llm_regression_testing.models import AggregateMetrics, CaseResult


def compute_aggregates(cases: list[CaseResult]) -> AggregateMetrics:
    if not cases:
        return AggregateMetrics()
    metric_values: dict[str, list[float]] = defaultdict(list)
    tag_values: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    sev_values: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    n_passed = 0
    n_weighted = 0
    n_errors = 0
    for case in cases:
        if case.error:
            n_errors += 1
        if case.passed:
            n_passed += 1
        if case.weighted_passed:
            n_weighted += 1
        for name, value in case.score_map().items():
            metric_values[name].append(value)
            for tag in case.tags:
                tag_values[tag][name].append(value)
            sev_values[case.severity.value][name].append(value)
    means = {name: sum(values) / len(values) for name, values in metric_values.items()}
    by_tag = {
        tag: {name: sum(values) / len(values) for name, values in metrics.items()}
        for tag, metrics in tag_values.items()
    }
    by_severity = {
        severity: {name: sum(values) / len(values) for name, values in metrics.items()}
        for severity, metrics in sev_values.items()
    }
    return AggregateMetrics(
        means=means,
        pass_rate=n_passed / len(cases),
        strict_pass_rate=n_passed / len(cases),
        weighted_pass_rate=n_weighted / len(cases),
        n_cases=len(cases),
        n_passed=n_passed,
        n_weighted_passed=n_weighted,
        n_errors=n_errors,
        by_tag=by_tag,
        by_severity=by_severity,
    )
