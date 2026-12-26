"""Plain data types passed between the RAG pipeline stages."""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class ContentType(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    MARKDOWN = "markdown"
    TEXT = "text"


@dataclass(slots=True)
class ContentUnit:
    """One natural unit of a source document, e.g. a PDF page."""

    index: int
    content: str


@dataclass(slots=True)
class LoadedDocument:
    title: str
    source: str
    content_type: ContentType
    content_units: list[ContentUnit]
    metadata: dict[str, Any]


@dataclass(slots=True)
class TextChunk:
    index: int
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Embedding:
    vector: list[float]
    model: str
    metadata: dict[str, Any] = field(default_factory=dict)
