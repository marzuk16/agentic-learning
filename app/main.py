"""Application entry point: `uvicorn app.main:app`."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.agents.planner.agent import PlannerAgent
from app.agents.reviewer.agent import ReviewerAgent
from app.api.routes import chat, documents, health, search, workflows
from app.common.exceptions.handlers import register_exception_handlers
from app.common.middleware.trace_id import TraceIdMiddleware
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.infrastructure.database.session import build_engine, build_session_factory
from app.llm.factory import create_llm_client
from app.rag.embeddings import SentenceTransformerEmbeddingService
from app.workflows.plan_review import build_plan_review_graph

logger = logging.getLogger(__name__)

_APP_TITLE = "Agentic AI Platform"
_LOG_APP_STARTED = "app.started"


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
        _LOG_APP_STARTED,
        extra={"llm_provider": settings.llm_provider.value, "llm_model": settings.llm_model},
    )

    yield

    engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(title=_APP_TITLE, lifespan=lifespan)
    app.add_middleware(TraceIdMiddleware)
    register_exception_handlers(app)

    for module in (health, chat, documents, search, workflows):
        app.include_router(module.router)

    return app


app = create_app()
