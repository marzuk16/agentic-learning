from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import DbDep, SettingsDep
from app.api.schemas import HealthResponse

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse)
def liveness(settings: SettingsDep) -> HealthResponse:
    """The process is up. Does not touch any dependency."""
    return HealthResponse(status="ok", app=settings.app_name)


@router.get("/ready", response_model=HealthResponse)
def readiness(settings: SettingsDep, db: DbDep) -> HealthResponse:
    """The database is reachable."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(status_code=503, detail="Database is not reachable.") from error
    return HealthResponse(status="ok", app=settings.app_name)
