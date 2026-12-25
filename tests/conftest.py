"""Global test setup.

Runs before any test module is imported, so the unit tests never read the
developer's real `.env` and never need real credentials.
"""

import os

from app.core.config import Settings, get_settings

Settings.model_config["env_file"] = None
os.environ["DATABASE_URL"] = "postgresql+psycopg://test:test@localhost:5432/test"
get_settings.cache_clear()
