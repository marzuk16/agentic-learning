"""Application entry point: `uvicorn app.main:app`."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from app.agents.planner.agent import PlannerAgent
from app.agents.reviewer.agent import ReviewerAgent
from app.api.routes import chat, documents, health, search, workflows
from app.core.config import get_settings
from app.core.exceptions import (
    AppError,
    EmptyDocumentError,
    LLMConnectionError,
    LLMResponseError,
    LLMTimeoutError,
)
from app.core.logging import configure_logging
from app.infrastructure.database.session import build_engine, build_session_factory
from app.llm.factory import create_llm_client
from app.rag.embeddings import SentenceTransformerEmbeddingService
from app.workflows.plan_review import build_plan_review_graph

logger = logging.getLogger(__name__)

# Most specific first; anything else derived from AppError is a 500.
_STATUS_BY_ERROR: list[tuple[type[AppError], int]] = [
    (EmptyDocumentError, 422),
    (LLMTimeoutError, 504),
    (LLMConnectionError, 503),
    (LLMResponseError, 502),
]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Build the long-lived objects once and expose them on `app.state`."""
    settings = get_settings()
    configure_logging(settings.log_level, json_output=settings.log_json)

    engine = build_engine(settings)
    llm = create_llm_client(settings)

    app.state.session_factory = build_session_factory(engine)
    app.state.llm = llm
    app.state.embedding_service = SentenceTransformerEmbeddingService(
        settings.embedding_model,
        expected_dim=settings.embedding_dim,
    )
    app.state.plan_review_graph = build_plan_review_graph(
        PlannerAgent(llm),
        ReviewerAgent(llm),
        max_revisions=settings.workflow_max_revisions,
    )
    logger.info(
        "app.started",
        extra={"llm_provider": settings.llm_provider.value, "llm_model": settings.llm_model},
    )

    yield

    engine.dispose()


async def handle_app_error(request: Request, error: Exception) -> JSONResponse:
    status = next(
        (code for kind, code in _STATUS_BY_ERROR if isinstance(error, kind)),
        500,
    )
    logger.warning(
        "api.error",
        extra={"path": request.url.path, "status": status, "error_type": type(error).__name__},
    )
    return JSONResponse(status_code=status, content={"detail": str(error)})


async def handle_database_unavailable(request: Request, error: Exception) -> JSONResponse:
    """OperationalError means the database could not be reached or dropped the
    connection. The message is not returned: it can contain the connection URL."""
    logger.error("api.database_unavailable", extra={"path": request.url.path})
    return JSONResponse(status_code=503, content={"detail": "Database is not reachable."})


def create_app() -> FastAPI:
    app = FastAPI(title="Agentic AI Platform", lifespan=lifespan)
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(OperationalError, handle_database_unavailable)

    for module in (health, chat, documents, search, workflows):
        app.include_router(module.router)

    return app


app = create_app()
