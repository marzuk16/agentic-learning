from enum import StrEnum, unique
from http import HTTPStatus

from app.common.enums.custom_status import CustomStatus


@unique
class ErrorCode(StrEnum):
    """Machine-readable error names returned in the response envelope.

    Each code carries the HTTP status it is reported with, and no two codes
    share a status: generic failures use the standard status, application
    failures use a `CustomStatus`. Callers branch on either, so neither is
    changed once released.
    """

    status: int

    def __new__(cls, value: str, status: int) -> "ErrorCode":
        member = str.__new__(cls, value)
        member._value_ = value
        member.status = status
        return member

    # Generic HTTP failures: standard statuses
    BAD_REQUEST = "BAD_REQUEST", HTTPStatus.BAD_REQUEST
    NOT_FOUND = "NOT_FOUND", HTTPStatus.NOT_FOUND
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED", HTTPStatus.METHOD_NOT_ALLOWED
    VALIDATION_FAILED = "VALIDATION_FAILED", HTTPStatus.UNPROCESSABLE_ENTITY
    INTERNAL_ERROR = "INTERNAL_ERROR", HTTPStatus.INTERNAL_SERVER_ERROR

    # Application failures: custom statuses
    EMPTY_DOCUMENT = "EMPTY_DOCUMENT", CustomStatus.EMPTY_DOCUMENT
    DATABASE_UNAVAILABLE = "DATABASE_UNAVAILABLE", CustomStatus.DATABASE_UNAVAILABLE
    UPSTREAM_FAILED = "UPSTREAM_FAILED", CustomStatus.UPSTREAM_FAILED
    LLM_UNAVAILABLE = "LLM_UNAVAILABLE", CustomStatus.LLM_UNAVAILABLE
    LLM_TIMEOUT = "LLM_TIMEOUT", CustomStatus.LLM_TIMEOUT
    LLM_RESPONSE_INVALID = "LLM_RESPONSE_INVALID", CustomStatus.LLM_RESPONSE_INVALID
    AGENT_OUTPUT_INVALID = "AGENT_OUTPUT_INVALID", CustomStatus.AGENT_OUTPUT_INVALID
