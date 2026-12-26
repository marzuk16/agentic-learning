"""Application exceptions, split by area.

`handlers` is deliberately not imported here: it depends on FastAPI, and this
package is used by code that must not.
"""

from app.common.exceptions.agents import AgentOutputError
from app.common.exceptions.base import AppError
from app.common.exceptions.database import DatabaseUnavailableError
from app.common.exceptions.llm import (
    LLMConnectionError,
    LLMError,
    LLMResponseError,
    LLMTimeoutError,
)
from app.common.exceptions.rag import EmptyDocumentError

__all__ = [
    "AgentOutputError",
    "AppError",
    "DatabaseUnavailableError",
    "EmptyDocumentError",
    "LLMConnectionError",
    "LLMError",
    "LLMResponseError",
    "LLMTimeoutError",
]
