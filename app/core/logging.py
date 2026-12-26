"""Logging setup: one JSON object per line, built on the standard library.

Call sites attach structured fields with `extra={...}`:

    logger.info("llm.completed", extra={"model": model, "duration_ms": 412})

Never put prompt text, document content or credentials in `extra`.
"""

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

from app.common.middleware.trace_id import current_trace_id

# Attributes every LogRecord has; anything else was passed via `extra=`.
_STANDARD_ATTRS = frozenset(logging.makeLogRecord({}).__dict__) | {"message", "asctime"}


_TRACE_ID_ATTR = "trace_id"


class TraceIdFilter(logging.Filter):
    """Stamps each record with the trace ID of the request being handled."""

    def filter(self, record: logging.LogRecord) -> bool:
        if getattr(record, _TRACE_ID_ATTR, None) is None:
            trace_id = current_trace_id()
            if trace_id is not None:
                setattr(record, _TRACE_ID_ATTR, trace_id)
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
        }
        payload.update(
            {key: value for key, value in record.__dict__.items() if key not in _STANDARD_ATTRS}
        )
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO", *, json_output: bool = True) -> None:
    """Install a single stdout handler on the root logger (idempotent)."""
    handler = logging.StreamHandler(sys.stdout)
    handler.addFilter(TraceIdFilter())
    handler.setFormatter(
        JsonFormatter()
        if json_output
        else logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    )

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())

    # These log one line per HTTP request, including full URLs.
    for noisy in ("httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
