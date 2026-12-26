"""FastAPI dependencies: the composition root for request handling.

Long-lived objects (engine, LLM client, embedding model, compiled workflow) are
built once in `app.main.lifespan` and read from `app.state`. Services are cheap
and assembled per request here, so routes never construct object graphs.

Tests replace the leaf providers through `app.dependency_overrides`.
"""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.infrastructure.database.repositories import ChunkRepository
from app.llm.base import LLMClient
from app.rag.chunking import SlidingWindowChunker
from app.rag.embeddings import EmbeddingService
from app.rag.loaders import PDFLoader
from app.rag.services import IngestionService, RAGService, SearchService
from app.workflows.plan_review import PlanReviewGraph

# --- Leaf providers (overridden in tests) -------------------------------------


def get_db(request: Request) -> Iterator[Session]:
    session: Session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


def get_llm(request: Request) -> LLMClient:
    llm: LLMClient = request.app.state.llm
    return llm


def get_embedding_service(request: Request) -> EmbeddingService:
    service: EmbeddingService = request.app.state.embedding_service
    return service


def get_plan_review_graph(request: Request) -> PlanReviewGraph:
    graph: PlanReviewGraph = request.app.state.plan_review_graph
    return graph


SettingsDep = Annotated[Settings, Depends(get_settings)]
DbDep = Annotated[Session, Depends(get_db)]
LLMDep = Annotated[LLMClient, Depends(get_llm)]
EmbeddingDep = Annotated[EmbeddingService, Depends(get_embedding_service)]
PlanReviewGraphDep = Annotated[PlanReviewGraph, Depends(get_plan_review_graph)]

# --- Services -----------------------------------------------------------------


def get_search_service(db: DbDep, embedder: EmbeddingDep, settings: SettingsDep) -> SearchService:
    return SearchService(embedder, ChunkRepository(db), top_k=settings.top_k)


SearchServiceDep = Annotated[SearchService, Depends(get_search_service)]


def get_rag_service(search: SearchServiceDep, llm: LLMDep) -> RAGService:
    return RAGService(search, llm)


def get_ingestion_service(
    db: DbDep, embedder: EmbeddingDep, settings: SettingsDep
) -> IngestionService:
    return IngestionService(
        loader=PDFLoader(),
        chunker=SlidingWindowChunker(settings.chunk_size, settings.chunk_overlap),
        embedding_service=embedder,
        session=db,
    )


RAGServiceDep = Annotated[RAGService, Depends(get_rag_service)]
IngestionServiceDep = Annotated[IngestionService, Depends(get_ingestion_service)]
