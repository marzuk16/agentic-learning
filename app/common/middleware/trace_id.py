"""Gives every HTTP request a trace ID.

The ID is returned in a response header and in error bodies, and is added to
every log line written while the request is handled, so a caller's report can
be matched to the logs.
"""

import uuid
from contextvars import ContextVar

from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.common.constants.http import TRACE_ID_HEADER

_SCOPE_TYPE_HTTP = "http"
_SCOPE_STATE_KEY = "state"
_STATE_TRACE_ID_KEY = "trace_id"
_RESPONSE_START = "http.response.start"

_current_trace_id: ContextVar[str | None] = ContextVar("trace_id", default=None)


def current_trace_id() -> str | None:
    """Trace ID of the request being handled, or None outside a request."""
    return _current_trace_id.get()


def request_trace_id(request: Request) -> str | None:
    """Trace ID stored on the request. Unlike `current_trace_id`, this still
    works in the handler for unexpected errors, which runs after the
    middleware below has finished."""
    trace_id: str | None = getattr(request.state, _STATE_TRACE_ID_KEY, None)
    return trace_id


class TraceIdMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != _SCOPE_TYPE_HTTP:
            await self.app(scope, receive, send)
            return

        trace_id = uuid.uuid4().hex
        scope.setdefault(_SCOPE_STATE_KEY, {})[_STATE_TRACE_ID_KEY] = trace_id

        async def send_with_trace_id(message: Message) -> None:
            if message["type"] == _RESPONSE_START:
                MutableHeaders(scope=message)[TRACE_ID_HEADER] = trace_id
            await send(message)

        token = _current_trace_id.set(trace_id)
        try:
            await self.app(scope, receive, send_with_trace_id)
        finally:
            _current_trace_id.reset(token)
