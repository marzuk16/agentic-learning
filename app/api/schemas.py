"""HTTP request / response models."""

from typing import Any

from pydantic import BaseModel, Field

from app.agents.planner.schemas import Plan
from app.agents.reviewer.schemas import Review
from app.workflows.state import StepTrace, WorkflowError, WorkflowStatus


class HealthResponse(BaseModel):
    status: str
    app: str


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    limit: int | None = Field(default=None, ge=1, le=20)


class SearchResult(BaseModel):
    id: str
    content: str
    metadata: dict[str, Any] | None = None


class SearchResponse(BaseModel):
    results: list[SearchResult]


class DocumentResponse(BaseModel):
    id: str
    title: str
    source: str
    content_type: str


class PlanReviewRequest(BaseModel):
    request: str = Field(min_length=1, max_length=4000)


class PlanReviewResponse(BaseModel):
    status: WorkflowStatus
    attempts: int
    plan: Plan | None
    review: Review | None
    error: WorkflowError | None
    trace: list[StepTrace]
