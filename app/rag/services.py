"""RAG use cases: ingest a document, search chunks, answer a question."""

import logging
from collections.abc import Iterator
from pathlib import Path

from sqlalchemy.orm import Session

from app.common.exceptions import EmptyDocumentError
from app.infrastructure.database.models import Chunk, Document
from app.infrastructure.database.repositories import ChunkRepository, DocumentRepository
from app.infrastructure.database.session import transaction
from app.llm.base import LLMClient, Message
from app.rag.chunking import Chunker
from app.rag.embeddings import EmbeddingService
from app.rag.loaders import Loader
from app.rag.models import TextChunk
from app.rag.prompts import RAG_SYSTEM_PROMPT, RAG_USER_PROMPT_TEMPLATE

logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(
        self,
        loader: Loader,
        chunker: Chunker,
        embedding_service: EmbeddingService,
        session: Session,
    ) -> None:
        self.loader = loader
        self.chunker = chunker
        self.embedding_service = embedding_service
        self.session = session
        self.document_repository = DocumentRepository(session)
        self.chunk_repository = ChunkRepository(session)

    def ingest(self, path: Path) -> Document:
        """Load, chunk, embed and store `path` in a single transaction."""
        with transaction(self.session):
            loaded = self.loader.load(path)

            document = self.document_repository.create(
                Document(
                    title=loaded.title,
                    source=loaded.source,
                    content_type=loaded.content_type,
                    metadata_=loaded.metadata,
                )
            )

            chunks = self.chunker.chunk(loaded)

            # A document with no chunks is unsearchable, so committing it
            # would be a silent failure. Raise before embedding so the
            # transaction rolls the document row back too.
            if not chunks:
                raise EmptyDocumentError(loaded.title)

            embeddings = self.embedding_service.embed_many(chunks)

            self.chunk_repository.create_many(
                [
                    Chunk(
                        document_id=document.id,
                        chunk_index=chunk.index,
                        content=chunk.content,
                        embedding=embedding.vector,
                        metadata_=chunk.metadata,
                    )
                    for chunk, embedding in zip(chunks, embeddings, strict=True)
                ]
            )

        logger.info(
            "rag.document_ingested",
            extra={"document_id": str(document.id), "chunks": len(chunks)},
        )
        return document


class SearchService:
    def __init__(
        self,
        embedding_service: EmbeddingService,
        chunk_repository: ChunkRepository,
        top_k: int,
    ) -> None:
        self.embedding_service = embedding_service
        self.chunk_repository = chunk_repository
        self.top_k = top_k

    def search(self, query: str, limit: int | None = None) -> list[Chunk]:
        embedding = self.embedding_service.embed(TextChunk(index=0, content=query))
        return self.chunk_repository.similarity_search(
            embedding.vector,
            limit if limit is not None else self.top_k,
        )


class RAGService:
    def __init__(self, search_service: SearchService, llm: LLMClient) -> None:
        self.search_service = search_service
        self.llm = llm

    def stream_answer(self, question: str) -> Iterator[str]:
        chunks = self.search_service.search(query=question)
        context = "\n\n".join(chunk.content for chunk in chunks)
        messages = [
            Message.system(RAG_SYSTEM_PROMPT),
            Message.user(RAG_USER_PROMPT_TEMPLATE.format(context=context, question=question)),
        ]
        yield from self.llm.stream(messages)
