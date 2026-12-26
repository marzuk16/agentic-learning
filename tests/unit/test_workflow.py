import json

import pytest

from app.agents.planner.agent import PlannerAgent
from app.agents.reviewer.agent import ReviewerAgent
from app.common.exceptions import LLMConnectionError, LLMError
from app.workflows.plan_review import build_plan_review_graph, run_plan_review, workflow_status
from app.workflows.state import PlanReviewState
from tests.fakes import FakeLLMClient


def plan(goal: str) -> str:
    return json.dumps({"goal": goal, "steps": [{"title": "Do", "description": "Do it"}]})


APPROVE = '{"approved": true, "summary": "Good", "issues": []}'
REJECT = '{"approved": false, "summary": "Weak", "issues": ["Too vague"]}'


def run(
    replies: list[str | LLMError], max_revisions: int = 2
) -> tuple[PlanReviewState, FakeLLMClient]:
    # Planner and reviewer share one scripted LLM, so replies are consumed in
    # execution order: plan, review, plan, review, ...
    llm = FakeLLMClient(replies)
    graph = build_plan_review_graph(
        PlannerAgent(llm), ReviewerAgent(llm), max_revisions=max_revisions
    )
    return run_plan_review(graph, "Deploy the service"), llm


def test_approved_on_first_attempt() -> None:
    state, llm = run([plan("v1"), APPROVE])

    assert workflow_status(state) == "approved"
    assert state["attempts"] == 1
    assert [(step["agent"], step["outcome"]) for step in state["trace"]] == [
        ("planner", "planned"),
        ("reviewer", "approved"),
    ]
    assert state["trace"][0]["total_tokens"] == 15
    assert len(llm.calls) == 2


def test_rejected_plan_is_revised_with_reviewer_feedback() -> None:
    state, llm = run([plan("v1"), REJECT, plan("v2"), APPROVE])

    assert workflow_status(state) == "approved"
    assert state["attempts"] == 2
    assert state["plan"] is not None and state["plan"].goal == "v2"
    revision_prompt = llm.calls[2][1].content
    assert "Too vague" in revision_prompt
    assert "v1" in revision_prompt


def test_stops_as_rejected_when_revision_budget_is_exhausted() -> None:
    state, llm = run([plan("v1"), REJECT, plan("v2"), REJECT], max_revisions=1)

    assert workflow_status(state) == "rejected"
    assert state["attempts"] == 2
    assert len(llm.calls) == 4


def test_zero_revisions_means_a_single_pass() -> None:
    state, llm = run([plan("v1"), REJECT], max_revisions=0)

    assert workflow_status(state) == "rejected"
    assert len(llm.calls) == 2


def test_invalid_planner_output_fails_without_calling_the_reviewer() -> None:
    state, llm = run(["no json here"])

    assert workflow_status(state) == "failed"
    assert state["error"] is not None and state["error"]["agent"] == "planner"
    assert state["trace"][-1]["outcome"] == "invalid_output"
    assert state["trace"][-1]["total_tokens"] == 15
    assert len(llm.calls) == 1


def test_invalid_reviewer_output_fails_but_keeps_the_plan() -> None:
    state, _ = run([plan("v1"), "garbage"])

    assert workflow_status(state) == "failed"
    assert state["error"] is not None and state["error"]["agent"] == "reviewer"
    assert state["plan"] is not None and state["plan"].goal == "v1"


def test_llm_failures_propagate_to_the_caller() -> None:
    with pytest.raises(LLMConnectionError):
        run([plan("v1"), LLMConnectionError("down")])
