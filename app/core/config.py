"""Typed application configuration, loaded from the environment / `.env`.

There is deliberately no module-level `settings` object: importing this module
must not read the environment. Call `get_settings()` (cached) at the edges of
the app, and pass `Settings` or plain values inward. Tests can build
`Settings(_env_file=None, ...)` directly.
"""

from enum import StrEnum
from functools import lru_cache
from typing import Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMProvider(StrEnum):
    """Known LLM backends. Each value maps to a builder in `app.llm.factory`."""

    MLX = "mlx"
    OPENAI = "openai"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        # A misspelt or stale key in `.env` fails at startup instead of being
        # silently ignored and replaced by a default.
        extra="forbid",
    )

    app_name: str = "agentic-learning"
    debug: bool = False
    log_level: str = "INFO"
    log_json: bool = True

    # LLM: any OpenAI-compatible endpoint (the local MLX server by default)
    llm_provider: LLMProvider = LLMProvider.MLX
    llm_base_url: str = "http://127.0.0.1:8080/v1"
    llm_api_key: SecretStr = SecretStr("none")
    llm_model: str = "mlx-community/Qwen3-8B-4bit"
    llm_temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    llm_timeout_seconds: float = Field(default=120.0, gt=0)
    # Upper bound on generated tokens per call (including any reasoning tokens).
    # mlx_lm.server defaults to 512, which a reasoning model can use up before
    # it writes the answer.
    llm_max_tokens: int = Field(default=2048, gt=0)
    # Appended to the last user message when a caller asks for no reasoning.
    # "/no_think" is Qwen3's switch; set to an empty string for other models.
    llm_no_think_directive: str = "/no_think"

    # Database (PostgreSQL + pgvector)
    database_url: SecretStr
    database_echo: bool = False

    # Redis: reserved for caching / LangGraph checkpoints, see
    # app/infrastructure/cache/README.md. Nothing connects to it yet.
    redis_url: SecretStr | None = None

    # Embeddings
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_dim: int = Field(default=384, gt=0)

    # RAG
    chunk_size: int = Field(default=500, gt=0)
    chunk_overlap: int = Field(default=50, ge=0)
    top_k: int = Field(default=5, ge=1, le=20)

    # Workflows
    workflow_max_revisions: int = Field(default=2, ge=0, le=5)

    @model_validator(mode="after")
    def _overlap_smaller_than_chunk(self) -> Self:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
        return self


@lru_cache
def get_settings() -> Settings:
    """Cached accessor so `.env` is parsed once per process."""
    return Settings()
