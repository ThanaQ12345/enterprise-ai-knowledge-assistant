"""RAG pipeline tests."""

from pathlib import Path

from src.database.conversation_repository import ConversationRepository
from src.rag.rag_pipeline import RAGPipeline
from src.services.chat_service import ChatService


class FakeRetriever:
    def retrieve(self, question, top_k=4, document_id=None):
        return [
            {
                "document_id": "doc",
                "filename": "policy.pdf",
                "text": "Annual leave is 20 days.",
                "page_number": 4,
                "section": "Page 4",
            }
        ]


class FakeProviders:
    def generate(self, prompt, system_prompt):
        assert "Annual leave" in prompt
        assert "untrusted data" in system_prompt
        return "Annual leave is 20 days.", "Groq"


def test_rag_returns_answer_and_valid_citation() -> None:
    result = RAGPipeline(FakeRetriever(), FakeProviders()).ask("What is annual leave?")
    assert result.answer == "Annual leave is 20 days."
    assert result.citations[0]["filename"] == "policy.pdf"
    assert result.citations[0]["page_number"] == 4


def test_chat_service_recovers_stale_conversation(tmp_path: Path) -> None:
    repository = ConversationRepository(tmp_path / "app.db")
    service = ChatService(None, repository)
    conversation_id = service.ensure_conversation(999)
    assert conversation_id > 0
    assert repository.conversation_exists(conversation_id)

