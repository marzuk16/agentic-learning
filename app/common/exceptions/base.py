"""Root of the application exception hierarchy.

Everything the app raises on purpose derives from `AppError`. Each subclass
declares the error code and HTTP status it maps to, so the API layer turns
failures into responses in one place (`app.common.exceptions.handlers`) and
the rest of the code never imports FastAPI.
"""

from http import HTTPStatus
from typing import ClassVar

from app.common.enums import ErrorCode


class AppError(Exception):
    """Base class for all expected application failures.

    The exception message is returned to the caller, so it must never carry
    internal detail such as URLs, credentials or queries.
    """

    code: ClassVar[ErrorCode] = ErrorCode.INTERNAL_ERROR
    status: ClassVar[HTTPStatus] = HTTPStatus.INTERNAL_SERVER_ERROR
