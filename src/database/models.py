"""Database data models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Conversation:
    id: int
    title: str
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class Message:
    id: int
    conversation_id: int
    role: str
    content: str
    provider: str | None
    created_at: str


@dataclass(frozen=True)
class DocumentMetadata:
    document_id: str
    filename: str
    sha256: str
    file_type: str
    chunk_count: int
    created_at: str

