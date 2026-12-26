from enum import StrEnum


class ErrorCode(StrEnum):
    """Machine-readable error names returned in the response envelope.

    Callers branch on these, so a value is never renamed once released.
    """

    # Generic HTTP failures
    BAD_REQUEST = "BAD_REQUEST"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    INTERNAL_ERROR = "INTERNAL_ERROR"

    # Dependencies
    DATABASE_UNAVAILABLE = "DATABASE_UNAVAILABLE"
    UPSTREAM_FAILED = "UPSTREAM_FAILED"
    LLM_UNAVAILABLE = "LLM_UNAVAILABLE"
    LLM_TIMEOUT = "LLM_TIMEOUT"
    LLM_RESPONSE_INVALID = "LLM_RESPONSE_INVALID"

    # Business rules
    AGENT_OUTPUT_INVALID = "AGENT_OUTPUT_INVALID"
    EMPTY_DOCUMENT = "EMPTY_DOCUMENT"
