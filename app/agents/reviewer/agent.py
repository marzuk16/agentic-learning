from app.agents.base import AgentResult, StructuredAgent
from app.agents.planner.schemas import Plan
from app.agents.reviewer.prompts import REVIEWER_SYSTEM_PROMPT, REVIEWER_USER_TEMPLATE
from app.agents.reviewer.schemas import Review


class ReviewerAgent(StructuredAgent[Review]):
    """Judges whether a plan answers the user request and lists what to fix."""

    name = "reviewer"
    system_prompt = REVIEWER_SYSTEM_PROMPT
    output_schema = Review

    def run(self, request: str, plan: Plan) -> AgentResult[Review]:
        return self._complete(
            REVIEWER_USER_TEMPLATE.format(request=request, plan=plan.model_dump_json())
        )
