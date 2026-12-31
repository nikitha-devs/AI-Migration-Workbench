from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.reconciliation_run import ReconciliationRun
from app.models.reconciliation_result import ReconciliationResult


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


def test_same_journal_id_can_have_different_document_references():
    db = SessionLocal()

    try:
        run = ReconciliationRun(status="CREATED")
        db.add(run)
        db.flush()

        run_id = run.run_id

        results = [
            ReconciliationResult(
                run_id=run_id,
                journal_entry_id="OLD-TEST-101",
                document_reference="INV-TEST-001",
                status="PASS",
            ),
            ReconciliationResult(
                run_id=run_id,
                journal_entry_id="OLD-TEST-101",
                document_reference="INV-TEST-002",
                status="PASS",
            ),
        ]

        db.add_all(results)
        db.flush()

        saved_results = db.scalars(
            select(ReconciliationResult).where(
                ReconciliationResult.run_id == run_id
            )
        ).all()

        assert len(saved_results) == 2

        assert {
            result.document_reference
            for result in saved_results
        } == {
            "INV-TEST-001",
            "INV-TEST-002",
        }

        assert all(
            result.journal_entry_id == "OLD-TEST-101"
            for result in saved_results
        )

    finally:
        db.rollback()
        db.close()