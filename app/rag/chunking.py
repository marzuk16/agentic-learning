"""Chunkers: split a loaded document into pieces small enough to embed."""

from abc import ABC, abstractmethod

from app.rag.models import LoadedDocument, TextChunk


class Chunker(ABC):
    @abstractmethod
    def chunk(self, document: LoadedDocument) -> list[TextChunk]:
        """Split every content unit of `document`; chunk indexes are document-wide."""


class SlidingWindowChunker(Chunker):
    """Fixed-size character windows, each overlapping the previous one.

    Chunks never span content units (pages), so a chunk can always be traced
    back to the unit it came from.
    """

    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if not 0 <= chunk_overlap < chunk_size:
            # overlap >= size would mean the window never advances.
            raise ValueError("chunk_overlap must be >= 0 and smaller than chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk(self, document: LoadedDocument) -> list[TextChunk]:
        chunks: list[TextChunk] = []
        for unit in document.content_units:
            for text in self._windows(unit.content):
                chunks.append(
                    TextChunk(
                        index=len(chunks),
                        content=text,
                        metadata={"source": document.source, "content_unit": unit.index},
                    )
                )
        return chunks

    def _windows(self, text: str) -> list[str]:
        windows: list[str] = []
        step = self.chunk_size - self.chunk_overlap
        start = 0
        while start < len(text):
            end = start + self.chunk_size
            windows.append(text[start:end])
            if end >= len(text):
                # This window reached the end; another one would only repeat
                # the overlap that is already covered.
                break
            start += step
        return windows
