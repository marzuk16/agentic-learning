from enum import StrEnum


class MessageRole(StrEnum):
    """Who wrote a chat message, in the OpenAI chat-completions vocabulary."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
