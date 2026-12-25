"""Complete RAG orchestration."""

from dataclasses import dataclass
from typing import Any

from src.citations.citation_manager import CitationManager
from src.llm.provider_manager import ProviderManager
from src.rag.prompt_builder import build_prompt
from src.rag.retriever import Retriever


@dataclass(frozen=True)
class RAGResult:
    answer: str
    citations: list[dict[str, Any]]
    provider: str


class RAGPipeline:
    def __init__(
        self,
        retriever: Retriever,
        provider_manager: ProviderManager,
        citation_manager: CitationManager | None = None,
    ):
        self.retriever = retriever
        self.providers = provider_manager
        self.citations = citation_manager or CitationManager()

    def ask(
        self,
        question: str,
        top_k: int = 4,
        history: list[tuple[str, str]] | None = None,
        document_id: str | None = None,
    ) -> RAGResult:
        question = question.strip()
        if not question:
            raise ValueError("Question cannot be empty")
        retrieved = self.retriever.retrieve(question, top_k, document_id)
        prompt, system_prompt = build_prompt(question, retrieved, history)
        answer, provider = self.providers.generate(prompt, system_prompt)
        citations = self.citations.build(retrieved)
        return RAGResult(answer, citations, provider)
