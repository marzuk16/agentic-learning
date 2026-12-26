"""Create the database schema. Run from the repository root:

uv run python -m scripts.create_tables
"""

from sqlalchemy import text

from app.core.config import get_settings
from app.infrastructure.database.models import Base
from app.infrastructure.database.session import build_engine


def create_tables() -> None:
    engine = build_engine(get_settings())

    # pgvector's Vector column type requires the extension to exist first.
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    create_tables()
    print("Tables created successfully.")
