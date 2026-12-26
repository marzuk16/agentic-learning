from enum import StrEnum
from http import HTTPStatus


class ErrorCode(StrEnum):
    """Machine-readable error names returned in the response envelope.

    Each code carries the HTTP status it is reported with, so the two cannot
    drift apart. Callers branch on the name, so it is never changed once
    released.
    """

    status: HTTPStatus

    def __new__(cls, value: str, status: HTTPStatus) -> "ErrorCode":
        member = str.__new__(cls, value)
        member._value_ = value
        member.status = status
        return member

    # Generic HTTP failures
    BAD_REQUEST = "BAD_REQUEST", HTTPStatus.BAD_REQUEST
    VALIDATION_FAILED = "VALIDATION_FAILED", HTTPStatus.BAD_REQUEST
    NOT_FOUND = "NOT_FOUND", HTTPStatus.NOT_FOUND
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED", HTTPStatus.METHOD_NOT_ALLOWED
    INTERNAL_ERROR = "INTERNAL_ERROR", HTTPStatus.INTERNAL_SERVER_ERROR

    # Dependencies
    DATABASE_UNAVAILABLE = "DATABASE_UNAVAILABLE", HTTPStatus.SERVICE_UNAVAILABLE
    UPSTREAM_FAILED = "UPSTREAM_FAILED", HTTPStatus.BAD_GATEWAY
    LLM_UNAVAILABLE = "LLM_UNAVAILABLE", HTTPStatus.SERVICE_UNAVAILABLE
    LLM_TIMEOUT = "LLM_TIMEOUT", HTTPStatus.GATEWAY_TIMEOUT
    LLM_RESPONSE_INVALID = "LLM_RESPONSE_INVALID", HTTPStatus.BAD_GATEWAY

    # Business rules
    AGENT_OUTPUT_INVALID = "AGENT_OUTPUT_INVALID", HTTPStatus.BAD_GATEWAY
    EMPTY_DOCUMENT = "EMPTY_DOCUMENT", HTTPStatus.UNPROCESSABLE_ENTITY
