"""Latency and token-cost scorers."""

from __future__ import annotations

from llm_regression_testing.models import EvalCase, Generation, Score


class LatencyScorer:
    name = "latency"

    def __init__(self, budget_ms: float = 15000.0) -> None:
        self.budget_ms = budget_ms

    def score(self, case: EvalCase, generation: Generation) -> Score:
        budget = float(case.metadata.get("latency_budget_ms", self.budget_ms))
        latency = generation.latency_ms
        # Map latency into a 0-1 score that is 1.0 at 0 ms and 0.0 at 2x budget.
        value = max(0.0, min(1.0, 1.0 - (latency / (2.0 * budget))))
        return Score(
            name=self.name,
            value=value,
            passed=latency <= budget,
            details={"latency_ms": latency, "budget_ms": budget},
            higher_is_better=True,
        )


class CostScorer:
    name = "cost"

    def __init__(self, budget_usd: float = 0.05) -> None:
        self.budget_usd = budget_usd

    def score(self, case: EvalCase, generation: Generation) -> Score:
        budget = float(case.metadata.get("cost_budget_usd", self.budget_usd))
        cost = generation.cost_usd
        tokens = generation.usage.total_tokens
        if budget <= 0:
            value = 1.0 if cost <= 0 else 0.0
        else:
            value = max(0.0, min(1.0, 1.0 - (cost / (2.0 * budget))))
        return Score(
            name=self.name,
            value=value,
            passed=cost <= budget,
            details={"cost_usd": cost, "budget_usd": budget, "tokens": tokens},
        )
