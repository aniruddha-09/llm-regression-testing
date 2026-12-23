"""Compare a candidate run against a baseline with statistical gates."""

from __future__ import annotations

from collections import defaultdict

from llm_regression_testing.models import (
    CaseDelta,
    ComparisonResult,
    MetricDelta,
    RunResult,
    SuiteThresholds,
)
from llm_regression_testing.stats import bootstrap_ci, paired_deltas, paired_significance

LOWER_IS_BETTER: set[str] = set()


def compare_runs(
    baseline: RunResult,
    candidate: RunResult,
    thresholds: SuiteThresholds | None = None,
    *,
    seed: int = 0,
) -> ComparisonResult:
    limits = thresholds or SuiteThresholds()
    baseline_map = {case.case_id: case for case in baseline.cases}
    candidate_map = {case.case_id: case for case in candidate.cases}
    shared_ids = [case_id for case_id in baseline_map if case_id in candidate_map]
    metrics = sorted(
        {
            name
            for case_id in shared_ids
            for name in set(baseline_map[case_id].score_map())
            | set(candidate_map[case_id].score_map())
        }
    )
    metric_deltas: list[MetricDelta] = []
    case_deltas: list[CaseDelta] = []
    reasons: list[str] = []

    for metric in metrics:
        base_vals = [baseline_map[case_id].score_map().get(metric, 0.0) for case_id in shared_ids]
        cand_vals = [candidate_map[case_id].score_map().get(metric, 0.0) for case_id in shared_ids]
        metric_deltas.append(
            _metric_delta(
                metric=metric,
                baseline_vals=base_vals,
                candidate_vals=cand_vals,
                threshold=_drop_threshold(limits, metric, slice_name="overall"),
                limits=limits,
                seed=seed,
                slice_name="overall",
            )
        )
        for case_id, base_v, cand_v in zip(shared_ids, base_vals, cand_vals, strict=True):
            case_deltas.append(
                CaseDelta(
                    case_id=case_id,
                    metric=metric,
                    baseline=base_v,
                    candidate=cand_v,
                    delta=cand_v - base_v,
                    tags=list(candidate_map[case_id].tags),
                    severity=candidate_map[case_id].severity,
                )
            )

    tag_groups: dict[str, list[str]] = defaultdict(list)
    sev_groups: dict[str, list[str]] = defaultdict(list)
    for case_id in shared_ids:
        for tag in candidate_map[case_id].tags:
            tag_groups[tag].append(case_id)
        sev_groups[candidate_map[case_id].severity.value].append(case_id)

    for tag, ids in tag_groups.items():
        for metric in metrics:
            if (
                metric not in limits.per_tag_max_drop.get(tag, {})
                and tag not in limits.per_tag_max_drop
            ):
                continue
            base_vals = [baseline_map[case_id].score_map().get(metric, 0.0) for case_id in ids]
            cand_vals = [candidate_map[case_id].score_map().get(metric, 0.0) for case_id in ids]
            metric_deltas.append(
                _metric_delta(
                    metric=metric,
                    baseline_vals=base_vals,
                    candidate_vals=cand_vals,
                    threshold=_drop_threshold(limits, metric, slice_name=f"tag:{tag}"),
                    limits=limits,
                    seed=seed,
                    slice_name=f"tag:{tag}",
                )
            )

    for severity, ids in sev_groups.items():
        if severity not in limits.per_severity_max_drop:
            continue
        for metric in metrics:
            base_vals = [baseline_map[case_id].score_map().get(metric, 0.0) for case_id in ids]
            cand_vals = [candidate_map[case_id].score_map().get(metric, 0.0) for case_id in ids]
            metric_deltas.append(
                _metric_delta(
                    metric=metric,
                    baseline_vals=base_vals,
                    candidate_vals=cand_vals,
                    threshold=_drop_threshold(limits, metric, slice_name=f"severity:{severity}"),
                    limits=limits,
                    seed=seed,
                    slice_name=f"severity:{severity}",
                )
            )

    for delta in metric_deltas:
        if delta.failed:
            reasons.append(
                f"{delta.slice_name} {delta.metric} dropped {-delta.delta:.4f} "
                f"(threshold {delta.threshold:.4f}, p={delta.p_value:.4f})"
            )

    missing = [case_id for case_id in baseline_map if case_id not in candidate_map]
    extra = [case_id for case_id in candidate_map if case_id not in baseline_map]
    if missing:
        reasons.append(f"candidate missing cases: {', '.join(missing[:8])}")
    if extra:
        reasons.append(f"candidate has unexpected cases: {', '.join(extra[:8])}")
    candidate_errors = [case.case_id for case in candidate.cases if case.error]
    if candidate_errors:
        reasons.append(f"candidate case errors: {', '.join(candidate_errors[:8])}")

    gate_passed = not reasons
    return ComparisonResult(
        baseline_run_id=baseline.metadata.run_id,
        candidate_run_id=candidate.metadata.run_id,
        metric_deltas=metric_deltas,
        case_deltas=case_deltas,
        gate_passed=gate_passed,
        reasons=reasons,
    )


