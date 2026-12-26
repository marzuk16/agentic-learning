"""Tests against real services. Deselected by default; run with
`make test-integration` after `make db-up db-init` and `make llm`.

They read the real `.env` (unit tests never do).
"""

from collections.abc import Iterator

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.common.enums import ContentType
from app.core.config import Settings
from app.infrastructure.database.models import Chunk, Document
from app.infrastructure.database.repositories import ChunkRepository, DocumentRepository
from app.infrastructure.database.session import build_engine, build_session_factory
from app.llm.base import Message
from app.llm.factory import create_llm_client

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def settings() -> Iterator[Settings]:
    # tests/conftest.py puts a placeholder DATABASE_URL in the environment for
    # the unit tests, and environment variables win over `.env`. Remove it so
    # the real value from `.env` is used here.
    with pytest.MonkeyPatch.context() as patch:
        patch.delenv("DATABASE_URL")
        yield Settings(_env_file=".env")


@pytest.fixture
def session(settings: Settings) -> Iterator[Session]:
    engine = build_engine(settings)
    db = build_session_factory(engine)()
    try:
        yield db
    finally:
        db.rollback()  # leave no test rows behind
        db.close()
        engine.dispose()


def unit_vector(dim: int, axis: int) -> list[float]:
    return [1.0 if i == axis else 0.0 for i in range(dim)]


def test_pgvector_similarity_search_orders_by_cosine_distance(
    session: Session, settings: Settings
) -> None:
    session.execute(text("SELECT 1"))
    document = DocumentRepository(session).create(
        Document(title="it", source="integration-test", content_type=ContentType.TEXT)
    )
    chunks = ChunkRepository(session)
    dim = settings.embedding_dim
    chunks.create_many(
        [
            Chunk(
                document_id=document.id,
                chunk_index=i,
                content=f"axis-{i}",
                embedding=unit_vector(dim, i),
            )
            for i in range(3)
        ]
    )

    nearest = chunks.similarity_search(unit_vector(dim, 1), limit=1)

    assert nearest[0].content == "axis-1"


def test_local_llm_generates_and_streams(settings: Settings) -> None:
    llm = create_llm_client(settings)
    messages = [Message.user("Reply with the single word: pong")]

    assert llm.generate(messages).content.strip()
    assert "".join(llm.stream(messages)).strip()
