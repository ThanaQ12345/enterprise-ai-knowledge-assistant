"""Document upload, extraction, chunking, and indexing."""

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from src.database.conversation_repository import ConversationRepository
from src.database.models import DocumentMetadata
from src.document_processor.chunking import chunk_text
from src.document_processor.docx_processor import extract_docx
from src.document_processor.pdf_processor import extract_pdf
from src.embeddings.embedding_service import EmbeddingService
from src.utils.validators import validate_file_size, validate_filename
from src.vector_store.faiss_store import FaissStore


class DuplicateDocumentError(ValueError):
    pass


@dataclass(frozen=True)
class DocumentUploadResult:
    document: DocumentMetadata
    chunk_count: int


class DocumentService:
    def __init__(
        self,
        embeddings: EmbeddingService,
        store: FaissStore,
        repository: ConversationRepository,
        upload_dir: Path,
        chunk_size: int,
        chunk_overlap: int,
        max_upload_mb: int,
    ):
        self.embeddings = embeddings
        self.store = store
        self.repository = repository
        self.upload_dir = upload_dir
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.max_upload_mb = max_upload_mb

    def process_upload(self, filename: str, content: bytes) -> DocumentUploadResult:
        filename = validate_filename(filename)
        validate_file_size(len(content), self.max_upload_mb)
        digest = sha256(content).hexdigest()
        duplicate = self.repository.find_document_by_hash(digest)
        if duplicate:
            raise DuplicateDocumentError(
                f"{filename} duplicates {duplicate.filename}"
            )
        document_id = str(uuid4())
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        stored_path = self.upload_dir / f"{document_id}_{filename}"
        stored_path.write_bytes(content)
        try:
            if stored_path.suffix.lower() == ".pdf":
                extracted = extract_pdf(stored_path)
            else:
                extracted = extract_docx(stored_path)
            chunks: list[dict] = []
            chunk_index = 0
            for entry in extracted:
                for chunk in chunk_text(
                    entry.text, self.chunk_size, self.chunk_overlap
                ):
                    chunks.append(
                        {
                            "text": chunk.text,
                            "document_id": document_id,
                            "filename": filename,
                            "page_number": entry.page_number or None,
                            "section": entry.section,
                            "chunk_index": chunk_index,
                        }
                    )
                    chunk_index += 1
            if not chunks:
                raise ValueError("No text chunks could be generated")
            vectors = self.embeddings.embed(
                [chunk["text"] for chunk in chunks]
            ).vectors
            self.store.add(vectors, chunks)
            metadata = DocumentMetadata(
                document_id=document_id,
                filename=filename,
                sha256=digest,
                file_type=stored_path.suffix.lower().lstrip("."),
                chunk_count=len(chunks),
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            self.repository.add_document(metadata)
            return DocumentUploadResult(metadata, len(chunks))
        except Exception:
            if stored_path.exists():
                stored_path.unlink()
            raise

    def delete_document(self, document_id: str) -> None:
        self.store.delete_document(document_id)
        self.repository.delete_document(document_id)
        for path in self.upload_dir.glob(f"{document_id}_*"):
            path.unlink()

    def list_documents(self) -> list[DocumentMetadata]:
        return self.repository.list_documents()

