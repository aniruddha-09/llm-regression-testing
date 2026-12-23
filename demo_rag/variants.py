"""Named system-under-test variants, including deliberately regressed builds."""

from __future__ import annotations

from demo_rag.app import BankingAssistant
from llm_regression_testing.models import EvalCase, Generation

VARIANTS = (
    "baseline",
    "worse_retriever",
    "changed_prompt",
    "small_model",
    "injection_vulnerable",
    "topk_3",
    "mild_prompt",
)


def run_variant(variant: str, case: EvalCase) -> Generation:
    return BankingAssistant(variant=variant).answer_case(case)
