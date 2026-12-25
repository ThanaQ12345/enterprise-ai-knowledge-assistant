"""Streamlit application for the Enterprise AI Knowledge Assistant."""

import os
from dataclasses import dataclass
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

from src.config.settings import Settings, get_settings
from src.database.conversation_repository import ConversationRepository
from src.embeddings.embedding_service import EmbeddingService
from src.llm.base_provider import AuthenticationError, TemporaryProviderError
from src.llm.groq_provider import GroqProvider
from src.llm.openrouter_provider import OpenRouterProvider
from src.llm.provider_manager import ProviderManager
from src.rag.rag_pipeline import RAGPipeline
from src.rag.retriever import Retriever
from src.services.chat_service import ChatService
from src.services.document_service import DocumentService, DuplicateDocumentError
from src.vector_store.faiss_store import FaissStore


def _load_streamlit_secrets() -> None:
    keys = (
        "GROQ_API_KEY",
        "OPENROUTER_API_KEY",
        "GROQ_MODEL",
        "OPENROUTER_MODEL",
        "EMBEDDING_MODEL",
        "DATABASE_PATH",
        "FAISS_INDEX_PATH",
        "FAISS_METADATA_PATH",
    )
    try:
        secrets = st.secrets
        for key in keys:
            if key in secrets:
                os.environ.setdefault(key, str(secrets[key]))
    except StreamlitSecretNotFoundError:
        return


@dataclass(frozen=True)
class AppServices:
    chat: ChatService
    documents: DocumentService
    provider_manager: ProviderManager


@st.cache_resource
def build_services(settings: Settings) -> AppServices:
    repository = ConversationRepository(settings.database_path)
    embeddings = EmbeddingService(settings.embedding_model)
    dimension = embeddings.embed(["dimension probe"]).dimension
    store = FaissStore(
        settings.faiss_index_path,
        settings.faiss_metadata_path,
        settings.embedding_model,
        dimension,
    )
    primary = GroqProvider(
        settings.groq_api_key,
        settings.groq_model,
        settings.llm_timeout_seconds,
        settings.llm_max_retries,
    )
    fallback = OpenRouterProvider(
        settings.openrouter_api_key,
        settings.openrouter_model,
        settings.llm_timeout_seconds,
        settings.llm_max_retries,
    )
    providers = ProviderManager(primary, fallback)
    pipeline = RAGPipeline(Retriever(embeddings, store), providers)
    chat = ChatService(pipeline, repository)
    documents = DocumentService(
        embeddings,
        store,
        repository,
        Path("data/uploads"),
        settings.chunk_size,
        settings.chunk_overlap,
        settings.max_upload_mb,
    )
    return AppServices(chat, documents, providers)


st.set_page_config(
    page_title="Enterprise AI Knowledge Assistant",
    page_icon="AI",
    layout="wide",
)

load_dotenv()
_load_streamlit_secrets()
settings = get_settings()
services = build_services(settings)

st.markdown(
    """
    <style>
    [data-testid="stSidebar"] { background: #0f172a; }
    [data-testid="stSidebar"] * { color: #e2e8f0; }
    .source-card { border: 1px solid #334155; border-radius: 10px;
                   padding: 12px; margin: 8px 0; background: #f8fafc; }
    </style>
    """,
    unsafe_allow_html=True,
)

if "conversation_id" not in st.session_state:
    conversations = services.chat.list_conversations()
    st.session_state.conversation_id = (
        conversations[0].id
        if conversations
        else services.chat.create_conversation()
    )


def _ensure_conversation() -> None:
    st.session_state.conversation_id = services.chat.ensure_conversation(
        st.session_state.conversation_id
    )


with st.sidebar:
    st.title("Enterprise AI")
    st.caption("Knowledge Assistant")
    if st.button("＋ New conversation", use_container_width=True):
        st.session_state.conversation_id = services.chat.create_conversation()
        st.rerun()
    st.divider()
    st.subheader("Conversations")
    conversations = services.chat.list_conversations()
    for conversation in conversations:
        if st.button(
            conversation.title,
            key=f"conversation-{conversation.id}",
            use_container_width=True,
        ):
            st.session_state.conversation_id = conversation.id
            st.rerun()
    st.divider()
    st.subheader("Documents")
    documents = services.documents.list_documents()
    if not documents:
        st.caption("No documents indexed.")
    for document in documents:
        col1, col2 = st.columns([4, 1])
        col1.caption(f"{document.filename} · {document.chunk_count} chunks")
        if col2.button("×", key=f"delete-{document.document_id}", help="Delete"):
            services.documents.delete_document(document.document_id)
            st.rerun()
    st.divider()
    primary = (
        "Groq"
        if services.provider_manager.primary.is_configured()
        else "Unavailable"
    )
    fallback = (
        "OpenRouter"
        if services.provider_manager.fallback.is_configured()
        else "Unavailable"
    )
    st.caption(f"Primary: {primary}")
    st.caption(f"Fallback: {fallback}")

st.title("Enterprise AI Knowledge Assistant")
st.caption("Grounded answers from your PDF and DOCX documents")

uploaded = st.file_uploader(
    "Upload PDF or DOCX",
    type=["pdf", "docx"],
    accept_multiple_files=False,
)
if uploaded:
    with st.spinner("Processing and indexing document..."):
        try:
            result = services.documents.process_upload(
                uploaded.name, uploaded.getvalue()
            )
            st.success(
                f"Indexed {result.document.filename} ({result.chunk_count} chunks)"
            )
        except DuplicateDocumentError as exc:
            st.warning(str(exc))
        except ValueError as exc:
            st.error(str(exc))
        except RuntimeError as exc:
            st.error(f"Document processing failed: {exc}")

_ensure_conversation()
history = services.chat.history(st.session_state.conversation_id)
if not history:
    st.info("Upload a document and ask a question to begin.")

for message in history:
    with st.chat_message(message.role):
        st.markdown(message.content)

question = st.chat_input("Ask about your uploaded documents")
if question:
    with st.chat_message("user"):
        st.markdown(question)
    try:
        with st.spinner("Retrieving context and generating answer..."):
            response = services.chat.ask(
                st.session_state.conversation_id,
                question,
                top_k=settings.top_k,
            )
        with st.chat_message("assistant"):
            st.markdown(response.answer)
            st.caption(f"Generated with {response.provider}")
            for citation in response.citations:
                location = (
                    f"Page {citation['page_number']}"
                    if citation.get("page_number")
                    else citation.get("section", "Document")
                )
                st.markdown(
                    f'<div class="source-card"><b>{citation["filename"]}</b>'
                    f" — {location}<br>{citation['excerpt']}</div>",
                    unsafe_allow_html=True,
                )
    except AuthenticationError as exc:
        st.error(
            f"AI provider authentication error: {exc}\n\n"
            "Add provider credentials to `.env` (local) or Streamlit Secrets "
            "(Community Cloud)."
        )
    except TemporaryProviderError as exc:
        st.error(f"AI providers unavailable: {exc}")
    except ValueError as exc:
        st.error(str(exc))
