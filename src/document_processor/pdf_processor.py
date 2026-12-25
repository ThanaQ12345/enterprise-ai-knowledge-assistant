"""PDF extraction with page-level metadata."""

from dataclasses import dataclass
from pathlib import Path

import pymupdf as fitz

from src.document_processor.text_cleaner import clean_text


@dataclass(frozen=True)
class ExtractedPage:
    text: str
    page_number: int
    section: str


def extract_pdf(path: Path) -> list[ExtractedPage]:
    pages: list[ExtractedPage] = []
    try:
        document = fitz.open(path)
    except Exception as exc:
        raise ValueError("The PDF could not be opened") from exc
    try:
        if document.page_count == 0:
            raise ValueError("The PDF contains no pages")
        for index in range(document.page_count):
            text = clean_text(document[index].get_text("text"))
            pages.append(ExtractedPage(text, index + 1, f"Page {index + 1}"))
    finally:
        document.close()
    if not any(page.text for page in pages):
        raise ValueError("The PDF contains no extractable text; OCR may be required")
    return pages

