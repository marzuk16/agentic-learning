from fastapi import APIRouter

from app.api.dependencies import PlanReviewGraphDep
from app.api.schemas import PlanReviewRequest, PlanReviewResponse
from app.workflows.plan_review import run_plan_review, workflow_status

router = APIRouter(prefix="/workflows", tags=["Workflows"])


@router.post("/plan-review", response_model=PlanReviewResponse)
def plan_review(body: PlanReviewRequest, graph: PlanReviewGraphDep) -> PlanReviewResponse:
    """Draft a plan for the request and have it reviewed (and revised if rejected)."""
    state = run_plan_review(graph, body.request)
    return PlanReviewResponse(
        status=workflow_status(state),
        attempts=state.get("attempts", 0),
        plan=state.get("plan"),
        review=state.get("review"),
        error=state.get("error"),
        trace=state.get("trace", []),
    )
