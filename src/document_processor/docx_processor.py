"""DOCX extraction preserving paragraph and table context."""

from dataclasses import dataclass
from pathlib import Path

from docx import Document

from src.document_processor.text_cleaner import clean_text


@dataclass(frozen=True)
class ExtractedSection:
    text: str
    page_number: int
    section: str


def extract_docx(path: Path) -> list[ExtractedSection]:
    try:
        document = Document(path)
    except Exception as exc:
        raise ValueError("The DOCX could not be opened") from exc
    entries: list[ExtractedSection] = []
    paragraph_index = 0
    for paragraph in document.paragraphs:
        text = clean_text(paragraph.text)
        if text:
            paragraph_index += 1
            entries.append(ExtractedSection(text, 0, f"Paragraph {paragraph_index}"))
    table_index = 0
    for table in document.tables:
        table_index += 1
        rows = [
            " | ".join(cell.text.strip() for cell in row.cells)
            for row in table.rows
        ]
        text = clean_text("\n".join(rows))
        if text:
            entries.append(ExtractedSection(text, 0, f"Table {table_index}"))
    if not entries:
        raise ValueError("The DOCX contains no extractable text")
    return entries
