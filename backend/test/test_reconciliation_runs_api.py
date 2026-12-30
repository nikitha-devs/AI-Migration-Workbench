
from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.models.reconciliation_run import ReconciliationRun


client = TestClient(app)


def test_create_reconciliation_run():
    response = client.post("/api/v1/reconciliation-runs")

    assert response.status_code == 201

    response_data = response.json()

    assert response_data["status"] == "CREATED"
    assert isinstance(response_data["run_id"], int)

    db = SessionLocal()
    saved_run = None

    try:
        saved_run = db.get(
            ReconciliationRun,
            response_data["run_id"],
        )

        assert saved_run is not None
        assert saved_run.status == "CREATED"

    finally:
        if saved_run is not None:
            db.delete(saved_run)
            db.commit()

        db.close()
