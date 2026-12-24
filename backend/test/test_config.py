
from app.core.config import Settings, settings


def test_settings_instance():
    assert isinstance(settings, Settings)


def test_database_url_defaults_to_none(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    test_settings = Settings(_env_file=None)

    assert test_settings.database_url is None
