from pydantic import BaseModel, Field


class PlanStep(BaseModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)


class Plan(BaseModel):
    goal: str = Field(min_length=1)
    steps: list[PlanStep] = Field(min_length=1)
