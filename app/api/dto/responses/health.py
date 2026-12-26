from pydantic import BaseModel

from app.common.enums import HealthStatus


class HealthResponse(BaseModel):
    status: HealthStatus
    app: str
