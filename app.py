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
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f172a 0%, #111827 100%);
        border-right: 1px solid #334155;
    }
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
        padding: 1.35rem 1rem 1.25rem;
    }
    [data-testid="stSidebar"] * { color: #e2e8f0; }
    [data-testid="stSidebar"] .stButton > button {
        border: 1px solid #334155;
        border-radius: 10px;
        background: #1e293b;
        color: #cbd5e1;
        min-height: 2.55rem;
        text-align: left;
        transition: 0.18s ease;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        border-color: #64748b;
        background: #334155;
        color: #ffffff;
    }
    [data-testid="stSidebar"] .stButton > button[kind="primary"] {
        border-color: #64748b;
        background: #334155;
        color: #ffffff;
    }
    [data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
        border-color: #94a3b8;
        background: #475569;
    }
    [data-testid="stSidebar"] [class*="st-key-new-conversation"] button {
        border-color: #059669;
        background: #059669;
        color: #ffffff;
        box-shadow: 0 6px 16px rgba(5, 150, 105, 0.22);
    }
    [data-testid="stSidebar"] [class*="st-key-new-conversation"] button:hover {
        border-color: #10b981;
        background: #10b981;
        color: #ffffff;
        box-shadow: 0 8px 20px rgba(16, 185, 129, 0.28);
    }
    [data-testid="stSidebar"] [class*="st-key-delete-"] button {
        border-color: transparent;
        background: transparent;
        color: #64748b;
        min-height: 2.25rem;
        padding: 0;
        text-align: center;
        transition: 0.18s ease;
    }
    [data-testid="stSidebar"] [class*="st-key-delete-"] button:hover {
        border-color: #475569;
        background: #334155;
        color: #f8fafc;
        transform: scale(1.04);
    }
    [data-testid="stSidebar"] [class*="st-key-delete-"] button:focus-visible {
        outline: 2px solid #94a3b8;
        outline-offset: 2px;
    }
    [data-testid="stSidebar"] hr { border-color: #334155; margin: 1rem 0; }
    .sidebar-brand {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 0.4rem;
    }
    .sidebar-brand-mark {
        display: grid;
        place-items: center;
        width: 2.35rem;
        height: 2.35rem;
        border-radius: 10px;
        background: #059669;
        color: #ffffff;
        font-weight: 700;
    }
    .sidebar-brand-name {
        color: #ffffff;
        font-size: 1.08rem;
        font-weight: 700;
        line-height: 1.2;
    }
    .sidebar-brand-subtitle {
        color: #94a3b8;
        font-size: 0.78rem;
        margin-top: 0.15rem;
    }
    .sidebar-section-title {
        color: #94a3b8;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        margin: 0.15rem 0 0.55rem;
        text-transform: uppercase;
    }
    .provider-status {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0.55rem 0.7rem;
        margin-top: 0.45rem;
        border: 1px solid #334155;
        border-radius: 9px;
        background: #1e293b;
        font-size: 0.78rem;
    }
    .provider-status span:last-child { color: #86efac; }
    .provider-status.unavailable span:last-child { color: #fda4af; }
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
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-mark">AI</div>
            <div>
                <div class="sidebar-brand-name">Enterprise AI</div>
                <div class="sidebar-brand-subtitle">Knowledge Assistant</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.container(key="new-conversation"):
        if st.button(
            "＋ New conversation",
            type="primary",
            use_container_width=True,
        ):
            st.session_state.conversation_id = services.chat.create_conversation()
            st.rerun()
    st.divider()
    st.markdown(
        '<div class="sidebar-section-title">Conversations</div>',
        unsafe_allow_html=True,
    )
    conversations = services.chat.list_conversations()
    for conversation in conversations:
        if st.button(
            conversation.title,
            key=f"conversation-{conversation.id}",
            type=(
                "primary"
                if conversation.id == st.session_state.conversation_id
                else "secondary"
            ),
            use_container_width=True,
        ):
            st.session_state.conversation_id = conversation.id
            st.rerun()
    st.divider()
    st.markdown(
        '<div class="sidebar-section-title">Documents</div>',
        unsafe_allow_html=True
    )
    documents = services.documents.list_documents()
    if not documents:
        st.caption("No documents indexed.")
    for document in documents:
        col1, col2 = st.columns([4, 1])
        col1.caption(f"{document.filename} · {document.chunk_count} chunks")
        with col2:
            with st.container(key=f"delete-container-{document.document_id}"):
                if st.button(
                    "×",
                    key=f"delete-{document.document_id}",
                    help="Delete",
                ):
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
    primary_class = " unavailable" if primary == "Unavailable" else ""
    fallback_class = " unavailable" if fallback == "Unavailable" else ""
    st.markdown(
        '<div class="sidebar-section-title">AI providers</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f"""
        <div class="provider-status{primary_class}">
            <span>Primary</span><span>{primary}</span>
        </div>
        <div class="provider-status{fallback_class}">
            <span>Fallback</span><span>{fallback}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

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
