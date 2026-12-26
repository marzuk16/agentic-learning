from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import DbDep, SettingsDep
from app.api.dto.responses import HealthResponse
from app.common.constants import Routes, Tags
from app.common.enums import HealthStatus
from app.common.exceptions import DatabaseUnavailableError
from app.common.responses import ApiResponse, ok

router = APIRouter(tags=[Tags.HEALTH])

_PING_QUERY = text("SELECT 1")


@router.get(Routes.HEALTH)
def liveness(settings: SettingsDep) -> ApiResponse[HealthResponse]:
    """The process is up. Does not touch any dependency."""
    return ok(HealthResponse(status=HealthStatus.OK, app=settings.app_name))


@router.get(Routes.HEALTH_READY)
def readiness(settings: SettingsDep, db: DbDep) -> ApiResponse[HealthResponse]:
    """The database is reachable."""
    try:
        db.execute(_PING_QUERY)
    except SQLAlchemyError as error:
        raise DatabaseUnavailableError from error
    return ok(HealthResponse(status=HealthStatus.OK, app=settings.app_name))
