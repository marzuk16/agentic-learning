from pathlib import Path
from unittest.mock import MagicMock

import fitz
import pytest
from sqlalchemy.orm import Session

from app.common.enums import ContentType
from app.common.exceptions import EmptyDocumentError, LLMConnectionError
from app.infrastructure.database.models import Chunk
from app.infrastructure.database.repositories import ChunkRepository
from app.rag.chunking import SlidingWindowChunker
from app.rag.loaders import Loader, PDFLoader
from app.rag.models import ContentUnit, LoadedDocument
from app.rag.services import IngestionService, RAGService, SearchService
from tests.fakes import FakeEmbeddingService, FakeLLMClient


class StubLoader(Loader):
    def __init__(self, *pages: str) -> None:
        self.pages = pages

    def load(self, source: Path) -> LoadedDocument:
        return LoadedDocument(
            title=source.stem,
            source=str(source),
            content_type=ContentType.PDF,
            content_units=[ContentUnit(i, text) for i, text in enumerate(self.pages, 1)],
            metadata={"author": "me"},
        )


def ingestion(session: MagicMock, *pages: str) -> tuple[IngestionService, FakeEmbeddingService]:
    embedder = FakeEmbeddingService()
    service = IngestionService(
        loader=StubLoader(*pages),
        chunker=SlidingWindowChunker(4, 0),
        embedding_service=embedder,
        session=session,
    )
    return service, embedder


def test_ingest_stores_document_and_embedded_chunks() -> None:
    session = MagicMock(spec=Session)
    service, embedder = ingestion(session, "aaaabbbb", "cc")

    document = service.ingest(Path("/tmp/report.pdf"))

    assert document.title == "report"
    assert document.content_type is ContentType.PDF
    assert embedder.embedded == ["aaaa", "bbbb", "cc"]
    stored: list[Chunk] = session.add_all.call_args.args[0]
    assert [chunk.chunk_index for chunk in stored] == [0, 1, 2]
    assert stored[2].embedding == [2.0, 1.0]
    session.commit.assert_called_once()
    session.rollback.assert_not_called()


def test_ingest_rolls_back_when_document_has_no_text() -> None:
    session = MagicMock(spec=Session)
    service, embedder = ingestion(session)

    with pytest.raises(EmptyDocumentError):
        service.ingest(Path("/tmp/scan.pdf"))

    assert embedder.embedded == []
    session.rollback.assert_called_once()
    session.commit.assert_not_called()


def make_search(results: list[Chunk]) -> tuple[SearchService, MagicMock, FakeEmbeddingService]:
    repository = MagicMock(spec=ChunkRepository)
    repository.similarity_search.return_value = results
    embedder = FakeEmbeddingService()
    return SearchService(embedder, repository, top_k=5), repository, embedder


def test_search_embeds_query_and_uses_default_or_explicit_limit() -> None:
    service, repository, embedder = make_search([])

    service.search("what is rag")
    service.search("what is rag", limit=2)

    assert embedder.embedded == ["what is rag", "what is rag"]
    assert [call.args[1] for call in repository.similarity_search.call_args_list] == [5, 2]


def test_rag_answer_puts_retrieved_context_in_the_prompt() -> None:
    search, _, _ = make_search([Chunk(content="Paris is in France."), Chunk(content="Second.")])
    llm = FakeLLMClient(["Paris is in France"])

    answer = list(RAGService(search, llm).stream_answer("Where is Paris?"))

    assert answer == ["Paris", "is", "in", "France"]
    system, user = llm.calls[0]
    assert system.role == "system"
    assert "Paris is in France.\n\nSecond." in user.content
    assert "Where is Paris?" in user.content


def test_rag_answer_propagates_llm_errors() -> None:
    search, _, _ = make_search([])
    llm = FakeLLMClient([LLMConnectionError("down")])

    with pytest.raises(LLMConnectionError):
        list(RAGService(search, llm).stream_answer("q"))


def test_pdf_loader_reads_text_pages_and_skips_blank_ones(tmp_path: Path) -> None:
    path = tmp_path / "sample.pdf"
    with fitz.open() as pdf:
        pdf.new_page().insert_text((72, 72), "Hello RAG")
        pdf.new_page()
        pdf.save(path)

    loaded = PDFLoader().load(path)

    assert loaded.title == "sample"
    assert loaded.content_type is ContentType.PDF
    assert [(unit.index, unit.content) for unit in loaded.content_units] == [(1, "Hello RAG")]
