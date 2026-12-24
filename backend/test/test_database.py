
from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.reconciliation_run import ReconciliationRun


def test_database_can_insert_and_read_reconciliation_run():
    db = SessionLocal()

    try:
        run = ReconciliationRun(status="CREATED")
        db.add(run)
        db.flush()

        run_id = run.run_id

        saved_run = db.execute(
            select(ReconciliationRun).where(
                ReconciliationRun.run_id == run_id
            )
        ).scalar_one()

        assert saved_run.run_id == run_id
        assert saved_run.status == "CREATED"

    finally:
        db.rollback()
        db.close()
