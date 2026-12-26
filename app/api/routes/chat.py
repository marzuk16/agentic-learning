import logging
from collections.abc import Iterator
from itertools import chain

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.api.dependencies import RAGServiceDep
from app.api.schemas import ChatRequest
from app.core.exceptions import LLMError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/stream")
def chat_stream(request: ChatRequest, rag_service: RAGServiceDep) -> StreamingResponse:
    """Answer a question from the ingested documents, streamed as plain text."""
    tokens = rag_service.stream_answer(request.question)

    # Pull the first token before responding: retrieval runs and the LLM
    # connection is made here, so a failure becomes a proper HTTP error
    # instead of an empty 200.
    first = next(tokens, None)
    body = chain([first], tokens) if first is not None else iter(())

    return StreamingResponse(_until_failure(body), media_type="text/plain")


def _until_failure(tokens: Iterator[str]) -> Iterator[str]:
    """Once streaming has begun the status is already sent, so a late LLM
    failure can only end the stream. It is logged by the LLM client."""
    try:
        yield from tokens
    except LLMError:
        logger.warning("chat.stream_interrupted")
