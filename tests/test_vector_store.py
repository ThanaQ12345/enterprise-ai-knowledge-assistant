"""FAISS storage tests."""

from pathlib import Path

import numpy as np

from src.vector_store.faiss_store import FaissStore


def test_faiss_add_search_persist_and_delete(tmp_path: Path) -> None:
    index_path = tmp_path / "index.faiss"
    metadata_path = tmp_path / "metadata.json"
    store = FaissStore(index_path, metadata_path, "test-model", 2)
    records = [
        {
            "document_id": "doc-1",
            "filename": "one.pdf",
            "text": "first",
            "page_number": 1,
            "section": "Page 1",
        },
        {
            "document_id": "doc-2",
            "filename": "two.pdf",
            "text": "second",
            "page_number": 2,
            "section": "Page 2",
        },
    ]
    store.add(np.asarray([[1, 0], [0, 1]], dtype=np.float32), records)
    assert store.search(np.asarray([1, 0]), top_k=1)[0]["document_id"] == "doc-1"
    reloaded = FaissStore(index_path, metadata_path, "test-model", 2)
    assert reloaded.search(np.asarray([0, 1]), top_k=1)[0]["document_id"] == "doc-2"
    reloaded.delete_document("doc-1")
    assert reloaded.search(np.asarray([1, 0]), top_k=1)[0]["document_id"] == "doc-2"


def test_faiss_filters_document_id(tmp_path: Path) -> None:
    store = FaissStore(
        tmp_path / "index.faiss", tmp_path / "metadata.json", "test-model", 2
    )
    store.add(
        np.asarray([[1, 0], [0.9, 0.1]], dtype=np.float32),
        [
            {"document_id": "a", "filename": "a.pdf", "text": "a"},
            {"document_id": "b", "filename": "b.pdf", "text": "b"},
        ],
    )
    result = store.search(np.asarray([1, 0]), top_k=1, document_id="b")
    assert result[0]["document_id"] == "b"


def test_faiss_delete_only_document(tmp_path: Path) -> None:
    store = FaissStore(
        tmp_path / "index.faiss", tmp_path / "metadata.json", "test-model", 2
    )
    store.add(
        np.asarray([[1, 0]], dtype=np.float32),
        [{"document_id": "a", "filename": "a.pdf", "text": "a"}],
    )

    store.delete_document("a")

    assert store.search(np.asarray([1, 0]), top_k=1) == []


def test_faiss_hybrid_search_prioritizes_exact_terms(tmp_path: Path) -> None:
    store = FaissStore(
        tmp_path / "index.faiss", tmp_path / "metadata.json", "test-model", 2
    )
    store.add(
        np.asarray([[1, 0], [0, 1]], dtype=np.float32),
        [
            {"document_id": "a", "filename": "a.pdf", "text": "general content"},
            {
                "document_id": "b",
                "filename": "b.pdf",
                "text": "Software Engineer | HTC Global Services | December 2020",
            },
        ],
    )

    results = store.search_hybrid(
        "start date at HTC Global Services",
        np.asarray([1, 0], dtype=np.float32),
        top_k=1,
    )

    assert results[0]["document_id"] == "b"

