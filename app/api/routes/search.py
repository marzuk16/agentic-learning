from fastapi import APIRouter

from app.api.dependencies import SearchServiceDep
from app.api.dto.requests import SearchRequest
from app.api.dto.responses import SearchResult
from app.common.constants import Routes, Tags
from app.common.responses import ApiResponse, ok

router = APIRouter(tags=[Tags.SEARCH])


@router.post(Routes.SEARCH)
def search(
    request: SearchRequest, search_service: SearchServiceDep
) -> ApiResponse[list[SearchResult]]:
    """Return the stored chunks most similar to the query."""
    chunks = search_service.search(query=request.query, limit=request.limit)
    return ok(
        [
            SearchResult(id=str(chunk.id), content=chunk.content, metadata=chunk.metadata_)
            for chunk in chunks
        ]
    )
