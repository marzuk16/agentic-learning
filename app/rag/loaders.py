"""Document loaders: turn a file on disk into a `LoadedDocument`."""

from abc import ABC, abstractmethod
from pathlib import Path

import fitz

from app.common.enums import ContentType
from app.rag.models import ContentUnit, LoadedDocument


class Loader(ABC):
    @abstractmethod
    def load(self, source: Path) -> LoadedDocument:
        """Read `source` and return its text, one content unit per page/section."""


class PDFLoader(Loader):
    def load(self, source: Path) -> LoadedDocument:
        with fitz.open(source) as document:
            metadata = dict(document.metadata or {})
            content_units = [
                ContentUnit(index=page_number, content=text)
                for page_number, page in enumerate(document, start=1)
                # Pages without a text layer (scans, images) are skipped.
                if (text := page.get_text().strip())
            ]

        return LoadedDocument(
            title=metadata.get("title") or source.stem,
            source=str(source),
            content_type=ContentType.PDF,
            content_units=content_units,
            metadata=metadata,
        )