def detect_flaky_cases(runs: list[RunResult], std_threshold: float = 0.15) -> list[str]:
    if len(runs) < 2:
        return []
    by_case: dict[str, list[float]] = defaultdict(list)
    for run in runs:
        for case in run.cases:
            scores = list(case.score_map().values())
            if scores:
                by_case[case.case_id].append(sum(scores) / len(scores))
    flaky: list[str] = []
    for case_id, values in by_case.items():
        if len(values) < 2:
            continue
        mean = sum(values) / len(values)
        variance = sum((value - mean) ** 2 for value in values) / len(values)
        if variance**0.5 >= std_threshold:
            flaky.append(case_id)
    return sorted(flaky)


def _drop_threshold(limits: SuiteThresholds, metric: str, slice_name: str) -> float:
    if slice_name.startswith("tag:"):
        tag = slice_name.split(":", 1)[1]
        tagged = limits.per_tag_max_drop.get(tag, {})
        if metric in tagged:
            return tagged[metric]
        if "default" in tagged:
            return tagged["default"]
    if slice_name.startswith("severity:"):
        severity = slice_name.split(":", 1)[1]
        sev = limits.per_severity_max_drop.get(severity, {})
        if metric in sev:
            return sev[metric]
        if "default" in sev:
            return sev["default"]
    if metric in limits.max_drop:
        return limits.max_drop[metric]
    return limits.max_drop.get("default", 0.05)


def _metric_delta(
    *,
    metric: str,
    baseline_vals: list[float],
    candidate_vals: list[float],
    threshold: float,
    limits: SuiteThresholds,
    seed: int,
    slice_name: str,
) -> MetricDelta:
    deltas = paired_deltas(baseline_vals, candidate_vals)
    mean_delta, ci_low, ci_high = bootstrap_ci(
        deltas,
        samples=limits.bootstrap_samples,
        alpha=limits.significance_alpha,
        seed=seed,
    )
    p_value = paired_significance(deltas)
    baseline_mean = sum(baseline_vals) / len(baseline_vals) if baseline_vals else 0.0
    candidate_mean = sum(candidate_vals) / len(candidate_vals) if candidate_vals else 0.0
    drop = baseline_mean - candidate_mean
    significant = p_value < limits.significance_alpha and abs(mean_delta) >= limits.min_effect
    failed = drop > threshold and significant and ci_high < 0
    return MetricDelta(
        metric=metric,
        baseline=baseline_mean,
        candidate=candidate_mean,
        delta=candidate_mean - baseline_mean,
        ci_low=ci_low,
        ci_high=ci_high,
        p_value=p_value,
        significant=significant,
        threshold=threshold,
        failed=failed,
        slice_name=slice_name,
    )
