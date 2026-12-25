"""Embedding generation with normalized vectors."""

from dataclasses import dataclass

import numpy as np

from src.embeddings.embedding_model import get_embedding_model


@dataclass(frozen=True)
class EmbeddingResult:
    vectors: np.ndarray
    dimension: int


class EmbeddingService:
    def __init__(self, model_name: str):
        self.model_name = model_name
        self._model = get_embedding_model(model_name)

    def embed(self, texts: list[str], batch_size: int = 32) -> EmbeddingResult:
        if not texts:
            return EmbeddingResult(np.empty((0, 0), dtype=np.float32), 0)
        cleaned = [text.strip() for text in texts]
        if any(not text for text in cleaned):
            raise ValueError("Embedding input cannot contain empty text")
        vectors = self._model.encode(
            cleaned,
            batch_size=batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        vectors = np.asarray(vectors, dtype=np.float32)
        if vectors.ndim != 2 or vectors.shape[0] != len(texts):
            raise RuntimeError("Embedding model returned invalid output")
        return EmbeddingResult(vectors, vectors.shape[1])

