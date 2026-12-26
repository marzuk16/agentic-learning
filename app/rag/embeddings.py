"""Embedding services: turn text chunks into vectors."""

from abc import ABC, abstractmethod

from app.rag.models import Embedding, TextChunk


class EmbeddingService(ABC):
    @abstractmethod
    def embed(self, chunk: TextChunk) -> Embedding:
        """Embed a single chunk."""

    @abstractmethod
    def embed_many(self, chunks: list[TextChunk]) -> list[Embedding]:
        """Embed chunks in one batch, preserving order."""


class SentenceTransformerEmbeddingService(EmbeddingService):
    """Local embeddings via `sentence-transformers`. Loading the model is slow,
    so build one instance at startup and share it."""

    def __init__(self, model_name: str, expected_dim: int) -> None:
        # Imported here so that importing this module (and everything that
        # depends on the interface) does not pull in torch.
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self._model = SentenceTransformer(model_name)
        self.dimension = self._model.get_embedding_dimension()

        # The DB vector column has a fixed width, so the model must produce
        # vectors of exactly that size or every insert/search breaks.
        # Fail loudly at startup instead.
        if self.dimension != expected_dim:
            raise ValueError(
                f"Embedding model '{model_name}' produces {self.dimension}-dim vectors, "
                f"but EMBEDDING_DIM is {expected_dim}. Set EMBEDDING_DIM={self.dimension} "
                "and recreate the chunks table so the vector column matches."
            )

    def embed(self, chunk: TextChunk) -> Embedding:
        return self.embed_many([chunk])[0]

    def embed_many(self, chunks: list[TextChunk]) -> list[Embedding]:
        vectors = self._model.encode([chunk.content for chunk in chunks])
        return [
            Embedding(vector=vector.tolist(), model=self.model_name, metadata=chunk.metadata)
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
