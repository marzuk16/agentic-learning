from enum import StrEnum


class ContentType(StrEnum):
    """Format of an ingested source document."""

    PDF = "pdf"
    DOCX = "docx"
    MARKDOWN = "markdown"
    TEXT = "text"
