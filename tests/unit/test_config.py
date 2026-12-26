from pathlib import Path

import pytest
from pydantic import ValidationError

from app.common.enums import LLMProvider
from app.core.config import Settings

DB_URL = "postgresql+psycopg://user:secret@localhost/db"


def make_settings(**overrides: object) -> Settings:
    return Settings(_env_file=None, database_url=DB_URL, **overrides)  # type: ignore[arg-type]


def test_defaults_point_at_the_local_mlx_server() -> None:
    settings = make_settings()

    assert settings.llm_provider is LLMProvider.MLX
    assert settings.llm_base_url == "http://127.0.0.1:8080/v1"
    assert settings.llm_model == "mlx-community/Qwen3-8B-4bit"


def test_database_url_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_secrets_are_not_exposed_by_repr() -> None:
    settings = make_settings(llm_api_key="sk-very-secret")

    assert "sk-very-secret" not in repr(settings)
    assert "secret@" not in repr(settings)
    assert settings.llm_api_key.get_secret_value() == "sk-very-secret"


def test_values_load_from_env_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LLM_MODEL", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text(f"DATABASE_URL={DB_URL}\nLLM_MODEL=some/other-model\nTOP_K=3\n")

    settings = Settings(_env_file=env_file)

    assert settings.llm_model == "some/other-model"
    assert settings.top_k == 3


def test_unknown_key_in_env_file_is_rejected(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(f"DATABASE_URL={DB_URL}\nMODEL_NAME=stale-key\n")

    with pytest.raises(ValidationError, match="model_name"):
        Settings(_env_file=env_file)


def test_unknown_provider_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make_settings(llm_provider="ollama")


def test_overlap_must_be_smaller_than_chunk_size() -> None:
    with pytest.raises(ValidationError, match="CHUNK_OVERLAP"):
        make_settings(chunk_size=100, chunk_overlap=100)
