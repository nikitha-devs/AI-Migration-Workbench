from app.core.config import Settings, settings
def test_settings_instance():
    assert isinstance(settings, Settings)
def test_database_url_is_none():
    assert settings.database_url is None 