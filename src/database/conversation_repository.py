"""Parameterized SQLite repository."""

from datetime import datetime, timezone
from pathlib import Path

from src.database.db import connect
from src.database.models import Conversation, DocumentMetadata, Message


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ConversationRepository:
    def __init__(self, database_path: Path):
        self.database_path = database_path

    def _connection(self):
        return connect(self.database_path)

    def create_conversation(self, title: str = "New conversation") -> int:
        now = _now()
        with self._connection() as connection:
            cursor = connection.execute(
                "INSERT INTO conversations(title,created_at,updated_at) VALUES(?,?,?)",
                (title, now, now),
            )
            return int(cursor.lastrowid)

    def list_conversations(self) -> list[Conversation]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM conversations ORDER BY updated_at DESC"
            ).fetchall()
        return [Conversation(**dict(row)) for row in rows]

    def conversation_exists(self, conversation_id: int) -> bool:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT 1 FROM conversations WHERE id=?", (conversation_id,)
            ).fetchone()
        return row is not None

    def rename_conversation(self, conversation_id: int, title: str) -> None:
        with self._connection() as connection:
            connection.execute(
                "UPDATE conversations SET title=?,updated_at=? WHERE id=?",
                (title, _now(), conversation_id),
            )

    def delete_conversation(self, conversation_id: int) -> None:
        with self._connection() as connection:
            connection.execute(
                "DELETE FROM conversations WHERE id=?", (conversation_id,)
            )

    def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str,
        provider: str | None = None,
    ) -> int:
        now = _now()
        with self._connection() as connection:
            cursor = connection.execute(
                """INSERT INTO messages(
                   conversation_id,role,content,provider,created_at)
                   VALUES(?,?,?,?,?)""",
                (conversation_id, role, content, provider, now),
            )
            connection.execute(
                "UPDATE conversations SET updated_at=? WHERE id=?",
                (now, conversation_id),
            )
            return int(cursor.lastrowid)

    def list_messages(self, conversation_id: int) -> list[Message]:
        with self._connection() as connection:
            rows = connection.execute(
                """SELECT * FROM messages WHERE conversation_id=?
                   ORDER BY created_at,id""",
                (conversation_id,),
            ).fetchall()
        return [Message(**dict(row)) for row in rows]

    def add_document(self, document: DocumentMetadata) -> None:
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO documents(document_id,filename,sha256,file_type,
                   chunk_count,created_at) VALUES(?,?,?,?,?,?)""",
                (
                    document.document_id,
                    document.filename,
                    document.sha256,
                    document.file_type,
                    document.chunk_count,
                    document.created_at,
                ),
            )

    def list_documents(self) -> list[DocumentMetadata]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT * FROM documents ORDER BY created_at DESC"
            ).fetchall()
        return [DocumentMetadata(**dict(row)) for row in rows]

    def delete_document(self, document_id: str) -> None:
        with self._connection() as connection:
            connection.execute(
                "DELETE FROM documents WHERE document_id=?", (document_id,)
            )

    def find_document_by_hash(self, sha256: str) -> DocumentMetadata | None:
        with self._connection() as connection:
            row = connection.execute(
                "SELECT * FROM documents WHERE sha256=?", (sha256,)
            ).fetchone()
        return DocumentMetadata(**dict(row)) if row else None

    def add_citations(self, message_id: int, citations: list[dict]) -> None:
        with self._connection() as connection:
            connection.executemany(
                """INSERT INTO citations(message_id,document_id,filename,page_number,
                   section,excerpt) VALUES(?,?,?,?,?,?)""",
                [
                    (
                        message_id,
                        citation["document_id"],
                        citation["filename"],
                        citation.get("page_number"),
                        citation.get("section"),
                        citation["excerpt"],
                    )
                    for citation in citations
                ],
            )
