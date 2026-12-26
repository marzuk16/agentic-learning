from pydantic import BaseModel, Field

from app.common.constants.limits import MAX_SEARCH_RESULTS, MIN_SEARCH_RESULTS, MIN_TEXT_LENGTH


class SearchRequest(BaseModel):
    query: str = Field(min_length=MIN_TEXT_LENGTH)
    limit: int | None = Field(default=None, ge=MIN_SEARCH_RESULTS, le=MAX_SEARCH_RESULTS)
