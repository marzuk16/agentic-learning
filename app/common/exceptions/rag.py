from http import HTTPStatus

from app.common.enums import ErrorCode
from app.common.exceptions.base import AppError


class EmptyDocumentError(AppError):
    """A document was loaded successfully but produced nothing to index.

    Typically a scanned / image-only PDF: the file parses fine and yields
    metadata, but no page carries a text layer, so chunking returns nothing.
    Without this the ingest would commit a document row with zero chunks and
    report success, leaving the document permanently unsearchable.
    """

    code = ErrorCode.EMPTY_DOCUMENT
    status = HTTPStatus.UNPROCESSABLE_ENTITY

    def __init__(self, source: str) -> None:
        self.source = source
        super().__init__(
            f"No extractable text found in '{source}'. "
            "The document appears to be scanned or image-only."
        )
