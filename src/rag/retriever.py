"""Semantic retrieval from FAISS."""

from typing import Any

from src.embeddings.embedding_service import EmbeddingService
from src.vector_store.faiss_store import FaissStore


class Retriever:
    def __init__(self, embeddings: EmbeddingService, store: FaissStore):
        self.embeddings = embeddings
        self.store = store

    def retrieve(
        self, question: str, top_k: int = 4, document_id: str | None = None
    ) -> list[dict[str, Any]]:
        result = self.embeddings.embed([question])
        return self.store.search_hybrid(
            question,
            result.vectors[0],
            top_k,
            document_id,
        )

