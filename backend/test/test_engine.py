import pytest

from app.core.config import settings
from app.db.engine import create_database_engine
from pydantic import SecretStr
from sqlalchemy.engine import Engine


def test_engine_requires_database_url(monkeypatch):
    monkeypatch.setattr(settings, "database_url", None)

    with pytest.raises(
        RuntimeError,
        match="DATABASE_URL is not configured",
    ):
        create_database_engine()
def test_engine_created_with_database_url(monkeypatch):
    monkeypatch.setattr(
        settings,
        "database_url",
        SecretStr(
            "postgresql+pg8000://test_user:test_password@localhost:5432/test_db"
        ),
    )

    engine = create_database_engine()

    try:
        assert isinstance(engine, Engine)
        assert engine.dialect.name == "postgresql"
        assert engine.url.drivername == "postgresql+pg8000"
    finally:
        engine.dispose()        