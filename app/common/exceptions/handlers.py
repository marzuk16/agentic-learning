"""The one place failures become HTTP responses.

Every handler returns the error envelope. Expected failures are logged as
warnings without a stack trace; unexpected ones as errors with it.
"""

import logging
from collections.abc import Sequence
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException

from app.common.constants import messages
from app.common.constants.http import TRACE_ID_HEADER
from app.common.enums import ErrorCode
from app.common.exceptions.base import AppError
from app.common.exceptions.database import DatabaseUnavailableError
from app.common.middleware.trace_id import request_trace_id
from app.common.responses import ErrorBody, ErrorMeta, ErrorResponse, FieldError

logger = logging.getLogger(__name__)

_LOG_API_ERROR = "api.error"
_LOG_UNEXPECTED_ERROR = "api.unexpected_error"

_CODE_BY_STATUS: dict[int, ErrorCode] = {
    HTTPStatus.NOT_FOUND: ErrorCode.NOT_FOUND,
    HTTPStatus.METHOD_NOT_ALLOWED: ErrorCode.METHOD_NOT_ALLOWED,
}

# Validation locations start with where the value came from ("body", "query").
_LOCATION_PREFIX_LENGTH = 1
_FIELD_PATH_SEPARATOR = "."


def error_response(
    request: Request,
    *,
    status: int,
    code: ErrorCode,
    message: str,
    fields: list[FieldError] | None = None,
) -> JSONResponse:
    trace_id = request_trace_id(request)
    body = ErrorResponse(
        meta=ErrorMeta(
            error=ErrorBody(code=code, message=message, fields=fields, trace_id=trace_id)
        )
    )
    headers = {TRACE_ID_HEADER: trace_id} if trace_id else None
    return JSONResponse(
        status_code=status, content=body.model_dump(mode="json", exclude_none=True), headers=headers
    )


def _log_expected(request: Request, status: int, code: ErrorCode) -> None:
    logger.warning(
        _LOG_API_ERROR,
        extra={"path": request.url.path, "status": int(status), "code": code.value},
    )


async def handle_app_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, AppError)
    _log_expected(request, error.status, error.code)
    return error_response(request, status=error.status, code=error.code, message=str(error))


async def handle_database_unavailable(request: Request, error: Exception) -> JSONResponse:
    """The driver's message is not returned: it can contain the connection URL."""
    return await handle_app_error(request, DatabaseUnavailableError())


async def handle_validation_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RequestValidationError)
    _log_expected(request, HTTPStatus.BAD_REQUEST, ErrorCode.VALIDATION_FAILED)
    return error_response(
        request,
        status=HTTPStatus.BAD_REQUEST,
        code=ErrorCode.VALIDATION_FAILED,
        message=messages.VALIDATION_FAILED,
        fields=[
            FieldError(field=_field_path(item["loc"]), message=item["msg"])
            for item in error.errors()
        ],
    )


async def handle_http_exception(request: Request, error: Exception) -> JSONResponse:
    """Raised by the framework itself, e.g. for an unknown path."""
    assert isinstance(error, HTTPException)
    code = _CODE_BY_STATUS.get(error.status_code, _fallback_code(error.status_code))
    _log_expected(request, error.status_code, code)
    return error_response(request, status=error.status_code, code=code, message=str(error.detail))


async def handle_unexpected_error(request: Request, error: Exception) -> JSONResponse:
    """Anything nobody planned for. The caller gets a generic message; the
    detail goes to the logs only."""
    logger.error(
        _LOG_UNEXPECTED_ERROR,
        exc_info=error,
        extra={
            "path": request.url.path,
            "error_type": type(error).__name__,
            "trace_id": request_trace_id(request),
        },
    )
    return error_response(
        request,
        status=HTTPStatus.INTERNAL_SERVER_ERROR,
        code=ErrorCode.INTERNAL_ERROR,
        message=messages.INTERNAL_ERROR,
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(OperationalError, handle_database_unavailable)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(HTTPException, handle_http_exception)
    app.add_exception_handler(Exception, handle_unexpected_error)


def _fallback_code(status: int) -> ErrorCode:
    if status >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return ErrorCode.INTERNAL_ERROR
    return ErrorCode.BAD_REQUEST


def _field_path(location: Sequence[Any]) -> str:
    """("body", "steps", 0, "title") -> "steps.0.title"."""
    parts = location[_LOCATION_PREFIX_LENGTH:] or location
    return _FIELD_PATH_SEPARATOR.join(str(part) for part in parts)
