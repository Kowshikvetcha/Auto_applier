"""
Operator-level configuration loaded from environment variables / .env file.
End-user preferences live in UserSettings (database), not here.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Database ───────────────────────────────────────────────────────────
    database_url: str = "sqlite+aiosqlite:///./jobagent.db"

    # ── Session ────────────────────────────────────────────────────────────
    session_secret: str = "dev-secret-change-me-in-production"
    session_max_age: int = 60 * 60 * 24 * 7  # 7 days

    # ── LLM ────────────────────────────────────────────────────────────────
    ai_api_key: str = ""
    ai_provider: Literal[
        "anthropic", "openai", "openrouter", "gemini", "mistral", "groq", "ollama"
    ] = "anthropic"
    ai_model: str = "claude-sonnet-4-6"
    ai_max_tokens: int = 4096
    # Used by ollama (custom base URL) or other self-hosted / proxied endpoints
    ai_base_url: str = ""

    # ── Embeddings ─────────────────────────────────────────────────────────
    embeddings_provider: Literal["local", "openai"] = "local"
    embeddings_model: str = "all-MiniLM-L6-v2"  # local sentence-transformers
    embeddings_api_key: str = ""  # if hosted

    # ── Adzuna ─────────────────────────────────────────────────────────────
    adzuna_app_id: str = ""
    adzuna_app_key: str = ""
    adzuna_country: str = "gb"

    # ── Email ──────────────────────────────────────────────────────────────
    smtp_url: str = ""
    smtp_from: str = "noreply@jobagent.local"

    # ── Auth ───────────────────────────────────────────────────────────────
    invite_signups_only: bool = True
    invite_codes: str = ""  # comma-separated list

    # ── File Storage ───────────────────────────────────────────────────────
    file_store_path: Path = Path("./file_store")
    max_upload_bytes: int = 10 * 1024 * 1024  # 10 MB

    # ── App ────────────────────────────────────────────────────────────────
    app_env: Literal["development", "production"] = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    @field_validator("file_store_path", mode="before")
    @classmethod
    def make_path(cls, v: str | Path) -> Path:
        p = Path(v)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def invite_code_list(self) -> list[str]:
        if not self.invite_codes:
            return []
        return [c.strip() for c in self.invite_codes.split(",") if c.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_dev(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
