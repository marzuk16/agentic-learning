from pydantic import BaseModel

from app.agents.planner.schemas import Plan
from app.agents.reviewer.schemas import Review
from app.common.enums import WorkflowStatus
from app.workflows.state import StepTrace, WorkflowError


class PlanReviewResponse(BaseModel):
    status: WorkflowStatus
    attempts: int
    plan: Plan | None
    review: Review | None
    error: WorkflowError | None
    trace: list[StepTrace]
