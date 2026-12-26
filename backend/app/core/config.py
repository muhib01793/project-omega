"""Application configuration loaded strictly from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed environment settings for PROJECT Ω."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = "development"
    app_name: str = "PROJECT_OMEGA"
    api_v1_prefix: str = "/api/v1"
    code_version: str = "0.1.0"

    secret_key: str = Field(
        default="dev-only-change-this-secret-key-before-deploying-0123456789abcdef",
        min_length=16,
    )
    database_url: str = "sqlite:///./data/project_omega.db"
    redis_url: str = ""
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Auth & cookies
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    cookie_secure: bool = False
    access_cookie_name: str = "omega_access"
    refresh_cookie_name: str = "omega_refresh"
    csrf_cookie_name: str = "omega_csrf"
    rate_limit_requests_per_minute: int = 120

    # Optional bootstrap admin (seed script only)
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: str = ""

    # AI providers (server-side secrets only)
    llm_provider: str = "unconfigured"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    provider_timeout_seconds: float = 45.0
    provider_max_retries: int = 2
    allow_demo_provider: bool = False

    # Embeddings
    embedding_provider: str = "local-hash"
    embedding_model: str = "local-lexical-hash-v1"
    embedding_dimension: int = 384
    gemini_embedding_model: str = "text-embedding-004"
    openai_embedding_model: str = "text-embedding-3-small"
    ollama_embedding_model: str = "nomic-embed-text"

    # Storage & uploads
    storage_backend: str = "local"
    local_storage_path: str = "./data/uploads"
    max_upload_mb: int = 25
    rag_chunk_size: int = 900
    rag_chunk_overlap: int = 150
    rag_top_k: int = 5

    # Bounded agent governance
    agent_max_steps: int = 12
    agent_max_runtime_seconds: int = 300
    agent_max_token_budget: int = 16000

    @field_validator("llm_provider", "embedding_provider", mode="before")
    @classmethod
    def _normalize_provider(cls, value: str) -> str:
        return (value or "").strip().lower()

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return max(1, self.max_upload_mb) * 1024 * 1024

    @property
    def resolved_storage_path(self) -> Path:
        path = Path(self.local_storage_path).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    settings = Settings()
    if settings.is_production and settings.secret_key.startswith("dev-only-"):
        raise ValueError("SECRET_KEY must be set to a strong secret in production.")
    return settings
