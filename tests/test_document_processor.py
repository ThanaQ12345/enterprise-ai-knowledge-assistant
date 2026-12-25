"""Document extraction and chunking tests."""

from pathlib import Path

import fitz
import pytest
from docx import Document

from src.document_processor.chunking import chunk_text
from src.document_processor.docx_processor import extract_docx
from src.document_processor.pdf_processor import extract_pdf


def test_chunk_text_overlaps(tmp_path: Path) -> None:
    chunks = chunk_text("abcdefghij", chunk_size=6, overlap=2)
    assert [chunk.text for chunk in chunks] == ["abcdef", "efghij"]


def test_chunk_text_rejects_invalid_overlap() -> None:
    with pytest.raises(ValueError):
        chunk_text("text", chunk_size=5, overlap=5)


def test_pdf_extracts_page_metadata(tmp_path: Path) -> None:
    path = tmp_path / "sample.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Annual leave is 20 days.")
    document.save(path)
    document.close()
    pages = extract_pdf(path)
    assert pages[0].page_number == 1
    assert "Annual leave" in pages[0].text


def test_pdf_rejects_scanned_empty_document(tmp_path: Path) -> None:
    path = tmp_path / "empty.pdf"
    document = fitz.open()
    document.new_page()
    document.save(path)
    document.close()
    with pytest.raises(ValueError, match="OCR"):
        extract_pdf(path)


def test_docx_extracts_paragraph_and_table(tmp_path: Path) -> None:
    path = tmp_path / "sample.docx"
    document = Document()
    document.add_paragraph("Policy overview")
    table = document.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Leave"
    table.rows[0].cells[1].text = "20 days"
    document.save(path)
    entries = extract_docx(path)
    assert any("Policy overview" in entry.text for entry in entries)
    assert any("20 days" in entry.text for entry in entries)

