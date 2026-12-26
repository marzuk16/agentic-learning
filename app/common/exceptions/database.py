from http import HTTPStatus

from app.common.constants import messages
from app.common.enums import ErrorCode
from app.common.exceptions.base import AppError


class DatabaseUnavailableError(AppError):
    """The database could not be reached or dropped the connection.

    The message is fixed: the driver's own message can contain the connection URL.
    """

    code = ErrorCode.DATABASE_UNAVAILABLE
    status = HTTPStatus.SERVICE_UNAVAILABLE

    def __init__(self) -> None:
        super().__init__(messages.DATABASE_UNAVAILABLE)
