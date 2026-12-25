"""Centralized application settings."""

import os
from dataclasses import dataclass, field
from pathlib import Path


def _env_int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


def _env_float(name: str, default: float) -> float:
    return float(os.getenv(name, str(default)))


def _env_str(name: str, default: str) -> str:
    return os.getenv(name, default)


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = field(default_factory=lambda: _env_str("GROQ_API_KEY", ""))
    openrouter_api_key: str = field(
        default_factory=lambda: _env_str("OPENROUTER_API_KEY", "")
    )
    groq_model: str = field(
        default_factory=lambda: _env_str("GROQ_MODEL", "llama-3.1-8b-instant")
    )
    openrouter_model: str = field(
        default_factory=lambda: _env_str(
            "OPENROUTER_MODEL", "openai/gpt-4o-mini"
        )
    )
    embedding_model: str = field(
        default_factory=lambda: _env_str(
            "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
        )
    )
    database_path: Path = field(
        default_factory=lambda: Path(_env_str("DATABASE_PATH", "data/app.db"))
    )
    faiss_index_path: Path = field(
        default_factory=lambda: Path(
            _env_str("FAISS_INDEX_PATH", "data/faiss.index")
        )
    )
    faiss_metadata_path: Path = field(
        default_factory=lambda: Path(
            _env_str("FAISS_METADATA_PATH", "data/faiss_metadata.json")
        )
    )
    max_upload_mb: int = field(
        default_factory=lambda: _env_int("MAX_UPLOAD_MB", 20)
    )
    chunk_size: int = field(default_factory=lambda: _env_int("CHUNK_SIZE", 900))
    chunk_overlap: int = field(
        default_factory=lambda: _env_int("CHUNK_OVERLAP", 150)
    )
    top_k: int = field(default_factory=lambda: _env_int("TOP_K", 4))
    llm_timeout_seconds: float = field(
        default_factory=lambda: _env_float("LLM_TIMEOUT_SECONDS", 30)
    )
    llm_max_retries: int = field(
        default_factory=lambda: _env_int("LLM_MAX_RETRIES", 2)
    )

    def validate(self) -> None:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
        if self.max_upload_mb <= 0 or self.top_k <= 0:
            raise ValueError("Upload size and TOP_K must be positive")


def get_settings() -> Settings:
    settings = Settings()
    settings.validate()
    return settings

