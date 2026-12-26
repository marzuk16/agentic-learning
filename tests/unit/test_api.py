"""HTTP-level tests. The app's lifespan is never started (`TestClient` is not
used as a context manager), so no database, model or LLM server is needed:
the leaf dependencies are replaced with fakes."""

import json
import logging
import uuid
from collections.abc import Iterator
from http import HTTPStatus
from typing import Any
from unittest.mock import MagicMock

import fitz
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.agents.planner.agent import PlannerAgent
from app.agents.reviewer.agent import ReviewerAgent
from app.api.dependencies import (
    get_db,
    get_embedding_service,
    get_llm,
    get_plan_review_graph,
)
from app.common.constants import Routes, messages
from app.common.constants.http import TRACE_ID_HEADER
from app.common.constants.limits import MAX_SEARCH_RESULTS
from app.common.enums import ContentType, CustomStatus, ErrorCode, HealthStatus, WorkflowStatus
from app.common.exceptions import LLMConnectionError, LLMError, LLMResponseError, LLMTimeoutError
from app.infrastructure.database.models import Chunk
from app.main import create_app
from app.workflows.plan_review import build_plan_review_graph
from tests.fakes import FakeEmbeddingService, FakeLLMClient


class Harness:
    def __init__(self) -> None:
        self.app = create_app()
        self.session = MagicMock(spec=Session)
        self.embedder = FakeEmbeddingService()
        self.app.dependency_overrides[get_db] = lambda: self.session
        self.app.dependency_overrides[get_embedding_service] = lambda: self.embedder
        self.client = TestClient(self.app)

    def use_llm(self, *replies: str | LLMError) -> FakeLLMClient:
        llm = FakeLLMClient(replies)
        graph = build_plan_review_graph(PlannerAgent(llm), ReviewerAgent(llm), max_revisions=1)
        self.app.dependency_overrides[get_llm] = lambda: llm
        self.app.dependency_overrides[get_plan_review_graph] = lambda: graph
        return llm

    def stored_chunks(self, *chunks: Chunk) -> None:
        self.session.scalars.return_value = list(chunks)


@pytest.fixture
def api() -> Iterator[Harness]:
    yield Harness()


def pdf_bytes(text: str | None) -> bytes:
    with fitz.open() as pdf:
        page = pdf.new_page()
        if text:
            page.insert_text((72, 72), text)
        return bytes(pdf.tobytes())


def error_of(response: Any) -> dict[str, Any]:
    """The error object of a failed response, checked to be a bare envelope."""
    body = response.json()
    assert set(body) == {"meta"}
    assert set(body["meta"]) == {"error"}
    error: dict[str, Any] = body["meta"]["error"]
    return error


# --- health -------------------------------------------------------------------


def test_health(api: Harness) -> None:
    response = api.client.get(Routes.HEALTH)

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {
        "data": {"status": HealthStatus.OK, "app": "agentic-learning"},
        "meta": {"page": None},
    }


def test_readiness_reports_database_state(api: Harness) -> None:
    assert api.client.get(Routes.HEALTH_READY).status_code == HTTPStatus.OK

    api.session.execute.side_effect = OperationalError("SELECT 1", {}, Exception("refused"))
    response = api.client.get(Routes.HEALTH_READY)

    assert response.status_code == CustomStatus.DATABASE_UNAVAILABLE
    assert error_of(response)["code"] == ErrorCode.DATABASE_UNAVAILABLE


# --- chat ---------------------------------------------------------------------


def test_chat_stream_returns_plain_text_tokens(api: Harness) -> None:
    api.stored_chunks(Chunk(id=uuid.uuid4(), content="Paris is in France."))
    llm = api.use_llm("Paris is in France")

    response = api.client.post(Routes.CHAT_STREAM, json={"question": "Where is Paris?"})

    assert response.status_code == HTTPStatus.OK
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == "ParisisinFrance"
    assert "Paris is in France." in llm.calls[0][1].content


