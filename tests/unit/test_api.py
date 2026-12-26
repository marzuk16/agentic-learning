"""HTTP-level tests. The app's lifespan is never started (`TestClient` is not
used as a context manager), so no database, model or LLM server is needed:
the leaf dependencies are replaced with fakes."""

import json
import uuid
from collections.abc import Iterator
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
from app.core.exceptions import LLMConnectionError, LLMError, LLMResponseError, LLMTimeoutError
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


# --- health -------------------------------------------------------------------


def test_health(api: Harness) -> None:
    response = api.client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "app": "agentic-learning"}


def test_readiness_reports_database_state(api: Harness) -> None:
    assert api.client.get("/health/ready").status_code == 200

    api.session.execute.side_effect = OperationalError("SELECT 1", {}, Exception("refused"))
    assert api.client.get("/health/ready").status_code == 503


# --- chat ---------------------------------------------------------------------


def test_chat_stream_returns_plain_text_tokens(api: Harness) -> None:
    api.stored_chunks(Chunk(id=uuid.uuid4(), content="Paris is in France."))
    llm = api.use_llm("Paris is in France")

    response = api.client.post("/chat/stream", json={"question": "Where is Paris?"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text == "ParisisinFrance"
    assert "Paris is in France." in llm.calls[0][1].content


def test_chat_rejects_empty_question(api: Harness) -> None:
    api.use_llm()

    assert api.client.post("/chat/stream", json={"question": ""}).status_code == 422


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (LLMConnectionError("server down"), 503),
        (LLMTimeoutError("too slow"), 504),
        (LLMResponseError("bad gateway"), 502),
    ],
)
def test_chat_maps_llm_failures_to_http_errors(api: Harness, error: LLMError, status: int) -> None:
    api.stored_chunks()
    api.use_llm(error)

    response = api.client.post("/chat/stream", json={"question": "hi"})

    assert response.status_code == status
    assert response.json() == {"detail": str(error)}


# --- search -------------------------------------------------------------------


def test_search_returns_matching_chunks(api: Harness) -> None:
    chunk_id = uuid.uuid4()
    api.stored_chunks(Chunk(id=chunk_id, content="hello", metadata_={"content_unit": 1}))

    response = api.client.post("/search", json={"query": "greeting", "limit": 3})

    assert response.status_code == 200
    assert response.json() == {
        "results": [{"id": str(chunk_id), "content": "hello", "metadata": {"content_unit": 1}}]
    }
    assert api.embedder.embedded == ["greeting"]


@pytest.mark.parametrize("payload", [{"query": ""}, {"query": "x", "limit": 0}, {"limit": 21}])
def test_search_validates_input(api: Harness, payload: dict[str, object]) -> None:
    assert api.client.post("/search", json=payload).status_code == 422


# --- documents ----------------------------------------------------------------


def test_upload_ingests_a_pdf(api: Harness) -> None:
    response = api.client.post(
        "/documents/upload",
        files={"file": ("../../notes.pdf", pdf_bytes("Hello RAG"), "application/pdf")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "notes"
    assert body["content_type"] == "pdf"
    assert api.embedder.embedded == ["Hello RAG"]
    api.session.commit.assert_called_once()


def test_upload_of_a_pdf_without_text_is_rejected(api: Harness) -> None:
    response = api.client.post(
        "/documents/upload",
        files={"file": ("scan.pdf", pdf_bytes(None), "application/pdf")},
    )

    assert response.status_code == 422
    assert "No extractable text" in response.json()["detail"]
    api.session.rollback.assert_called_once()
    api.session.commit.assert_not_called()


# --- workflows ----------------------------------------------------------------

PLAN = json.dumps({"goal": "Ship", "steps": [{"title": "Build", "description": "Build it"}]})
APPROVE = '{"approved": true, "summary": "Good", "issues": []}'


def test_plan_review_returns_plan_review_and_trace(api: Harness) -> None:
    api.use_llm(PLAN, APPROVE)

    response = api.client.post("/workflows/plan-review", json={"request": "Ship the service"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "approved"
    assert body["attempts"] == 1
    assert body["plan"]["steps"][0]["title"] == "Build"
    assert body["review"]["approved"] is True
    assert body["error"] is None
    assert [step["agent"] for step in body["trace"]] == ["planner", "reviewer"]


def test_plan_review_reports_invalid_agent_output_as_failed(api: Harness) -> None:
    api.use_llm("I refuse to answer in JSON")

    body = api.client.post("/workflows/plan-review", json={"request": "Ship"}).json()

    assert body["status"] == "failed"
    assert body["error"]["agent"] == "planner"
    assert body["plan"] is None


def test_plan_review_maps_llm_outage_to_503(api: Harness) -> None:
    api.use_llm(LLMConnectionError("server down"))

    response = api.client.post("/workflows/plan-review", json={"request": "Ship"})

    assert response.status_code == 503


def test_database_outage_is_a_503_without_leaking_details(api: Harness) -> None:
    api.use_llm()
    api.session.scalars.side_effect = OperationalError(
        "SELECT", {}, Exception("connection to postgresql://user:secret@db refused")
    )

    response = TestClient(api.app, raise_server_exceptions=False).post(
        "/search", json={"query": "x"}
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is not reachable."}
