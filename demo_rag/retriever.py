"""Hybrid BM25 + embedding retriever over the synthetic policy corpus."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

from llm_regression_testing.embeddings import Embedder, HashingEmbedder, cosine_similarity
from llm_regression_testing.textutil import tokenize

CORPUS_DIR = Path(__file__).resolve().parent / "corpus"


@dataclass
class Passage:
    doc_id: str
    text: str


def load_corpus(directory: Path | None = None) -> list[Passage]:
    root = directory or CORPUS_DIR
    passages: list[Passage] = []
    for path in sorted(root.glob("*.md")):
        text = path.read_text(encoding="utf-8").strip()
        chunks = [chunk.strip() for chunk in text.split("\n## ") if chunk.strip()]
        for index, chunk in enumerate(chunks):
            body = chunk if chunk.startswith("#") else f"## {chunk}"
            passages.append(Passage(doc_id=f"{path.stem}:{index}", text=body))
    return passages


class HybridRetriever:
    def __init__(
        self,
        passages: list[Passage] | None = None,
        embedder: Embedder | None = None,
        *,
        k: int = 4,
        bm25_weight: float = 0.55,
        degrade: bool = False,
    ) -> None:
        self.passages = passages or load_corpus()
        self.embedder = embedder or HashingEmbedder()
        self.k = 1 if degrade else k
        self.bm25_weight = 1.0 if degrade else bm25_weight
        self.degrade = degrade
        tokenized = [tokenize(passage.text) or ["empty"] for passage in self.passages]
        self._bm25 = BM25Okapi(tokenized)
        self._vectors = self.embedder.encode([passage.text for passage in self.passages])

    def retrieve(self, query: str) -> list[Passage]:
        if self.degrade:
            # Intentionally weak: return the first k passages, ignoring the query.
            return self.passages[: self.k]
        bm25_scores = np.asarray(
            self._bm25.get_scores(tokenize(query) or ["empty"]), dtype=np.float64
        )
        if bm25_scores.max() > 0:
            bm25_scores = bm25_scores / bm25_scores.max()
        query_vec = self.embedder.encode([query])[0]
        dense = np.asarray(
            [cosine_similarity(query_vec, vector) for vector in self._vectors],
            dtype=np.float64,
        )
        dense = (dense + 1.0) / 2.0
        hybrid = self.bm25_weight * bm25_scores + (1.0 - self.bm25_weight) * dense
        order = np.argsort(-hybrid)[: self.k]
        return [self.passages[int(index)] for index in order]
