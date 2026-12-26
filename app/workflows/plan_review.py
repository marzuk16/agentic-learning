"""Plan-review workflow: the planner drafts, the reviewer judges, and a rejected
plan goes back to the planner until it is approved or the revision budget runs out.

    START -> planner -> reviewer -> END
                ^           |
                +-- revise -+

Error handling:
- An agent returning unusable output (`AgentOutputError`) ends the run with
  status "failed"; the partial result and trace are kept.
- Infrastructure failures (`LLMError`, e.g. the model server is down) are not
  caught: they propagate to the caller, which decides how to report them.
"""

from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Checkpointer

from app.agents.base import AgentResult
from app.agents.planner.agent import PlannerAgent
from app.agents.reviewer.agent import ReviewerAgent
from app.core.exceptions import AgentOutputError
from app.workflows.state import PlanReviewState, StepTrace, WorkflowStatus

type PlanReviewGraph = CompiledStateGraph[PlanReviewState, None, PlanReviewState, PlanReviewState]


def build_plan_review_graph(
    planner: PlannerAgent,
    reviewer: ReviewerAgent,
    *,
    max_revisions: int,
    checkpointer: Checkpointer = None,
) -> PlanReviewGraph:
    """Compile the workflow.

    `max_revisions` is how many times a rejected plan may be redrafted.
    `checkpointer` is the hook for persistence and human-in-the-loop interrupts;
    none is configured yet (see app/memory/README.md).
    """

    def plan_node(state: PlanReviewState) -> dict[str, Any]:
        review = state.get("review")
        try:
            result = planner.run(
                state["request"],
                previous_plan=state.get("plan"),
                issues=review.issues if review else (),
            )
        except AgentOutputError as error:
            return _failure(error)
        return {
            "plan": result.output,
            "attempts": state.get("attempts", 0) + 1,
            "trace": [_trace(planner.name, result, "planned")],
        }

    def review_node(state: PlanReviewState) -> dict[str, Any]:
        plan = state.get("plan")
        assert plan is not None, "reviewer runs only after a successful planner step"
        try:
            result = reviewer.run(state["request"], plan)
        except AgentOutputError as error:
            return _failure(error)
        outcome = "approved" if result.output.approved else "rejected"
        return {"review": result.output, "trace": [_trace(reviewer.name, result, outcome)]}

    def after_plan(state: PlanReviewState) -> str:
        return END if state.get("error") else "reviewer"

    def after_review(state: PlanReviewState) -> str:
        review = state.get("review")
        if state.get("error") or review is None or review.approved:
            return END
        if state.get("attempts", 0) > max_revisions:
            return END
        return "planner"

    graph = StateGraph(PlanReviewState)
    graph.add_node("planner", plan_node)
    graph.add_node("reviewer", review_node)
    graph.add_edge(START, "planner")
    graph.add_conditional_edges("planner", after_plan, ["reviewer", END])
    graph.add_conditional_edges("reviewer", after_review, ["planner", END])
    return graph.compile(checkpointer=checkpointer)


def run_plan_review(graph: PlanReviewGraph, request: str) -> PlanReviewState:
    """Run the workflow to completion for one request."""
    final = graph.invoke({"request": request, "attempts": 0, "trace": []})
    return PlanReviewState(**final)  # type: ignore[typeddict-item]


def workflow_status(state: PlanReviewState) -> WorkflowStatus:
    if state.get("error"):
        return "failed"
    review = state.get("review")
    return "approved" if review is not None and review.approved else "rejected"


def _trace(agent: str, result: AgentResult[Any], outcome: str) -> StepTrace:
    return StepTrace(
        agent=agent,
        duration_ms=result.duration_ms,
        total_tokens=result.usage.total_tokens if result.usage else None,
        outcome=outcome,
    )


def _failure(error: AgentOutputError) -> dict[str, Any]:
    return {
        "error": {"agent": error.agent, "message": error.reason},
        "trace": [
            StepTrace(
                agent=error.agent,
                duration_ms=error.duration_ms,
                total_tokens=error.total_tokens,
                outcome="invalid_output",
            )
        ],
    }
