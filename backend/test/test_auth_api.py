from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.db.session import SessionLocal
from app.main import app
from app.models.user import User


client = TestClient(app)


def test_register_login_and_access_protected_api():
    # Bypass the legacy-test override so this test exercises real JWT auth.
    app.dependency_overrides.pop(get_current_user, None)
    email = f"auth-{uuid4().hex}@example.com"
    password = "test-password-123"
    user_id = None

    try:
        register_response = client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password},
        )
        assert register_response.status_code == 201

        registration = register_response.json()
        user_id = registration["user"]["user_id"]
        assert registration["user"]["email"] == email
        assert "hashed_password" not in registration["user"]
        assert registration["token_type"] == "bearer"

        token = registration["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        me_response = client.get("/api/v1/auth/me", headers=headers)
        assert me_response.status_code == 200
        assert me_response.json()["email"] == email
        assert me_response.json()["user_id"] == user_id

        protected_response = client.get(
            "/api/v1/reconciliation-runs/-1/files",
            headers=headers,
        )
        # 404 confirms the request passed authentication and reached the route.
        assert protected_response.status_code == 404

        login_response = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert login_response.status_code == 200
        assert login_response.json()["access_token"]

        bad_login = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "incorrect-password"},
        )
        assert bad_login.status_code == 401

    finally:
        if user_id is not None:
            db = SessionLocal()
            try:
                user = db.get(User, user_id)
                if user is not None:
                    db.delete(user)
                    db.commit()
            finally:
                db.close()


def test_protected_api_rejects_missing_or_invalid_bearer_token():
    app.dependency_overrides.pop(get_current_user, None)

    missing = client.get("/api/v1/reconciliation-runs/-1/files")
    invalid = client.get(
        "/api/v1/reconciliation-runs/-1/files",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401
