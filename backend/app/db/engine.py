from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from app.core.config import settings


def create_database_engine() -> Engine:
    if settings.database_url is None:
        raise RuntimeError("DATABASE_URL is not configured")

    return create_engine(
        settings.database_url.get_secret_value(),
        pool_pre_ping=True,
    )