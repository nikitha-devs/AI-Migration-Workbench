import pytest

from app.api.dependencies import get_current_user
from app.main import app


@pytest.fixture(autouse=True)
def override_authentication_for_existing_workflow_tests():
    """Keep legacy workflow tests focused; auth behavior has dedicated tests."""
    app.dependency_overrides[get_current_user] = lambda: None
    yield
    app.dependency_overrides.pop(get_current_user, None)
