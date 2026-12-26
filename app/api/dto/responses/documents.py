from pydantic import BaseModel

from app.common.enums import ContentType


class DocumentResponse(BaseModel):
    id: str
    title: str
    source: str
    content_type: ContentType
