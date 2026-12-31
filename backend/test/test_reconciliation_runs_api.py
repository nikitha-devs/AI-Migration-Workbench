
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.session import SessionLocal
from app.main import app
from app.models.reconciliation_run import ReconciliationRun
from app.models.uploaded_file import UploadedFile


client = TestClient(app)


def create_test_run():
    response = client.post("/api/v1/reconciliation-runs")

    assert response.status_code == 201

    return response.json()["run_id"]


def delete_test_run(run_id):
    db = SessionLocal()

    try:
        uploaded_files = db.scalars(
            select(UploadedFile).where(
                UploadedFile.run_id == run_id
            )
        ).all()

        # Remove physical files created by upload tests.
        for uploaded_file in uploaded_files:
            Path(uploaded_file.stored_path).unlink(missing_ok=True)

        run = db.get(ReconciliationRun, run_id)

        if run is not None:
            db.delete(run)
            db.commit()

    finally:
        db.close()


def upload_file(run_id, filename="source.csv", content=b"header\nvalue\n",
                file_type="SOURCE"):
    return client.post(
        f"/api/v1/reconciliation-runs/{run_id}/files",
        data={"file_type": file_type},
        files={
            "file": (filename, content, "text/csv")
        },
    )


def test_create_reconciliation_run():
    run_id = create_test_run()

    try:
        db = SessionLocal()

        try:
            saved_run = db.get(ReconciliationRun, run_id)

            assert saved_run is not None
            assert saved_run.status == "CREATED"

        finally:
            db.close()

    finally:
        delete_test_run(run_id)


def test_unknown_run_returns_404_for_api_endpoints():
    run_id = -1

    responses = [
        client.get(f"/api/v1/reconciliation-runs/{run_id}/files"),

        client.post(
            f"/api/v1/reconciliation-runs/{run_id}/files",
            data={"file_type": "SOURCE"},
            files={
                "file": ("source.csv", b"header\nvalue\n", "text/csv")
            },
        ),

        client.post(
            f"/api/v1/reconciliation-runs/{run_id}/validate"
        ),

        client.get(
            f"/api/v1/reconciliation-runs/{run_id}/validation-results"
        ),

        client.get(
            f"/api/v1/reconciliation-runs/{run_id}/validation"
        ),

        client.post(
            f"/api/v1/reconciliation-runs/{run_id}/reconcile"
        ),

        client.get(
            f"/api/v1/reconciliation-runs/{run_id}/results"
        ),
    ]

    assert all(response.status_code == 404 for response in responses)


def test_validation_and_reconciliation_require_both_files():
    run_id = create_test_run()

    try:
        validate_response = client.post(
            f"/api/v1/reconciliation-runs/{run_id}/validate"
        )

        assert validate_response.status_code == 400
        assert "Both SOURCE and TARGET files are required" in (
            validate_response.json()["detail"]
        )

        report_response = client.get(
            f"/api/v1/reconciliation-runs/{run_id}/validation"
        )

        assert report_response.status_code == 400
        assert "Missing files" in report_response.json()["detail"]

        reconcile_response = client.post(
            f"/api/v1/reconciliation-runs/{run_id}/reconcile"
        )

        assert reconcile_response.status_code == 400
        assert "Both SOURCE and TARGET files are required" in (
            reconcile_response.json()["detail"]
        )

    finally:
        delete_test_run(run_id)


def test_upload_rejects_non_csv_file():
    run_id = create_test_run()

    try:
        response = client.post(
            f"/api/v1/reconciliation-runs/{run_id}/files",
            data={"file_type": "SOURCE"},
            files={
                "file": ("source.txt", b"some text", "text/plain")
            },
        )

        assert response.status_code == 400
        assert response.json()["detail"] == "Only CSV files are allowed."

    finally:
        delete_test_run(run_id)


def test_upload_rejects_empty_csv_file():
    run_id = create_test_run()

    try:
        response = upload_file(
            run_id,
            content=b"",
        )

        assert response.status_code == 400
        assert response.json()["detail"] == "Uploaded CSV file is empty."

    finally:
        delete_test_run(run_id)


def test_duplicate_file_upload_returns_409():
    run_id = create_test_run()

    try:
        first_response = upload_file(run_id)

        assert first_response.status_code == 201

        second_response = upload_file(
            run_id,
            filename="another_source.csv",
        )

        assert second_response.status_code == 409

    finally:
        delete_test_run(run_id)


