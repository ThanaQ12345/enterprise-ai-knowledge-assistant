"""FAISS index with validated metadata."""

import re
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from src.vector_store.metadata_store import MetadataStore


class FaissStore:
    def __init__(
        self,
        index_path: Path,
        metadata_path: Path,
        embedding_model: str,
        dimension: int,
    ):
        self.index_path = index_path
        self.embedding_model = embedding_model
        self.dimension = dimension
        self.metadata_store = MetadataStore(metadata_path)
        self.index = faiss.IndexFlatIP(dimension)
        self.metadata = self.metadata_store.load()
        self._validate_and_load()

    def _validate_and_load(self) -> None:
        if self.metadata["model"] and (
            self.metadata["model"] != self.embedding_model
            or self.metadata["dimension"] != self.dimension
        ):
            raise RuntimeError("FAISS index is incompatible with the embedding model")
        if not self.index_path.exists():
            return
        try:
            loaded = faiss.read_index(str(self.index_path))
        except Exception as exc:
            raise RuntimeError("FAISS index could not be loaded") from exc
        if loaded.d != self.dimension:
            raise RuntimeError("FAISS index dimension mismatch")
        if loaded.ntotal != len(self.metadata["records"]):
            raise RuntimeError("FAISS vectors and metadata are out of sync")
        self.index = loaded

    def add(self, vectors: np.ndarray, records: list[dict[str, Any]]) -> None:
        if vectors.ndim != 2 or vectors.shape[1] != self.dimension:
            raise ValueError("Embedding dimension mismatch")
        if vectors.shape[0] != len(records):
            raise ValueError("Vector and metadata counts differ")
        if vectors.shape[0] == 0:
            return
        self.index.add(vectors.astype(np.float32))
        self.metadata["records"].extend(records)
        self.metadata["model"] = self.embedding_model
        self.metadata["dimension"] = self.dimension
        self._persist()

    def search(
        self, vector: np.ndarray, top_k: int = 4, document_id: str | None = None
    ) -> list[dict[str, Any]]:
        if self.index.ntotal == 0:
            return []
        query = np.asarray(vector, dtype=np.float32).reshape(1, -1)
        if query.shape[1] != self.dimension:
            raise ValueError("Query embedding dimension mismatch")
        candidate_count = min(max(top_k * 10, top_k), self.index.ntotal)
        scores, indices = self.index.search(query, candidate_count)
        results: list[dict[str, Any]] = []
        for score, index in zip(scores[0], indices[0]):
            if index < 0:
                continue
            record = self.metadata["records"][int(index)]
            if document_id and record.get("document_id") != document_id:
                continue
            result = dict(record)
            result["score"] = float(score)
            results.append(result)
            if len(results) == top_k:
                break
        return results

    def search_hybrid(
        self,
        query: str,
        vector: np.ndarray,
        top_k: int = 4,
        document_id: str | None = None,
    ) -> list[dict[str, Any]]:
        semantic_results = self.search(
            vector,
            top_k=max(top_k * 4, top_k),
            document_id=document_id,
        )
        normalized_query = re.sub(r"[^a-z0-9]+", " ", query.lower()).strip()
        query_terms = {
            term
            for term in normalized_query.split()
            if len(term) > 2
            and term not
            in {"the", "and", "for", "from", "when", "where", "what", "with"}
        }
        lexical_matches: list[tuple[int, dict[str, Any]]] = []
        for index, record in enumerate(self.metadata["records"]):
            if document_id and record.get("document_id") != document_id:
                continue
            text = re.sub(r"[^a-z0-9]+", " ", record.get("text", "").lower())
            matched_terms = query_terms.intersection(text.split())
            if len(matched_terms) >= 2:
                lexical_matches.append((len(matched_terms), record))

        if not lexical_matches:
            return semantic_results[:top_k]

        lexical_matches.sort(key=lambda match: match[0], reverse=True)
        results = [record for _, record in lexical_matches]
        lexical_ids = {
            (record.get("document_id"), record.get("text"))
            for record in results
        }
        results.extend(
            result
            for result in semantic_results
            if (result.get("document_id"), result.get("text")) not in lexical_ids
        )
        return results[:top_k]

    def delete_document(self, document_id: str) -> None:
        keep_indices = [
            i
            for i, record in enumerate(self.metadata["records"])
            if record.get("document_id") != document_id
        ]
        if len(keep_indices) == len(self.metadata["records"]):
            return
        vectors = None
        if keep_indices:
            vectors = np.vstack(
                [self.index.reconstruct(i) for i in keep_indices]
            ).astype(np.float32)
        self.index = faiss.IndexFlatIP(self.dimension)
        if vectors is not None:
            self.index.add(vectors)
        self.metadata["records"] = [
            self.metadata["records"][i] for i in keep_indices
        ]
        self._persist()

    def _persist(self) -> None:
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.index_path.with_suffix(self.index_path.suffix + ".tmp")
        faiss.write_index(self.index, str(temporary))
        temporary.replace(self.index_path)
        self.metadata_store.save(self.metadata)

