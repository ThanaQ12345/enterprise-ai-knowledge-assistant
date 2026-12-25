"""Conversation and RAG application service."""

from dataclasses import dataclass
from typing import Any

from src.database.conversation_repository import ConversationRepository
from src.database.models import Conversation, Message
from src.rag.rag_pipeline import RAGPipeline


@dataclass(frozen=True)
class ChatResponse:
    answer: str
    citations: list[dict[str, Any]]
    provider: str


class ChatService:
    def __init__(
        self,
        pipeline: RAGPipeline,
        repository: ConversationRepository,
    ):
        self.pipeline = pipeline
        self.repository = repository

    def create_conversation(self, title: str = "New conversation") -> int:
        return self.repository.create_conversation(title)

    def ensure_conversation(self, conversation_id: int | None) -> int:
        if conversation_id and self.repository.conversation_exists(conversation_id):
            return conversation_id
        return self.repository.create_conversation()

    def list_conversations(self) -> list[Conversation]:
        return self.repository.list_conversations()

    def rename_conversation(self, conversation_id: int, title: str) -> None:
        self.repository.rename_conversation(conversation_id, title)

    def delete_conversation(self, conversation_id: int) -> None:
        self.repository.delete_conversation(conversation_id)

    def ask(
        self,
        conversation_id: int,
        question: str,
        top_k: int = 4,
        document_id: str | None = None,
    ) -> ChatResponse:
        conversation_id = self.ensure_conversation(conversation_id)
        messages = self.repository.list_messages(conversation_id)
        history = [(message.role, message.content) for message in messages]
        result = self.pipeline.ask(
            question,
            top_k=top_k,
            history=history,
            document_id=document_id,
        )
        self.repository.add_message(conversation_id, "user", question)
        assistant_id = self.repository.add_message(
            conversation_id, "assistant", result.answer, result.provider
        )
        self.repository.add_citations(assistant_id, result.citations)
        return ChatResponse(result.answer, result.citations, result.provider)

    def history(self, conversation_id: int) -> list[Message]:
        return self.repository.list_messages(conversation_id)
