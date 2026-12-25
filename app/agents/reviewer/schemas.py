from pydantic import BaseModel, Field


class Review(BaseModel):
    approved: bool
    summary: str = Field(min_length=1)
    # Concrete problems to fix; expected to be empty when `approved` is true.
    issues: list[str] = Field(default_factory=list)
