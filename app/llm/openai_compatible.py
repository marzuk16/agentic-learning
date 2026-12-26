"""LLM provider for any OpenAI-compatible chat-completions endpoint.

This is what talks to the local MLX server (`mlx_lm.server`), and it works
unchanged against OpenAI itself or any other compatible gateway.
"""

import logging
import time
from collections.abc import Iterator, Sequence
from typing import Any

import openai
from openai import OpenAI

from app.common.constants import messages as error_messages
from app.common.constants.units import MS_PER_SECOND
from app.common.enums import MessageRole
from app.common.exceptions import (
    LLMConnectionError,
    LLMError,
    LLMResponseError,
    LLMTimeoutError,
)
from app.llm.base import LLMClient, LLMResponse, Message, TokenUsage

logger = logging.getLogger(__name__)


class OpenAICompatibleClient(LLMClient):
    def __init__(
        self,
        client: OpenAI,
        *,
        model: str,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        no_think_directive: str = "",
    ) -> None:
        self._client = client
        self._model = model
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._no_think_directive = no_think_directive

    def generate(
        self,
        messages: Sequence[Message],
        *,
        temperature: float | None = None,
        thinking: bool = True,
    ) -> LLMResponse:
        started = time.perf_counter()
        try:
            completion = self._client.chat.completions.create(
                **self._request(messages, temperature, thinking)
            )
        except openai.OpenAIError as error:
            raise self._translate(error, started) from error

        if not completion.choices:
            raise LLMResponseError(error_messages.LLM_NO_CHOICES)

        usage = (
            TokenUsage(completion.usage.prompt_tokens, completion.usage.completion_tokens)
            if completion.usage
            else None
        )
        logger.info(
            "llm.completed",
            extra={
                "model": self._model,
                "finish_reason": getattr(completion.choices[0], "finish_reason", None),
                "duration_ms": _elapsed_ms(started),
                "prompt_tokens": usage.prompt_tokens if usage else None,
                "completion_tokens": usage.completion_tokens if usage else None,
            },
        )
        return LLMResponse(
            content=completion.choices[0].message.content or "",
            model=self._model,
            usage=usage,
        )

    def stream(
        self,
        messages: Sequence[Message],
        *,
        temperature: float | None = None,
        thinking: bool = True,
    ) -> Iterator[str]:
        started = time.perf_counter()
        fragments = 0
        try:
            # The connection can fail on `create` or at any point while iterating.
            chunks = self._client.chat.completions.create(
                **self._request(messages, temperature, thinking),
                stream=True,
            )
            for chunk in chunks:
                if not chunk.choices:
                    continue
                token = chunk.choices[0].delta.content
                if token:
                    fragments += 1
                    yield token
        except openai.OpenAIError as error:
            raise self._translate(error, started) from error

        logger.info(
            "llm.stream_completed",
            extra={
                "model": self._model,
                "duration_ms": _elapsed_ms(started),
                "fragments": fragments,
            },
        )

    def _request(
        self,
        messages: Sequence[Message],
        temperature: float | None,
        thinking: bool,
    ) -> dict[str, Any]:
        payload = [{"role": m.role, "content": m.content} for m in messages]
        if not thinking and self._no_think_directive and payload[-1]["role"] == MessageRole.USER:
            payload[-1]["content"] += f" {self._no_think_directive}"
        return {
            "model": self._model,
            "temperature": self._temperature if temperature is None else temperature,
            "max_tokens": self._max_tokens,
            "messages": payload,
        }

    def _translate(self, error: openai.OpenAIError, started: float) -> LLMError:
        """Map SDK errors onto the app's hierarchy and log the failure."""
        translated: LLMError
        # APITimeoutError subclasses APIConnectionError, so it must be checked first.
        if isinstance(error, openai.APITimeoutError):
            translated = LLMTimeoutError(error_messages.LLM_TIMEOUT)
        elif isinstance(error, openai.APIConnectionError):
            translated = LLMConnectionError(error_messages.LLM_UNREACHABLE)
        elif isinstance(error, openai.APIStatusError):
            translated = LLMResponseError(
                error_messages.LLM_HTTP_ERROR.format(status=error.status_code)
            )
        else:
            translated = LLMResponseError(error_messages.LLM_REQUEST_FAILED)

        logger.warning(
            "llm.failed",
            extra={
                "model": self._model,
                "duration_ms": _elapsed_ms(started),
                "error_type": type(error).__name__,
            },
        )
        return translated


def _elapsed_ms(started: float) -> int:
    return round((time.perf_counter() - started) * MS_PER_SECOND)
