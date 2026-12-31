from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.session import SessionLocal
from app.main import app
from app.models.account_mapping import AccountMapping
from app.models.reconciliation_run import ReconciliationRun
from app.models.uploaded_file import UploadedFile


client = TestClient(app)

SOURCE_CSV = (
    "journal_id,voucher_ref,posting_date,ledger_code,ledger_name,memo,debit,credit,currency\n"
    "OLD-API-001,INV-API-001,2026-12-30,1100,Accounts Receivable,Invoice,100.00,0.00,INR\n"
    "OLD-API-001,INV-API-001,2026-12-30,4000,Sales Revenue,Invoice,0.00,100.00,INR\n"
).encode("utf-8")

TARGET_CSV = (
    "entry_id,document_no,posting_date,account_number,account_title,narrative,debit_value,credit_value,currency\n"
    "NEW-API-001,INV-API-001,2026-12-30,1110,Trade Receivables,Invoice,100.00,0.00,INR\n"
    "NEW-API-001,INV-API-001,2026-12-30,4010,Sales Revenue,Invoice,0.00,100.00,INR\n"
).encode("utf-8")


def create_uploaded_run():
    response = client.post("/api/v1/reconciliation-runs")
    assert response.status_code == 201, response.text
    run_id = response.json()["run_id"]

    for file_type, filename, content in (
        ("SOURCE", "source.csv", SOURCE_CSV),
        ("TARGET", "target.csv", TARGET_CSV),
    ):
        upload_response = client.post(
            f"/api/v1/reconciliation-runs/{run_id}/files",
            data={"file_type": file_type},
            files={"file": (filename, content, "text/csv")},
        )
        assert upload_response.status_code == 201, upload_response.text

    return run_id


def delete_test_run(run_id: int):
    db = SessionLocal()
    try:
        uploaded_files = db.scalars(
            select(UploadedFile).where(UploadedFile.run_id == run_id)
        ).all()
        for uploaded_file in uploaded_files:
            Path(uploaded_file.stored_path).unlink(missing_ok=True)

        run = db.get(ReconciliationRun, run_id)
        if run is not None:
            db.delete(run)
            db.commit()
    finally:
        db.close()


@pytest.fixture
def uploaded_run():
    run_id = create_uploaded_run()
    try:
        yield run_id
    finally:
        delete_test_run(run_id)


def save_mapping(run_id: int, source_code: str, target_code: str):
    return client.put(
        f"/api/v1/reconciliation-runs/{run_id}/account-mappings",
        json={
            "source_account_code": source_code,
            "target_account_code": target_code,
        },
    )


def test_get_account_mappings_discovers_source_and_target_accounts(uploaded_run):
    response = client.get(
        f"/api/v1/reconciliation-runs/{uploaded_run}/account-mappings"
    )

    assert response.status_code == 200, response.text
    data = response.json()
    assert {item["account_code"] for item in data["target_accounts"]} == {
        "1110", "4010"
    }
    assert {item["source_account_code"] for item in data["source_accounts"]} == {
        "1100", "4000"
    }
    assert data["mapped_count"] == 0
    assert data["unmapped_count"] == 2
    assert data["all_mapped"] is False


def test_save_account_mapping_persists_and_updates_summary(uploaded_run):
    first = save_mapping(uploaded_run, "1100", "1110")
    assert first.status_code == 200, first.text
    assert first.json()["mapped_count"] == 1

    second = save_mapping(uploaded_run, "4000", "4010")
    assert second.status_code == 200, second.text
    assert second.json()["mapped_count"] == 2
    assert second.json()["all_mapped"] is True

    db = SessionLocal()
    try:
        rows = db.scalars(
            select(AccountMapping).where(AccountMapping.run_id == uploaded_run)
        ).all()
        persisted = {row.source_account_code: row.target_account_code for row in rows}
        assert persisted == {"1100": "1110", "4000": "4010"}
        assert all(row.status == "CONFIRMED" for row in rows)
    finally:
        db.close()


def test_save_account_mapping_rejects_unknown_target_account(uploaded_run):
    response = save_mapping(uploaded_run, "1100", "9999")
    assert response.status_code == 422
    assert "does not exist" in response.json()["detail"]


def test_reconciliation_rejects_incomplete_account_mappings(uploaded_run):
    response = client.post(
        f"/api/v1/reconciliation-runs/{uploaded_run}/reconcile"
    )

    assert response.status_code == 400, response.text
    assert "Confirmed account mappings are missing" in response.json()["detail"]


def test_confirmed_account_mappings_are_used_by_reconciliation(uploaded_run):
    assert save_mapping(uploaded_run, "1100", "1110").status_code == 200
    assert save_mapping(uploaded_run, "4000", "4010").status_code == 200

    response = client.post(
        f"/api/v1/reconciliation-runs/{uploaded_run}/reconcile"
    )

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["total_documents"] == 1
    assert data["pass_count"] == 1
    assert data["fail_count"] == 0

    result = data["results"][0]
    assert result["status"] == "PASS"
    comparisons = result["details"]["account_comparisons"]
    assert {item["target_account_code"] for item in comparisons} == {
        "1110", "4010"
    }
    assert all(item["status"] == "PASS" for item in comparisons)

    saved_response = client.get(
        f"/api/v1/reconciliation-runs/{uploaded_run}/results"
    )
    assert saved_response.status_code == 200, saved_response.text
    saved_comparisons = saved_response.json()["results"][0]["details"]["account_comparisons"]
    assert len(saved_comparisons) == 2


def test_multiple_source_accounts_can_map_to_same_target(uploaded_run):
    first = save_mapping(uploaded_run, "1100", "1110")
    second = save_mapping(uploaded_run, "4000", "1110")

    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert second.json()["mapped_count"] == 2
    assert second.json()["all_mapped"] is True
