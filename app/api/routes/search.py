from fastapi import APIRouter

from app.api.dependencies import SearchServiceDep
from app.api.schemas import SearchRequest, SearchResponse, SearchResult

router = APIRouter(prefix="/search", tags=["Search"])


@router.post("", response_model=SearchResponse)
def search(request: SearchRequest, search_service: SearchServiceDep) -> SearchResponse:
    """Return the stored chunks most similar to the query."""
    chunks = search_service.search(query=request.query, limit=request.limit)
    return SearchResponse(
        results=[
            SearchResult(id=str(chunk.id), content=chunk.content, metadata=chunk.metadata_)
            for chunk in chunks
        ]
    )
