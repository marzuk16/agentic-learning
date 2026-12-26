from http import HTTPStatus

from app.common.enums import ErrorCode
from app.common.exceptions.base import AppError


class LLMError(AppError):
    """An LLM call failed."""

    code = ErrorCode.UPSTREAM_FAILED
    status = HTTPStatus.BAD_GATEWAY


class LLMConnectionError(LLMError):
    """The LLM endpoint could not be reached (e.g. the MLX server is not running)."""

    code = ErrorCode.LLM_UNAVAILABLE
    status = HTTPStatus.SERVICE_UNAVAILABLE


class LLMTimeoutError(LLMError):
    """The LLM endpoint did not answer within the configured timeout."""

    code = ErrorCode.LLM_TIMEOUT
    status = HTTPStatus.GATEWAY_TIMEOUT


class LLMResponseError(LLMError):
    """The LLM answered, but with an error status or an unusable payload."""

    code = ErrorCode.LLM_RESPONSE_INVALID
    status = HTTPStatus.BAD_GATEWAY
