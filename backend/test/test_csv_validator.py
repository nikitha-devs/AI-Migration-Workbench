from pathlib import Path

import pytest

from app.services.csv_validator import validate_csv


SAMPLE_DIR = Path(__file__).resolve().parents[2] / "sample_data"


def test_source_clean_csv_is_valid():
    result = validate_csv(SAMPLE_DIR / "source_clean.csv", "SOURCE")

    assert result["is_valid"] is True
    assert result["total_rows"] == 4
    assert result["error_count"] == 0
    assert result["warning_count"] == 0


def test_target_clean_csv_is_valid():
    result = validate_csv(SAMPLE_DIR / "target_clean.csv", "TARGET")

    assert result["is_valid"] is True
    assert result["total_rows"] == 4
    assert result["error_count"] == 0
    assert result["warning_count"] == 0


def test_source_edge_cases_are_detected():
    result = validate_csv(
        SAMPLE_DIR / "source_edge_cases.csv", "SOURCE"
    )

    error_codes = {error["code"] for error in result["errors"]}
    warning_codes = {warning["code"] for warning in result["warnings"]}

    assert result["is_valid"] is False
    assert "INVALID_DATE" in error_codes
    assert "NEGATIVE_AMOUNT" in error_codes
    assert "MISSING_VALUE" in error_codes
    assert "UNBALANCED_JOURNAL" in error_codes
    assert "DUPLICATE_LINE" in warning_codes


def test_target_edge_cases_are_valid_individually():
    result = validate_csv(
        SAMPLE_DIR / "target_edge_cases.csv", "TARGET"
    )

    assert result["is_valid"] is True
    assert result["error_count"] == 0


def test_invalid_file_type_raises_error():
    with pytest.raises(ValueError, match="file_type must be SOURCE or TARGET"):
        validate_csv(SAMPLE_DIR / "source_clean.csv", "UNKNOWN")


def test_missing_columns_are_reported(tmp_path):
    csv_file = tmp_path / "invalid.csv"
    csv_file.write_text(
        "journal_id,posting_date\n"
        "OLD-101,2026-12-01\n",
        encoding="utf-8",
    )

    result = validate_csv(csv_file, "SOURCE")

    assert result["is_valid"] is False
    assert "MISSING_COLUMNS" in {
        error["code"] for error in result["errors"]
    }