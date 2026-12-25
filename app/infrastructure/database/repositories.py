"""Database access for documents and chunks.

Repositories only add and query; the caller owns the transaction (see
`app.infrastructure.database.session.transaction`).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.infrastructure.database.models import Chunk, Document


class DocumentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, document: Document) -> Document:
        self.session.add(document)
        self.session.flush()
        return document


class ChunkRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_many(self, chunks: list[Chunk]) -> list[Chunk]:
        self.session.add_all(chunks)
        self.session.flush()
        return chunks

    def similarity_search(self, embedding: list[float], limit: int = 5) -> list[Chunk]:
        """Nearest chunks by cosine distance, closest first."""
        statement = select(Chunk).order_by(Chunk.embedding.cosine_distance(embedding)).limit(limit)
        return list(self.session.scalars(statement))
