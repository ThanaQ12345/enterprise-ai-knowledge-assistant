"""SQLite repository tests."""

from pathlib import Path

from src.database.conversation_repository import ConversationRepository
from src.database.models import DocumentMetadata


def test_conversation_and_document_persistence(tmp_path: Path) -> None:
    repository = ConversationRepository(tmp_path / "app.db")
    conversation_id = repository.create_conversation("Test")
    repository.add_message(conversation_id, "user", "Question")
    repository.add_message(conversation_id, "assistant", "Answer", "Groq")
    messages = repository.list_messages(conversation_id)
    assert [message.content for message in messages] == ["Question", "Answer"]
    repository.add_document(
        DocumentMetadata("doc", "policy.pdf", "hash", "pdf", 3, "now")
    )
    assert repository.find_document_by_hash("hash").filename == "policy.pdf"


def test_missing_conversation_is_detected(tmp_path: Path) -> None:
    repository = ConversationRepository(tmp_path / "app.db")
    assert repository.conversation_exists(999) is False

