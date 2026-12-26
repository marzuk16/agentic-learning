"""Shared machinery for agents that return structured (JSON) output.

An agent is: a system prompt + an output schema + a method that builds the user
prompt. Agents know nothing about each other or about the workflow engine;
`app.workflows` wires them together.
"""

import logging
import re
import time
from dataclasses import dataclass
from typing import ClassVar

from pydantic import BaseModel, ValidationError

from app.common.constants.units import MS_PER_SECOND
from app.common.exceptions import AgentOutputError
from app.llm.base import LLMClient, Message, TokenUsage

logger = logging.getLogger(__name__)

# Reasoning models such as Qwen3 emit their scratchpad in <think> tags.
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)

# Structured output should be as deterministic as the model allows.
_DETERMINISTIC_TEMPERATURE = 0.0
# How many validation problems are quoted back in an `AgentOutputError`.
_MAX_REPORTED_PROBLEMS = 3


@dataclass(frozen=True, slots=True)
class AgentResult[OutputT: BaseModel]:
    output: OutputT
    usage: TokenUsage | None
    duration_ms: int


class StructuredAgent[OutputT: BaseModel]:
    """Base class: subclasses set the three class attributes and add a `run` method."""

    name: ClassVar[str]
    system_prompt: ClassVar[str]
    output_schema: type[OutputT]

    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    def _complete(self, user_prompt: str) -> AgentResult[OutputT]:
        started = time.perf_counter()
        response = self._llm.generate(
            [Message.system(self.system_prompt), Message.user(user_prompt)],
            temperature=_DETERMINISTIC_TEMPERATURE,
            # Reasoning adds minutes on a local model without improving JSON.
            thinking=False,
        )
        duration_ms = round((time.perf_counter() - started) * MS_PER_SECOND)

        try:
            output = self.output_schema.model_validate_json(extract_json(response.content))
        except (ValidationError, ValueError) as error:
            logger.warning("agent.invalid_output", extra={"agent": self.name})
            raise AgentOutputError(
                self.name,
                _summarise(error),
                duration_ms=duration_ms,
                total_tokens=response.usage.total_tokens if response.usage else None,
            ) from error

        logger.info(
            "agent.completed",
            extra={
                "agent": self.name,
                "duration_ms": duration_ms,
                "total_tokens": response.usage.total_tokens if response.usage else None,
            },
        )
        return AgentResult(output=output, usage=response.usage, duration_ms=duration_ms)


def extract_json(text: str) -> str:
    """Return the JSON object embedded in an LLM reply.

    Tolerates <think> blocks, Markdown code fences and prose around the object.
    """
    text = _THINK_BLOCK.sub("", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found in the reply")
    return text[start : end + 1]


def _summarise(error: Exception) -> str:
    if isinstance(error, ValidationError):
        problems = [
            f"{'.'.join(str(part) for part in item['loc']) or 'root'}: {item['msg']}"
            for item in error.errors()
        ]
        return "; ".join(problems[:_MAX_REPORTED_PROBLEMS])
    return str(error)
