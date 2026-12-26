import json
import logging

import pytest

from app.core.logging import JsonFormatter, configure_logging


def test_json_formatter_includes_extra_fields() -> None:
    record = logging.makeLogRecord(
        {"name": "app.llm", "levelname": "INFO", "msg": "llm.completed", "duration_ms": 42}
    )

    payload = json.loads(JsonFormatter().format(record))

    assert payload["event"] == "llm.completed"
    assert payload["logger"] == "app.llm"
    assert payload["duration_ms"] == 42


def test_configure_logging_is_idempotent(capsys: pytest.CaptureFixture[str]) -> None:
    root = logging.getLogger()
    saved_handlers, saved_level = root.handlers[:], root.level
    try:
        configure_logging("INFO")
        configure_logging("INFO")
        assert len(root.handlers) == 1

        logging.getLogger("test").info("hello", extra={"k": "v"})
        assert json.loads(capsys.readouterr().out)["k"] == "v"
    finally:
        root.handlers[:] = saved_handlers
        root.setLevel(saved_level)
