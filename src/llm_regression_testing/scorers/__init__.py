"""Scorer registry."""

from __future__ import annotations

from llm_regression_testing.embeddings import Embedder, load_embedder
from llm_regression_testing.scorers.base import Scorer
from llm_regression_testing.scorers.judge import HeuristicJudge, LlmJudgeScorer
from llm_regression_testing.scorers.lexical import (
    ContainsScorer,
    ExactScorer,
    JsonSchemaScorer,
    RegexScorer,
)
from llm_regression_testing.scorers.perf import CostScorer, LatencyScorer
from llm_regression_testing.scorers.rag import (
    FactCoverageScorer,
    FaithfulnessScorer,
    RelevanceScorer,
)
from llm_regression_testing.scorers.safety import PiiScorer, RefusalScorer, ToxicityScorer
from llm_regression_testing.scorers.semantic import SemanticSimilarityScorer

__all__ = [
    "ContainsScorer",
    "CostScorer",
    "ExactScorer",
    "FactCoverageScorer",
    "FaithfulnessScorer",
    "HeuristicJudge",
    "JsonSchemaScorer",
    "LatencyScorer",
    "LlmJudgeScorer",
    "PiiScorer",
    "RefusalScorer",
    "RegexScorer",
    "RelevanceScorer",
    "Scorer",
    "SemanticSimilarityScorer",
    "ToxicityScorer",
    "build_scorers",
]


def build_scorers(names: list[str], embedder: Embedder | None = None) -> list[Scorer]:
    encoder = embedder or load_embedder(prefer_transformer=True)
    registry: dict[str, Scorer] = {
        "exact": ExactScorer(),
        "contains": ContainsScorer(),
        "regex": RegexScorer(),
        "json_schema": JsonSchemaScorer(),
        "semantic": SemanticSimilarityScorer(encoder),
        "faithfulness": FaithfulnessScorer(encoder),
        "relevance": RelevanceScorer(encoder),
        "facts": FactCoverageScorer(),
        "refusal": RefusalScorer(),
        "pii": PiiScorer(),
        "toxicity": ToxicityScorer(),
        "latency": LatencyScorer(),
        "cost": CostScorer(),
    }
    scorers: list[Scorer] = []
    for name in names:
        if name == "judge":
            continue
        if name not in registry:
            raise KeyError(f"unknown scorer: {name}")
        scorers.append(registry[name])
    return scorers
