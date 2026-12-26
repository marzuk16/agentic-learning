"""Builds the configured `LLMClient`.

This is the only module (besides the providers themselves) that knows which
concrete providers exist. To add one, e.g. Anthropic: write
`app/llm/anthropic.py` implementing `LLMClient`, add a member to
`LLMProvider`, and register a builder below.
"""

from collections.abc import Callable

from openai import OpenAI

from app.common.enums import LLMProvider
from app.core.config import Settings
from app.llm.base import LLMClient
from app.llm.openai_compatible import OpenAICompatibleClient


def _build_openai_compatible(settings: Settings) -> LLMClient:
    return OpenAICompatibleClient(
        OpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key.get_secret_value(),
            timeout=settings.llm_timeout_seconds,
        ),
        model=settings.llm_model,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
        no_think_directive=settings.llm_no_think_directive,
    )


_BUILDERS: dict[LLMProvider, Callable[[Settings], LLMClient]] = {
    # MLX is served through `mlx_lm.server`, which speaks the OpenAI protocol.
    LLMProvider.MLX: _build_openai_compatible,
    LLMProvider.OPENAI: _build_openai_compatible,
}


def create_llm_client(settings: Settings) -> LLMClient:
    return _BUILDERS[settings.llm_provider](settings)
