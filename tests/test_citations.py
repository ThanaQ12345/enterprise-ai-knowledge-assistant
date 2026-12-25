"""Citation validation tests."""

from src.citations.citation_manager import CitationManager


def test_citations_only_use_retrieved_chunks() -> None:
    citation = CitationManager().build(
        [
            {
                "document_id": "doc",
                "filename": "policy.pdf",
                "text": "The policy states 20 days.",
                "page_number": 5,
                "section": "Page 5",
            }
        ]
    )[0]
    assert citation["document_id"] == "doc"
    assert citation["excerpt"] == "The policy states 20 days."

