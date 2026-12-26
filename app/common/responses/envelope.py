"""The one response shape every JSON endpoint returns.

success:  {"data": ..., "meta": {"page": {...}}}      # page is null unless paginated
error:    {"meta": {"error": {"code", "message", "fields", "trace_id"}}}
"""

from pydantic import BaseModel

from app.common.enums import ErrorCode


class PageMeta(BaseModel):
    page: int
    size: int
    total_pages: int
    total_elements: int


class Meta(BaseModel):
    page: PageMeta | None = None


class ApiResponse[T](BaseModel):
    """Envelope for a successful response."""

    data: T
    meta: Meta = Meta()


class FieldError(BaseModel):
    field: str
    message: str


class ErrorBody(BaseModel):
    """`fields` is present only for validation failures."""

    code: ErrorCode
    message: str
    fields: list[FieldError] | None = None
    trace_id: str | None = None


class ErrorMeta(BaseModel):
    error: ErrorBody


class ErrorResponse(BaseModel):
    """Envelope for a failed response."""

    meta: ErrorMeta


def ok[T](data: T, page: PageMeta | None = None) -> ApiResponse[T]:
    return ApiResponse(data=data, meta=Meta(page=page))
