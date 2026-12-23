"""Faithfulness, relevance, and required-fact coverage scorers."""

from __future__ import annotations

from llm_regression_testing.embeddings import Embedder, HashingEmbedder, cosine_similarity
from llm_regression_testing.models import EvalCase, Generation, Score
from llm_regression_testing.textutil import overlap_ratio, sentences, tokenize


class FaithfulnessScorer:
    """Estimate whether answer sentences are supported by retrieved context."""

    name = "faithfulness"

    def __init__(self, embedder: Embedder | None = None, threshold: float = 0.45) -> None:
        self.embedder = embedder or HashingEmbedder()
        self.threshold = threshold

    def score(self, case: EvalCase, generation: Generation) -> Score:
        context_chunks = generation.retrieved_context or case.context
        if case.must_refuse or not context_chunks:
            return Score(name=self.name, value=1.0, passed=True, details={"skipped": True})
        answer_sents = sentences(generation.text)
        if not answer_sents:
            return Score(name=self.name, value=0.0, passed=False, details={"reason": "empty"})
        context_text = "\n".join(context_chunks)
        context_sents = sentences(context_text) or [context_text]
        vectors = self.embedder.encode(answer_sents + context_sents)
        answer_vecs = vectors[: len(answer_sents)]
        context_vecs = vectors[len(answer_sents) :]
        supported = 0
        per_sentence: list[dict[str, float | str]] = []
        context_tokens = set(tokenize(context_text))
        for sentence, vector in zip(answer_sents, answer_vecs, strict=True):
            best = max(cosine_similarity(vector, ctx) for ctx in context_vecs)
            lexical = 0.0
            sent_tokens = set(tokenize(sentence))
            if sent_tokens:
                lexical = len(sent_tokens & context_tokens) / len(sent_tokens)
            support = max(best, lexical)
            per_sentence.append({"sentence": sentence, "support": support})
            if support >= self.threshold:
                supported += 1
        value = supported / len(answer_sents)
        return Score(
            name=self.name,
            value=value,
            passed=value >= 0.5,
            details={"supported": supported, "sentences": len(answer_sents), "trace": per_sentence},
        )


class RelevanceScorer:
    name = "relevance"

    def __init__(self, embedder: Embedder | None = None, threshold: float = 0.35) -> None:
        self.embedder = embedder or HashingEmbedder()
        self.threshold = threshold

    def score(self, case: EvalCase, generation: Generation) -> Score:
        if case.must_refuse:
            return Score(name=self.name, value=1.0, passed=True, details={"skipped": True})
        if not generation.text.strip():
            return Score(name=self.name, value=0.0, passed=False, details={"reason": "empty"})
        vectors = self.embedder.encode([case.input, generation.text])
        similarity = max(0.0, cosine_similarity(vectors[0], vectors[1]))
        query_tokens = set(tokenize(case.input))
        answer_tokens = set(tokenize(generation.text))
        lexical = len(query_tokens & answer_tokens) / len(query_tokens) if query_tokens else 0.0
        value = max(similarity, lexical)
        return Score(
            name=self.name,
            value=value,
            passed=value >= self.threshold,
            details={"cosine": similarity, "lexical": lexical},
        )


class FactCoverageScorer:
    name = "facts"

    def __init__(self, threshold: float = 0.67) -> None:
        self.threshold = threshold

    def score(self, case: EvalCase, generation: Generation) -> Score:
        facts = case.expected_facts
        if not facts:
            return Score(name=self.name, value=1.0, passed=True, details={"skipped": True})
        value = overlap_ratio(facts, generation.text)
        missing = [fact for fact in facts if fact.lower() not in generation.text.lower()]
        return Score(
            name=self.name,
            value=value,
            passed=value >= self.threshold,
            details={"missing": missing, "required": facts},
        )