def test_upload_rejects_files_larger_than_10_mb():
    run_id = create_test_run()

    try:
        oversized_content = b"a" * (10 * 1024 * 1024 + 1)

        response = upload_file(
            run_id,
            filename="oversized.csv",
            content=oversized_content,
        )

        assert response.status_code == 413
        assert response.json()["detail"] == "CSV file cannot exceed 10 MB."

    finally:
        delete_test_run(run_id)


def test_upload_rejects_invalid_file_type():
    run_id = create_test_run()

    try:
        response = upload_file(
            run_id,
            file_type="INVALID",
        )

        assert response.status_code == 422

    finally:
        delete_test_run(run_id)
def test_validation_and_reconciliation_reject_missing_target_file():
    run_id = create_test_run()

    try:
        upload_response = upload_file(run_id)
        assert upload_response.status_code == 201

        validate_response = client.post(
            f"/api/v1/reconciliation-runs/{run_id}/validate"
        )
        assert validate_response.status_code == 400
        assert "Missing: TARGET" in validate_response.json()["detail"]

        report_response = client.get(
            f"/api/v1/reconciliation-runs/{run_id}/validation"
        )
        assert report_response.status_code == 400
        assert "TARGET" in report_response.json()["detail"]

        reconcile_response = client.post(
            f"/api/v1/reconciliation-runs/{run_id}/reconcile"
        )
        assert reconcile_response.status_code == 400
        assert "Missing: TARGET" in reconcile_response.json()["detail"]

    finally:
        delete_test_run(run_id)
def test_reconciliation_rejects_invalid_source_csv():
    run_id = create_test_run()

    source_csv = (
        "journal_id,voucher_ref,posting_date,ledger_code,"
        "ledger_name,memo,debit,credit,currency\n"
        "OLD-NEG-001,INV-NEG-001,2026-01-01,1000,"
        "Cash,Negative amount,-10,0,INR\n"
    )

    target_csv = (
        "entry_id,document_no,posting_date,account_number,"
        "account_title,narrative,debit_value,credit_value,currency\n"
        "NEW-NEG-001,INV-NEG-001,2026-01-01,1000,"
        "Cash,Valid transaction,100,100,INR\n"
    )

    try:
        source_response = upload_file(
            run_id,
            filename="source.csv",
            content=source_csv.encode("utf-8"),
            file_type="SOURCE",
        )
        assert source_response.status_code == 201

        target_response = upload_file(
            run_id,
            filename="target.csv",
            content=target_csv.encode("utf-8"),
            file_type="TARGET",
        )
        assert target_response.status_code == 201

        response = client.post(
            f"/api/v1/reconciliation-runs/{run_id}/reconcile"
        )

        assert response.status_code == 422

        detail = response.json()["detail"]

        assert detail["message"] == "SOURCE CSV validation failed."

        error_codes = {
            issue["code"]
            for issue in detail["validation_report"]["errors"]
        }

        assert "NEGATIVE_AMOUNT" in error_codes

    finally:
        delete_test_run(run_id)
def test_validation_saves_and_returns_invalid_csv_findings():
    run_id = create_test_run()

    source_csv = (
        "journal_id,voucher_ref,posting_date,ledger_code,"
        "ledger_name,memo,debit,credit,currency\n"
        "OLD-NEG-001,INV-NEG-001,2026-01-01,1000,"
        "Cash,Negative amount,-10,0,INR\n"
    )

    target_csv = (
        "entry_id,document_no,posting_date,account_number,"
        "account_title,narrative,debit_value,credit_value,currency\n"
        "NEW-001,INV-NEG-001,2026-01-01,1000,Cash,Debit,100,0,INR\n"
        "NEW-001,INV-NEG-001,2026-01-01,2000,Revenue,Credit,0,100,INR\n"
    )

    try:
        assert upload_file(
            run_id,
            content=source_csv.encode("utf-8"),
            file_type="SOURCE",
        ).status_code == 201

        assert upload_file(
            run_id,
            filename="target.csv",
            content=target_csv.encode("utf-8"),
            file_type="TARGET",
        ).status_code == 201

        response = client.post(
            f"/api/v1/reconciliation-runs/{run_id}/validate"
        )

        assert response.status_code == 200
        assert response.json()["ready_for_reconciliation"] is False

        findings_response = client.get(
            f"/api/v1/reconciliation-runs/{run_id}/validation-results"
        )

        assert findings_response.status_code == 200

        findings = findings_response.json()

        assert findings["total_findings"] >= 1
        assert findings["error_count"] >= 1

        assert any(
            finding["issue_code"] == "NEGATIVE_AMOUNT"
            for finding in findings["findings"]
        )

    finally:
        delete_test_run(run_id)