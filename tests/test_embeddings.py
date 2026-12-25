"""Embedding service tests."""

import numpy as np

from src.embeddings.embedding_service import EmbeddingService


class FakeModel:
    def encode(self, texts, **kwargs):
        assert kwargs["normalize_embeddings"] is True
        return np.asarray([[float(len(text)), 1.0] for text in texts])


def test_embedding_service_normalizes_output(monkeypatch) -> None:
    monkeypatch.setattr(
        "src.embeddings.embedding_service.get_embedding_model",
        lambda _: FakeModel(),
    )
    service = EmbeddingService("test-model")
    result = service.embed(["hello", "world"])
    assert result.dimension == 2
    assert result.vectors.shape == (2, 2)


def test_embedding_service_handles_empty_input(monkeypatch) -> None:
    monkeypatch.setattr(
        "src.embeddings.embedding_service.get_embedding_model",
        lambda _: FakeModel(),
    )
    result = EmbeddingService("test-model").embed([])
    assert result.vectors.shape == (0, 0)

