"""Provider-independent LLM interface.

Agents, workflows and RAG services depend only on what is defined here. Concrete
providers live in sibling modules and are selected by `app.llm.factory`.
"""

from abc import ABC, abstractmethod
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Literal

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True, slots=True)
class Message:
    role: Role
    content: str

    @classmethod
    def system(cls, content: str) -> "Message":
        return cls("system", content)

    @classmethod
    def user(cls, content: str) -> "Message":
        return cls("user", content)

    @classmethod
    def assistant(cls, content: str) -> "Message":
        return cls("assistant", content)


@dataclass(frozen=True, slots=True)
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def __add__(self, other: "TokenUsage") -> "TokenUsage":
        return TokenUsage(
            self.prompt_tokens + other.prompt_tokens,
            self.completion_tokens + other.completion_tokens,
        )


@dataclass(frozen=True, slots=True)
class LLMResponse:
    content: str
    model: str
    # None when the provider does not report usage.
    usage: TokenUsage | None = None


class LLMClient(ABC):
    """A chat-completion backend.

    Implementations raise only `app.core.exceptions.LLMError` subclasses, so
    callers never need to know which SDK is underneath.
    """

    @abstractmethod
    def generate(
        self,
        messages: Sequence[Message],
        *,
        temperature: float | None = None,
        thinking: bool = True,
    ) -> LLMResponse:
        """Return the complete reply.

        `thinking=False` asks a reasoning model to answer directly, which is
        much faster. Providers without such a switch ignore it.
        """

    @abstractmethod
    def stream(
        self,
        messages: Sequence[Message],
        *,
        temperature: float | None = None,
        thinking: bool = True,
    ) -> Iterator[str]:
        """Yield the reply as text fragments, in order."""
