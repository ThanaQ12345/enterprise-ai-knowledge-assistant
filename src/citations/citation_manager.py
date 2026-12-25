"""Validate and format citations from retrieved chunks."""

from typing import Any


class CitationManager:
    def build(self, retrieved: list[dict[str, Any]]) -> list[dict[str, Any]]:
        citations: list[dict[str, Any]] = []
        seen: set[tuple[str, int | None, str]] = set()
        for record in retrieved:
            page = record.get("page_number")
            section = record.get("section")
            key = (record["document_id"], page or 0, section or "")
            if key in seen:
                continue
            seen.add(key)
            citations.append(
                {
                    "document_id": record["document_id"],
                    "filename": record["filename"],
                    "page_number": page,
                    "section": section,
                    "excerpt": record["text"][:500],
                }
            )
        return citations

