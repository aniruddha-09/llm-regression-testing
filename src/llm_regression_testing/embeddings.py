"""Embedding backends used by semantic scorers."""

from __future__ import annotations

import hashlib
from typing import Protocol

import numpy as np
from numpy.typing import NDArray


class Embedder(Protocol):
    def encode(self, texts: list[str]) -> NDArray[np.float64]:
        """Return L2-normalised row vectors."""


class HashingEmbedder:
    """Deterministic bag-of-hashed-ngrams embedder for tests and offline CI."""

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    def encode(self, texts: list[str]) -> NDArray[np.float64]:
        vectors = np.zeros((len(texts), self.dim), dtype=np.float64)
        for row, text in enumerate(texts):
            tokens = text.lower().split()
            grams = tokens + [" ".join(tokens[i : i + 2]) for i in range(max(0, len(tokens) - 1))]
            for gram in grams:
                digest = hashlib.sha256(gram.encode("utf-8")).digest()
                index = int.from_bytes(digest[:4], "little") % self.dim
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                vectors[row, index] += sign
            norm = np.linalg.norm(vectors[row])
            if norm > 0:
                vectors[row] /= norm
        return vectors


class SentenceTransformerEmbedder:
    """Local sentence-transformers encoder with an in-memory cache."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self._model = SentenceTransformer(model_name)
        self._cache: dict[str, NDArray[np.float64]] = {}

    def encode(self, texts: list[str]) -> NDArray[np.float64]:
        missing = [text for text in texts if text not in self._cache]
        if missing:
            encoded = self._model.encode(
                missing,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            for text, vector in zip(missing, encoded, strict=True):
                self._cache[text] = np.asarray(vector, dtype=np.float64)
        return np.vstack([self._cache[text] for text in texts])


def cosine_similarity(a: NDArray[np.float64], b: NDArray[np.float64]) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


_DEFAULT_EMBEDDER: Embedder | None = None


def load_embedder(prefer_transformer: bool = True) -> Embedder:
    """Load the sentence encoder, falling back to hashing if it is unavailable."""
    global _DEFAULT_EMBEDDER
    if _DEFAULT_EMBEDDER is not None and prefer_transformer:
        return _DEFAULT_EMBEDDER
    if prefer_transformer:
        try:
            embedder: Embedder = SentenceTransformerEmbedder()
            _DEFAULT_EMBEDDER = embedder
            return embedder
        except Exception:
            return HashingEmbedder()
    return HashingEmbedder()
