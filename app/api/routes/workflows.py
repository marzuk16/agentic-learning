from fastapi import APIRouter

from app.api.dependencies import PlanReviewGraphDep
from app.api.dto.requests import PlanReviewRequest
from app.api.dto.responses import PlanReviewResponse
from app.common.constants import Routes, Tags
from app.common.responses import ApiResponse, ok
from app.workflows.plan_review import run_plan_review, workflow_status

router = APIRouter(tags=[Tags.WORKFLOWS])


@router.post(Routes.WORKFLOWS_PLAN_REVIEW)
def plan_review(
    body: PlanReviewRequest, graph: PlanReviewGraphDep
) -> ApiResponse[PlanReviewResponse]:
    """Draft a plan for the request and have it reviewed (and revised if rejected)."""
    state = run_plan_review(graph, body.request)
    return ok(
        PlanReviewResponse(
            status=workflow_status(state),
            attempts=state.get("attempts", 0),
            plan=state.get("plan"),
            review=state.get("review"),
            error=state.get("error"),
            trace=state.get("trace", []),
        )
    )
