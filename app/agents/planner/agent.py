from collections.abc import Sequence

from app.agents.base import AgentResult, StructuredAgent
from app.agents.planner.prompts import (
    PLANNER_REQUEST_TEMPLATE,
    PLANNER_REVISION_TEMPLATE,
    PLANNER_SYSTEM_PROMPT,
)
from app.agents.planner.schemas import Plan


class PlannerAgent(StructuredAgent[Plan]):
    """Breaks a user request into an ordered list of executable steps."""

    name = "planner"
    system_prompt = PLANNER_SYSTEM_PROMPT
    output_schema = Plan

    def run(
        self,
        request: str,
        *,
        previous_plan: Plan | None = None,
        issues: Sequence[str] = (),
    ) -> AgentResult[Plan]:
        """Plan `request`. Pass `previous_plan` and `issues` to revise a rejected plan."""
        if previous_plan is None:
            prompt = PLANNER_REQUEST_TEMPLATE.format(request=request)
        else:
            prompt = PLANNER_REVISION_TEMPLATE.format(
                request=request,
                previous_plan=previous_plan.model_dump_json(),
                issues="\n".join(f"- {issue}" for issue in issues) or "- (none given)",
            )
        return self._complete(prompt)
