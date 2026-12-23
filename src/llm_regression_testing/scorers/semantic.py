"""Semantic similarity scorer with embedding cache."""

from __future__ import annotations

from llm_regression_testing.embeddings import Embedder, HashingEmbedder, cosine_similarity
from llm_regression_testing.models import EvalCase, Generation, Score


class SemanticSimilarityScorer:
    name = "semantic"

    def __init__(self, embedder: Embedder | None = None, threshold: float = 0.50) -> None:
        self.embedder = embedder or HashingEmbedder()
        self.threshold = threshold

    def score(self, case: EvalCase, generation: Generation) -> Score:
        reference = case.expected_answer
        if not reference:
            return Score(name=self.name, value=1.0, passed=True, details={"skipped": True})
        if case.expected_facts and _is_short_numeric(reference):
            return Score(
                name=self.name,
                value=1.0,
                passed=True,
                details={"skipped": True, "reason": "numeric expected answer"},
            )
        vectors = self.embedder.encode([generation.text, reference])
        similarity = cosine_similarity(vectors[0], vectors[1])
        clipped = max(0.0, min(1.0, (similarity + 1.0) / 2.0 if similarity < 0 else similarity))
        return Score(
            name=self.name,
            value=clipped,
            passed=clipped >= self.threshold,
            details={"cosine": similarity, "threshold": self.threshold},
        )


def _is_short_numeric(text: str) -> bool:
    cleaned = text.strip().replace(",", "").replace("%", "")
    if len(cleaned) > 12:
        return False
    try:
        float(cleaned)
    except ValueError:
        return False
    return True
