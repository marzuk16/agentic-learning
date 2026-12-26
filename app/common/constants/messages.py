"""Human-readable error messages returned to API callers.

None of these may contain internal detail (URLs, queries, stack traces).
"""

from typing import Final

INTERNAL_ERROR: Final = "Something went wrong. Quote the trace ID when reporting this."
VALIDATION_FAILED: Final = "The request is not valid."
DATABASE_UNAVAILABLE: Final = "Database is not reachable."

LLM_TIMEOUT: Final = "LLM request timed out."
LLM_NO_CHOICES: Final = "LLM returned no choices."
LLM_REQUEST_FAILED: Final = "LLM request failed."
LLM_UNREACHABLE: Final = "Could not reach the LLM endpoint. Is the model server running?"
LLM_HTTP_ERROR: Final = "LLM endpoint returned HTTP {status}."
