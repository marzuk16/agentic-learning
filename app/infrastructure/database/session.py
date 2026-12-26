"""SQLAlchemy engine / session construction and transaction handling.

Nothing is created at import time: `app.main` builds the engine during startup
and scripts build their own.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings

_BARE_POSTGRES_DRIVER = "postgresql"
_PSYCOPG3_DRIVER = "postgresql+psycopg"


def build_engine(settings: Settings) -> Engine:
    url = make_url(settings.database_url.get_secret_value())
    if url.drivername == _BARE_POSTGRES_DRIVER:
        # A bare "postgresql://" URL makes SQLAlchemy look for psycopg2.
        # This project installs psycopg 3, so select it explicitly.
        url = url.set(drivername=_PSYCOPG3_DRIVER)
    return create_engine(url, echo=settings.database_echo, pool_pre_ping=True)


def build_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@contextmanager
def transaction(session: Session) -> Iterator[Session]:
    """Commit on success, roll back on any error."""
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
