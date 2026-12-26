from enum import StrEnum


class WorkflowStatus(StrEnum):
    """Final result of a plan-review run."""

    APPROVED = "approved"
    REJECTED = "rejected"
    FAILED = "failed"


class StepOutcome(StrEnum):
    """What one agent execution produced, recorded in the workflow trace."""

    PLANNED = "planned"
    APPROVED = "approved"
    REJECTED = "rejected"
    INVALID_OUTPUT = "invalid_output"
