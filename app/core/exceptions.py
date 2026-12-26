"""Application exception hierarchy.

Everything the app raises on purpose derives from `AppError`, so the API layer
can translate failures to HTTP responses in one place (`app.main`) and the rest
of the code never imports FastAPI.
"""


class AppError(Exception):
    """Base class for all expected application failures."""


# --- LLM ----------------------------------------------------------------------


class LLMError(AppError):
    """An LLM call failed."""


class LLMConnectionError(LLMError):
    """The LLM endpoint could not be reached (e.g. the MLX server is not running)."""


class LLMTimeoutError(LLMError):
    """The LLM endpoint did not answer within the configured timeout."""


class LLMResponseError(LLMError):
    """The LLM answered, but with an error status or an unusable payload."""


# --- Agents / workflows -------------------------------------------------------


class AgentOutputError(AppError):
    """An agent's LLM output could not be parsed into its output schema."""

    def __init__(
        self,
        agent: str,
        reason: str,
        *,
        duration_ms: int = 0,
        total_tokens: int | None = None,
    ) -> None:
        self.agent = agent
        self.reason = reason
        # The LLM call itself succeeded, so its cost is still worth tracing.
        self.duration_ms = duration_ms
        self.total_tokens = total_tokens
        super().__init__(f"Agent '{agent}' produced invalid output: {reason}")


# --- RAG ----------------------------------------------------------------------


class EmptyDocumentError(AppError):
    """A document was loaded successfully but produced nothing to index.

    Typically a scanned / image-only PDF: the file parses fine and yields
    metadata, but no page carries a text layer, so chunking returns nothing.
    Without this the ingest would commit a document row with zero chunks and
    report success, leaving the document permanently unsearchable.
    """

    def __init__(self, source: str) -> None:
        self.source = source
        super().__init__(
            f"No extractable text found in '{source}'. "
            "The document appears to be scanned or image-only."
        )
