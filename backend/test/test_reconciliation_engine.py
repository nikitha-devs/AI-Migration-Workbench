import csv
from pathlib import Path

from app.services.reconciliation_engine import reconcile_csv_files


SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample_data"

SOURCE_COLUMNS = [
    "journal_id", "voucher_ref", "posting_date", "ledger_code",
    "ledger_name", "memo", "debit", "credit", "currency",
]

TARGET_COLUMNS = [
    "entry_id", "document_no", "posting_date", "account_number",
    "account_title", "narrative", "debit_value", "credit_value",
    "currency",
]


def make_rows(file_type, reference, amount, posting_date="2026-12-01"):
    amount = str(amount)

    if file_type == "SOURCE":
        return [
            {
                "journal_id": "OLD-TEST",
                "voucher_ref": reference,
                "posting_date": posting_date,
                "ledger_code": "1100",
                "ledger_name": "Accounts Receivable",
                "memo": "Test invoice",
                "debit": amount,
                "credit": "0.00",
                "currency": "INR",
            },
            {
                "journal_id": "OLD-TEST",
                "voucher_ref": reference,
                "posting_date": posting_date,
                "ledger_code": "4000",
                "ledger_name": "Sales Revenue",
                "memo": "Test invoice",
                "debit": "0.00",
                "credit": amount,
                "currency": "INR",
            },
        ]

    return [
        {
            "entry_id": "NEW-TEST",
            "document_no": reference,
            "posting_date": posting_date,
            "account_number": "1110",
            "account_title": "Trade Receivables",
            "narrative": "Test invoice",
            "debit_value": amount,
            "credit_value": "0.00",
            "currency": "INR",
        },
        {
            "entry_id": "NEW-TEST",
            "document_no": reference,
            "posting_date": posting_date,
            "account_number": "4010",
            "account_title": "Sales Revenue",
            "narrative": "Test invoice",
            "debit_value": "0.00",
            "credit_value": amount,
            "currency": "INR",
        },
    ]


def run_test_reconciliation(tmp_path, source_rows, target_rows):
    source_path = tmp_path / "source.csv"
    target_path = tmp_path / "target.csv"

    with source_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=SOURCE_COLUMNS)
        writer.writeheader()
        writer.writerows(source_rows)

    with target_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=TARGET_COLUMNS)
        writer.writeheader()
        writer.writerows(target_rows)

    return reconcile_csv_files(source_path, target_path)


def test_clean_csv_files_match():
    results = reconcile_csv_files(
        SAMPLE_DIR / "source_clean.csv",
        SAMPLE_DIR / "target_clean.csv",
    )

    assert len(results) == 2
    assert all(result["status"] == "PASS" for result in results)


def test_amount_mismatch_returns_fail(tmp_path):
    source = make_rows("SOURCE", "INV-TEST", "100.00")
    target = make_rows("TARGET", "INV-TEST", "90.00")

    results = run_test_reconciliation(tmp_path, source, target)

    assert results[0]["status"] == "FAIL"
    assert results[0]["debit_difference"] == 10


def test_missing_target_entry_is_detected(tmp_path):
    source = make_rows("SOURCE", "INV-TEST", "100.00")

    results = run_test_reconciliation(tmp_path, source, [])

    assert results[0]["status"] == "MISSING_IN_TARGET"


def test_missing_source_entry_is_detected(tmp_path):
    target = make_rows("TARGET", "INV-TEST", "100.00")

    results = run_test_reconciliation(tmp_path, [], target)

    assert results[0]["status"] == "MISSING_IN_SOURCE"


def test_date_mismatch_returns_needs_review(tmp_path):
    source = make_rows(
        "SOURCE", "INV-TEST", "100.00", "2026-12-01"
    )
    target = make_rows(
        "TARGET", "INV-TEST", "100.00", "2026-12-02"
    )

    results = run_test_reconciliation(tmp_path, source, target)

    assert results[0]["status"] == "NEEDS_REVIEW"


def test_duplicate_transaction_lines_return_needs_review(tmp_path):
    source = make_rows("SOURCE", "INV-TEST", "100.00")

    # Duplicate both lines. The source totals remain balanced.
    source.extend([
        dict(source[0]),
        dict(source[1]),
    ])

    # The target has matching totals, but no duplicates.
    target = make_rows("TARGET", "INV-TEST", "200.00")

    results = run_test_reconciliation(tmp_path, source, target)

    assert results[0]["status"] == "NEEDS_REVIEW"

    duplicate_lines = results[0]["details"]["source_duplicate_lines"]

    assert len(duplicate_lines) == 2
    assert duplicate_lines[0] == {
        "row": 4,
        "duplicate_of_row": 2,
    }
    assert duplicate_lines[1] == {
        "row": 5,
        "duplicate_of_row": 3,
    }