def test_chat_rejects_empty_question(api: Harness) -> None:
    api.use_llm()

    response = api.client.post(Routes.CHAT_STREAM, json={"question": ""})

    assert response.status_code == ErrorCode.VALIDATION_FAILED.status
    assert error_of(response)["code"] == ErrorCode.VALIDATION_FAILED


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (
            LLMConnectionError("server down"),
            CustomStatus.LLM_UNAVAILABLE,
            ErrorCode.LLM_UNAVAILABLE,
        ),
        (LLMTimeoutError("too slow"), CustomStatus.LLM_TIMEOUT, ErrorCode.LLM_TIMEOUT),
        (
            LLMResponseError("bad gateway"),
            CustomStatus.LLM_RESPONSE_INVALID,
            ErrorCode.LLM_RESPONSE_INVALID,
        ),
    ],
)
def test_chat_maps_llm_failures_to_http_errors(
    api: Harness, error: LLMError, status: CustomStatus, code: ErrorCode
) -> None:
    api.stored_chunks()
    api.use_llm(error)

    response = api.client.post(Routes.CHAT_STREAM, json={"question": "hi"})

    assert response.status_code == status
    body = error_of(response)
    assert body["code"] == code
    assert body["message"] == str(error)


# --- search -------------------------------------------------------------------


def test_search_returns_matching_chunks(api: Harness) -> None:
    chunk_id = uuid.uuid4()
    api.stored_chunks(Chunk(id=chunk_id, content="hello", metadata_={"content_unit": 1}))

    response = api.client.post(Routes.SEARCH, json={"query": "greeting", "limit": 3})

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {
        "data": [{"id": str(chunk_id), "content": "hello", "metadata": {"content_unit": 1}}],
        "meta": {"page": None},
    }
    assert api.embedder.embedded == ["greeting"]


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"query": ""}, "query"),
        ({"query": "x", "limit": 0}, "limit"),
        ({"query": "x", "limit": MAX_SEARCH_RESULTS + 1}, "limit"),
        ({"limit": 1}, "query"),
    ],
)
def test_search_validation_names_the_invalid_field(
    api: Harness, payload: dict[str, object], field: str
) -> None:
    response = api.client.post(Routes.SEARCH, json=payload)

    assert response.status_code == ErrorCode.VALIDATION_FAILED.status
    error = error_of(response)
    assert error["code"] == ErrorCode.VALIDATION_FAILED
    assert error["message"] == messages.VALIDATION_FAILED
    assert [item["field"] for item in error["fields"]] == [field]


# --- documents ----------------------------------------------------------------


def test_upload_ingests_a_pdf(api: Harness) -> None:
    response = api.client.post(
        Routes.DOCUMENTS_UPLOAD,
        files={"file": ("../../notes.pdf", pdf_bytes("Hello RAG"), "application/pdf")},
    )

    assert response.status_code == HTTPStatus.OK
    body = response.json()["data"]
    assert body["title"] == "notes"
    assert body["content_type"] == ContentType.PDF
    assert api.embedder.embedded == ["Hello RAG"]
    api.session.commit.assert_called_once()


def test_upload_of_a_pdf_without_text_is_rejected(api: Harness) -> None:
    response = api.client.post(
        Routes.DOCUMENTS_UPLOAD,
        files={"file": ("scan.pdf", pdf_bytes(None), "application/pdf")},
    )

    assert response.status_code == CustomStatus.EMPTY_DOCUMENT
    error = error_of(response)
    assert error["code"] == ErrorCode.EMPTY_DOCUMENT
    assert "No extractable text" in error["message"]
    api.session.rollback.assert_called_once()
    api.session.commit.assert_not_called()


# --- workflows ----------------------------------------------------------------

PLAN = json.dumps({"goal": "Ship", "steps": [{"title": "Build", "description": "Build it"}]})
APPROVE = '{"approved": true, "summary": "Good", "issues": []}'


