"""Every application error must declare how it is reported to API callers."""

import pytest

from app.common import exceptions
from app.common.enums import ErrorCode
from app.common.exceptions import AppError


def app_errors() -> list[type[AppError]]:
    return [getattr(exceptions, name) for name in exceptions.__all__]


@pytest.mark.parametrize("error_type", app_errors())
def test_error_declares_a_code(error_type: type[AppError]) -> None:
    assert isinstance(error_type.code, ErrorCode)


@pytest.mark.parametrize("code", list(ErrorCode))
def test_error_code_carries_an_error_status(code: ErrorCode) -> None:
    assert code.status.is_client_error or code.status.is_server_error
    assert code.value == code.name


def test_only_the_base_error_is_an_internal_error() -> None:
    internal = [e for e in app_errors() if e.code is ErrorCode.INTERNAL_ERROR]

    assert internal == [AppError]
