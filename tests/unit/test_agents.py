import json

import pytest

from app.agents.base import extract_json
from app.agents.planner.agent import PlannerAgent
from app.agents.planner.schemas import Plan, PlanStep
from app.agents.reviewer.agent import ReviewerAgent
from app.common.exceptions import AgentOutputError, LLMTimeoutError
from app.llm.base import TokenUsage
from tests.fakes import FakeLLMClient

PLAN_JSON = json.dumps(
    {"goal": "Ship it", "steps": [{"title": "Build", "description": "Build the image"}]}
)
PLAN = Plan(goal="Ship it", steps=[PlanStep(title="Build", description="Build the image")])


@pytest.mark.parametrize(
    "reply",
    [
        PLAN_JSON,
        f"<think>\nThe user wants {{braces}} in thoughts\n</think>\n\n{PLAN_JSON}",
        f"Here is the plan:\n```json\n{PLAN_JSON}\n```\nHope it helps.",
    ],
)
def test_extract_json_tolerates_thinking_fences_and_prose(reply: str) -> None:
    assert json.loads(extract_json(reply)) == json.loads(PLAN_JSON)


def test_extract_json_rejects_replies_without_an_object() -> None:
    with pytest.raises(ValueError):
        extract_json("I cannot help with that.")


def test_planner_returns_a_validated_plan_with_usage() -> None:
    llm = FakeLLMClient([PLAN_JSON])

    result = PlannerAgent(llm).run("Deploy the service")

    assert result.output == PLAN
    assert result.usage == TokenUsage(10, 5)
    system, user = llm.calls[0]
    assert system.role == "system"
    assert "Deploy the service" in user.content


def test_planner_revision_prompt_includes_previous_plan_and_issues() -> None:
    llm = FakeLLMClient([PLAN_JSON])

    PlannerAgent(llm).run("Deploy", previous_plan=PLAN, issues=["No rollback step"])

    prompt = llm.calls[0][1].content
    assert "No rollback step" in prompt
    assert "Build the image" in prompt


@pytest.mark.parametrize(
    "reply",
    ["not json at all", '{"goal": "x", "steps": []}', '{"goal": "x"}', "{broken json}"],
)
def test_invalid_planner_output_raises_agent_output_error(reply: str) -> None:
    with pytest.raises(AgentOutputError) as raised:
        PlannerAgent(FakeLLMClient([reply])).run("Deploy")

    assert raised.value.agent == "planner"


def test_reviewer_returns_a_validated_review() -> None:
    llm = FakeLLMClient(['{"approved": false, "summary": "Incomplete", "issues": ["No tests"]}'])

    result = ReviewerAgent(llm).run("Deploy", PLAN)

    assert result.output.approved is False
    assert result.output.issues == ["No tests"]
    assert "Build the image" in llm.calls[0][1].content


def test_llm_errors_pass_through_agents_untouched() -> None:
    with pytest.raises(LLMTimeoutError):
        ReviewerAgent(FakeLLMClient([LLMTimeoutError("slow")])).run("Deploy", PLAN)


def test_agents_ask_for_no_reasoning() -> None:
    llm = FakeLLMClient([PLAN_JSON])

    PlannerAgent(llm).run("Deploy")

    assert llm.thinking == [False]
