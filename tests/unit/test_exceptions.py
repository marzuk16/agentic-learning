"""Every application error must declare how it is reported to API callers."""

from http import HTTPStatus

import pytest

from app.common import exceptions
from app.common.enums import CustomStatus, ErrorCode
from app.common.exceptions import AppError

FIRST_ERROR_STATUS = HTTPStatus.BAD_REQUEST
LAST_ERROR_STATUS = 599


def app_errors() -> list[type[AppError]]:
    return [getattr(exceptions, name) for name in exceptions.__all__]


@pytest.mark.parametrize("error_type", app_errors())
def test_error_declares_a_code(error_type: type[AppError]) -> None:
    assert isinstance(error_type.code, ErrorCode)


@pytest.mark.parametrize("code", list(ErrorCode))
def test_error_code_carries_an_error_status(code: ErrorCode) -> None:
    assert FIRST_ERROR_STATUS <= code.status <= LAST_ERROR_STATUS
    assert code.value == code.name


def test_no_two_error_codes_share_a_status() -> None:
    statuses = [code.status for code in ErrorCode]

    assert len(statuses) == len(set(statuses))


def test_custom_statuses_do_not_reuse_a_standard_one() -> None:
    standard = {status.value for status in HTTPStatus}

    assert not standard & {status.value for status in CustomStatus}


def test_only_the_base_error_is_an_internal_error() -> None:
    internal = [e for e in app_errors() if e.code is ErrorCode.INTERNAL_ERROR]

    assert internal == [AppError]
