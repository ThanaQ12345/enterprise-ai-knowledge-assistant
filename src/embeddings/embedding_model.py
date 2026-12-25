"""Cached Sentence Transformer model."""

import hashlib
from functools import lru_cache
from typing import Any

import numpy as np

from src.utils.logger import get_logger


class HashEmbeddingModel:
    """Deterministic local fallback when Sentence Transformers cannot load."""

    dimension = 384

    def encode(
        self,
        texts: list[str],
        *,
        normalize_embeddings: bool,
        convert_to_numpy: bool,
        show_progress_bar: bool,
        **kwargs: Any,
    ) -> np.ndarray:
        del normalize_embeddings, convert_to_numpy, show_progress_bar, kwargs
        vectors = np.zeros((len(texts), self.dimension), dtype=np.float32)
        for row, text in enumerate(texts):
            normalized = text.lower()
            features = normalized.split() or [normalized]
            for feature in features:
                for index in range(0, max(1, len(feature) - 2)):
                    gram = feature[index : index + 3]
                    digest = hashlib.blake2b(
                        gram.encode("utf-8"), digest_size=4
                    ).digest()
                    column = int.from_bytes(digest, "little") % self.dimension
                    vectors[row, column] += 1.0
            norm = np.linalg.norm(vectors[row])
            if norm:
                vectors[row] /= norm
        return vectors


@lru_cache(maxsize=2)
def get_embedding_model(model_name: str) -> Any:
    """Load Sentence Transformers lazily so tests can remain dependency-light."""
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(model_name)
    except ImportError as exc:
        get_logger(__name__).warning(
            "Sentence Transformers unavailable; using deterministic fallback: %s",
            exc,
        )
        return HashEmbeddingModel()

