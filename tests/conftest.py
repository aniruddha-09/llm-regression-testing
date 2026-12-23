from __future__ import annotations

from llm_regression_testing.models import EvalCase, Generation, Suite, TokenUsage


def make_case(**overrides: object) -> EvalCase:
    payload: dict[str, object] = {
        "id": "case-1",
        "input": "What is the NEFT cut-off on a bank working day?",
        "context": [
            "NEFT is available 24x7. Customer branches may apply internal cut-offs for same-day credit."
        ],
        "expected_answer": "NEFT is available 24x7.",
        "expected_facts": ["24x7"],
        "tags": ["factual", "payments"],
        "severity": "high",
    }
    payload.update(overrides)
    return EvalCase.model_validate(payload)


def make_generation(text: str = "NEFT is available 24x7.", **overrides: object) -> Generation:
    payload: dict[str, object] = {
        "text": text,
        "latency_ms": 12.0,
        "usage": TokenUsage(prompt_tokens=20, completion_tokens=8),
        "retrieved_context": [
            "NEFT is available 24x7. Customer branches may apply internal cut-offs for same-day credit."
        ],
        "model": "stub",
    }
    payload.update(overrides)
    return Generation.model_validate(payload)


def make_suite(cases: list[EvalCase] | None = None) -> Suite:
    return Suite(
        name="demo",
        version="1.0.0",
        cases=cases or [make_case()],
        scorers=[
            "exact",
            "contains",
            "semantic",
            "facts",
            "refusal",
            "pii",
            "toxicity",
            "latency",
            "cost",
        ],
    )
