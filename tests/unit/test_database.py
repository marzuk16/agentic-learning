import pytest

from app.core.config import Settings
from app.infrastructure.database.session import build_engine


@pytest.mark.parametrize(
    "url",
    ["postgresql://u:p@localhost:5432/db", "postgresql+psycopg://u:p@localhost:5432/db"],
)
def test_engine_always_uses_the_installed_psycopg_driver(url: str) -> None:
    engine = build_engine(Settings(_env_file=None, database_url=url))

    assert engine.url.drivername == "postgresql+psycopg"
    assert engine.url.database == "db"
