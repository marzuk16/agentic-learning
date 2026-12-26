from pydantic import BaseModel, Field

from app.common.constants.limits import MAX_PLAN_REQUEST_LENGTH, MIN_TEXT_LENGTH


class PlanReviewRequest(BaseModel):
    request: str = Field(min_length=MIN_TEXT_LENGTH, max_length=MAX_PLAN_REQUEST_LENGTH)
