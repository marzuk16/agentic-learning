"""HTTP header names, media types and upload defaults."""

from typing import Final

TRACE_ID_HEADER: Final = "X-Trace-Id"

MEDIA_TYPE_TEXT: Final = "text/plain"

# Name given to an uploaded file that arrives without one.
DEFAULT_UPLOAD_FILENAME: Final = "document.pdf"
