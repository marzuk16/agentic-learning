from pydantic import BaseModel, Field

from app.common.constants.limits import MIN_TEXT_LENGTH


class ChatRequest(BaseModel):
    question: str = Field(min_length=MIN_TEXT_LENGTH)
