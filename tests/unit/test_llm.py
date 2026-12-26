from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import httpx
import openai
import pytest

from app.common.enums import LLMProvider
from app.common.exceptions import LLMConnectionError, LLMResponseError, LLMTimeoutError
from app.core.config import Settings
from app.llm.base import Message, TokenUsage
from app.llm.factory import create_llm_client
from app.llm.openai_compatible import OpenAICompatibleClient

REQUEST = httpx.Request("POST", "http://127.0.0.1:8080/v1/chat/completions")
MESSAGES = [Message.system("be brief"), Message.user("hi")]


def completion(content: str | None, usage: tuple[int, int] | None = (7, 3)) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
        usage=SimpleNamespace(prompt_tokens=usage[0], completion_tokens=usage[1])
        if usage
        else None,
    )


def delta(content: str | None) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=content))])


def make_client(create: Any) -> tuple[OpenAICompatibleClient, MagicMock]:
    sdk = MagicMock()
    sdk.chat.completions.create = MagicMock(side_effect=create)
    client = OpenAICompatibleClient(
        sdk, model="test-model", temperature=0.2, no_think_directive="/no_think"
    )
    return client, sdk


def test_generate_returns_content_and_usage() -> None:
    client, sdk = make_client(lambda **_: completion("hello"))

    response = client.generate(MESSAGES)

    assert response.content == "hello"
    assert response.model == "test-model"
    assert response.usage == TokenUsage(7, 3)
    assert response.usage.total_tokens == 10
    sdk.chat.completions.create.assert_called_once_with(
        model="test-model",
        temperature=0.2,
        max_tokens=2048,
        messages=[
            {"role": "system", "content": "be brief"},
            {"role": "user", "content": "hi"},
        ],
    )


def test_generate_temperature_override_and_missing_fields() -> None:
    client, sdk = make_client(lambda **_: completion(None, usage=None))

    response = client.generate(MESSAGES, temperature=0.0)

    assert response.content == ""
    assert response.usage is None
    assert sdk.chat.completions.create.call_args.kwargs["temperature"] == 0.0


def test_stream_yields_only_text_fragments() -> None:
    chunks = [delta("Hel"), delta(None), SimpleNamespace(choices=[]), delta("lo")]
    client, sdk = make_client(lambda **_: iter(chunks))

    assert list(client.stream(MESSAGES)) == ["Hel", "lo"]
    assert sdk.chat.completions.create.call_args.kwargs["stream"] is True


@pytest.mark.parametrize(
    ("sdk_error", "expected"),
    [
        (openai.APIConnectionError(request=REQUEST), LLMConnectionError),
        (openai.APITimeoutError(request=REQUEST), LLMTimeoutError),
        (
            openai.InternalServerError(
                "boom", response=httpx.Response(500, request=REQUEST), body=None
            ),
            LLMResponseError,
        ),
    ],
)
def test_sdk_errors_are_translated(sdk_error: Exception, expected: type[Exception]) -> None:
    def fail(**_: Any) -> None:
        raise sdk_error

    client, _ = make_client(fail)

    with pytest.raises(expected):
        client.generate(MESSAGES)
    with pytest.raises(expected):
        list(client.stream(MESSAGES))


def test_error_in_the_middle_of_a_stream_is_translated() -> None:
    def broken_stream(**_: Any) -> Any:
        yield delta("partial")
        raise openai.APIConnectionError(request=REQUEST)

    client, _ = make_client(broken_stream)
    stream = client.stream(MESSAGES)

    assert next(stream) == "partial"
    with pytest.raises(LLMConnectionError):
        next(stream)


def test_no_choices_is_a_response_error() -> None:
    client, _ = make_client(lambda **_: SimpleNamespace(choices=[], usage=None))

    with pytest.raises(LLMResponseError):
        client.generate(MESSAGES)


@pytest.mark.parametrize("provider", list(LLMProvider))
def test_factory_builds_a_client_for_every_provider(provider: LLMProvider) -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://u:p@localhost/db",
        llm_provider=provider,
    )

    assert isinstance(create_llm_client(settings), OpenAICompatibleClient)


def test_thinking_false_appends_the_directive_without_mutating_messages() -> None:
    client, sdk = make_client(lambda **_: completion("ok"))

    client.generate(MESSAGES, thinking=False)

    sent = sdk.chat.completions.create.call_args.kwargs["messages"]
    assert sent[-1] == {"role": "user", "content": "hi /no_think"}
    assert MESSAGES[-1].content == "hi"


def test_thinking_false_is_a_no_op_without_a_directive() -> None:
    sdk = MagicMock()
    sdk.chat.completions.create.return_value = completion("ok")

    OpenAICompatibleClient(sdk, model="m").generate(MESSAGES, thinking=False)

    assert sdk.chat.completions.create.call_args.kwargs["messages"][-1]["content"] == "hi"
