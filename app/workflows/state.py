"""State shared by the nodes of the plan-review workflow."""

import operator
from typing import Annotated, Literal, TypedDict

from app.agents.planner.schemas import Plan
from app.agents.reviewer.schemas import Review

WorkflowStatus = Literal["approved", "rejected", "failed"]


class StepTrace(TypedDict):
    """One agent execution, recorded for observability."""

    agent: str
    duration_ms: int
    total_tokens: int | None
    outcome: str


class WorkflowError(TypedDict):
    agent: str
    message: str


class PlanReviewState(TypedDict, total=False):
    request: str
    plan: Plan | None
    review: Review | None
    # Number of plans produced so far (1 = first draft).
    attempts: int
    error: WorkflowError | None
    # Reducer: each node returns the entries to append.
    trace: Annotated[list[StepTrace], operator.add]
