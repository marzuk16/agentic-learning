"""Test doubles shared across the unit tests. No network, no models, no database."""

from collections.abc import Iterator, Sequence

from app.common.exceptions import LLMError
from app.llm.base import LLMClient, LLMResponse, Message, TokenUsage
from app.rag.embeddings import EmbeddingService
from app.rag.models import Embedding, TextChunk


class FakeLLMClient(LLMClient):
    """Replays scripted replies in order and records every call it receives.

    A scripted item may be an `LLMError` instance, which is raised instead.
    """

    def __init__(self, replies: Sequence[str | LLMError] = ()) -> None:
        self._replies = list(replies)
        self.calls: list[list[Message]] = []
        self.thinking: list[bool] = []

    def _next(self, messages: Sequence[Message]) -> str:
        self.calls.append(list(messages))
        if not self._replies:
            raise AssertionError("FakeLLMClient ran out of scripted replies")
        reply = self._replies.pop(0)
        if isinstance(reply, LLMError):
            raise reply
        return reply

    def generate(
        self,
        messages: Sequence[Message],
        *,
        temperature: float | None = None,
        thinking: bool = True,
    ) -> LLMResponse:
        self.thinking.append(thinking)
        content = self._next(messages)
        return LLMResponse(content=content, model="fake", usage=TokenUsage(10, 5))

    def stream(
        self,
        messages: Sequence[Message],
        *,
        temperature: float | None = None,
        thinking: bool = True,
    ) -> Iterator[str]:
        content = self._next(messages)
        yield from content.split(" ")


class FakeEmbeddingService(EmbeddingService):
    """Deterministic vectors derived from the text; records what it embedded."""

    def __init__(self) -> None:
        self.embedded: list[str] = []

    def embed(self, chunk: TextChunk) -> Embedding:
        return self.embed_many([chunk])[0]

    def embed_many(self, chunks: list[TextChunk]) -> list[Embedding]:
        self.embedded.extend(chunk.content for chunk in chunks)
        return [
            Embedding(
                vector=[float(len(chunk.content)), 1.0], model="fake", metadata=chunk.metadata
            )
            for chunk in chunks
        ]
