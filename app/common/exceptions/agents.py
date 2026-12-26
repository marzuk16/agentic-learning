from http import HTTPStatus

from app.common.enums import ErrorCode
from app.common.exceptions.base import AppError


class AgentOutputError(AppError):
    """An agent's LLM output could not be parsed into its output schema."""

    code = ErrorCode.AGENT_OUTPUT_INVALID
    status = HTTPStatus.BAD_GATEWAY

    def __init__(
        self,
        agent: str,
        reason: str,
        *,
        duration_ms: int = 0,
        total_tokens: int | None = None,
    ) -> None:
        self.agent = agent
        self.reason = reason
        # The LLM call itself succeeded, so its cost is still worth tracing.
        self.duration_ms = duration_ms
        self.total_tokens = total_tokens
        super().__init__(f"Agent '{agent}' produced invalid output: {reason}")
