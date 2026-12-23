"""Strict and weighted pass decisions."""

from __future__ import annotations

from llm_regression_testing.models import CaseResult, PassPolicy, Score


def weighted_score(scores: list[Score], policy: PassPolicy) -> float:
    if not scores:
        return 0.0
    total_weight = 0.0
    total = 0.0
    values = {score.name: score.value for score in scores}
    for name, weight in policy.weights.items():
        if name not in values:
            continue
        total += weight * values[name]
        total_weight += weight
    if total_weight == 0.0:
        return sum(score.value for score in scores) / len(scores)
    return total / total_weight


def weighted_passed(case: CaseResult, policy: PassPolicy) -> bool:
    if case.error:
        return False
    by_name = {score.name: score for score in case.scores}
    for name in policy.required:
        score = by_name.get(name)
        if score is not None and not score.passed:
            return False
    return case.weighted_score >= policy.weighted_threshold


def apply_pass_policy(case: CaseResult, policy: PassPolicy) -> CaseResult:
    score = weighted_score(case.scores, policy)
    updated = case.model_copy(update={"weighted_score": score})
    return updated.model_copy(update={"weighted_passed": weighted_passed(updated, policy)})