def test_plan_review_returns_plan_review_and_trace(api: Harness) -> None:
    api.use_llm(PLAN, APPROVE)

    response = api.client.post(Routes.WORKFLOWS_PLAN_REVIEW, json={"request": "Ship the service"})

    assert response.status_code == HTTPStatus.OK
    body = response.json()["data"]
    assert body["status"] == WorkflowStatus.APPROVED
    assert body["attempts"] == 1
    assert body["plan"]["steps"][0]["title"] == "Build"
    assert body["review"]["approved"] is True
    assert body["error"] is None
    assert [step["agent"] for step in body["trace"]] == ["planner", "reviewer"]


def test_plan_review_reports_invalid_agent_output_as_failed(api: Harness) -> None:
    api.use_llm("I refuse to answer in JSON")

    body = api.client.post(Routes.WORKFLOWS_PLAN_REVIEW, json={"request": "Ship"}).json()["data"]

    assert body["status"] == WorkflowStatus.FAILED
    assert body["error"]["agent"] == "planner"
    assert body["plan"] is None


def test_plan_review_reports_an_llm_outage(api: Harness) -> None:
    api.use_llm(LLMConnectionError("server down"))

    response = api.client.post(Routes.WORKFLOWS_PLAN_REVIEW, json={"request": "Ship"})

    assert response.status_code == CustomStatus.LLM_UNAVAILABLE


def test_database_outage_does_not_leak_details(api: Harness) -> None:
    api.use_llm()
    api.session.scalars.side_effect = OperationalError(
        "SELECT", {}, Exception("connection to postgresql://user:secret@db refused")
    )

    response = TestClient(api.app, raise_server_exceptions=False).post(
        Routes.SEARCH, json={"query": "x"}
    )

    assert response.status_code == CustomStatus.DATABASE_UNAVAILABLE
    error = error_of(response)
    assert error["code"] == ErrorCode.DATABASE_UNAVAILABLE
    assert error["message"] == messages.DATABASE_UNAVAILABLE


# --- envelope and error handling ----------------------------------------------


def test_every_response_carries_a_trace_id_header(api: Harness) -> None:
    first = api.client.get(Routes.HEALTH).headers[TRACE_ID_HEADER]
    second = api.client.get(Routes.HEALTH).headers[TRACE_ID_HEADER]

    assert first
    assert first != second


def test_error_body_repeats_the_trace_id_from_the_header(api: Harness) -> None:
    response = api.client.post(Routes.SEARCH, json={})

    assert error_of(response)["trace_id"] == response.headers[TRACE_ID_HEADER]


def test_unknown_path_uses_the_error_envelope(api: Harness) -> None:
    response = api.client.get("/no-such-route")

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert error_of(response)["code"] == ErrorCode.NOT_FOUND


def test_wrong_method_uses_the_error_envelope(api: Harness) -> None:
    response = api.client.get(Routes.SEARCH)

    assert response.status_code == HTTPStatus.METHOD_NOT_ALLOWED
    assert error_of(response)["code"] == ErrorCode.METHOD_NOT_ALLOWED


def test_unexpected_error_is_a_generic_500_and_logs_the_detail(
    api: Harness, caplog: pytest.LogCaptureFixture
) -> None:
    secret = "internal detail that must not reach the caller"
    api.session.scalars.side_effect = RuntimeError(secret)

    with caplog.at_level(logging.ERROR):
        response = TestClient(api.app, raise_server_exceptions=False).post(
            Routes.SEARCH, json={"query": "x"}
        )

    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
    error = error_of(response)
    assert error["code"] == ErrorCode.INTERNAL_ERROR
    assert error["message"] == messages.INTERNAL_ERROR
    assert secret not in response.text
    assert error["trace_id"] == response.headers[TRACE_ID_HEADER]
    assert any(secret in str(record.exc_info) for record in caplog.records)
