"""Scorer protocol."""

from __future__ import annotations

from typing import Protocol

from llm_regression_testing.models import EvalCase, Generation, Score


class Scorer(Protocol):
    name: str

    def score(self, case: EvalCase, generation: Generation) -> Score:
        """Score one generation against a case."""
