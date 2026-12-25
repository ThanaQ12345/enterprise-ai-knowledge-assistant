"""File and input validation helpers."""

from pathlib import Path

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def validate_filename(filename: str) -> str:
    name = Path(filename).name
    if not name or name != filename:
        raise ValueError("Invalid filename")
    suffix = Path(name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Only PDF and DOCX files are supported")
    return name


def validate_file_size(size_bytes: int, max_mb: int) -> None:
    if size_bytes <= 0:
        raise ValueError("The uploaded file is empty")
    if size_bytes > max_mb * 1024 * 1024:
        raise ValueError(f"File exceeds the {max_mb} MB upload limit")

