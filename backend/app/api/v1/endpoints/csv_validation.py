
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.reconciliation_run import ReconciliationRun
from app.models.uploaded_file import UploadedFile
from app.models.validation_result import ValidationResult
from app.schemas.csv_validation import (
    RunValidationFindingsResponse,
    RunValidationResponse,
    ValidationFindingResponse,
)
from app.services.csv_validator import validate_csv


router = APIRouter(
    prefix="/reconciliation-runs",
    tags=["CSV Validation"],
)


# 1. Validate SOURCE and TARGET files and save findings.
@router.post(
    "/{run_id}/validate",
    response_model=RunValidationResponse,
    status_code=status.HTTP_200_OK,
)
def validate_reconciliation_run(
    run_id: int,
    db: Session = Depends(get_db),
):
    run = db.get(ReconciliationRun, run_id)

    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation run not found.",
        )

    uploaded_files = db.scalars(
        select(UploadedFile).where(
            UploadedFile.run_id == run_id
        )
    ).all()

    files_by_type = {
        uploaded.file_type: uploaded
        for uploaded in uploaded_files
    }

    missing_types = [
        file_type
        for file_type in ("SOURCE", "TARGET")
        if file_type not in files_by_type
    ]

    if missing_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Both SOURCE and TARGET files are required. "
                f"Missing: {', '.join(missing_types)}."
            ),
        )

    reports = {}

    for file_type in ("SOURCE", "TARGET"):
        uploaded = files_by_type[file_type]
        file_path = Path(uploaded.stored_path)

        if not file_path.is_file():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Stored {file_type} file is missing.",
            )

        reports[file_type] = validate_csv(
            file_path,
            file_type,
        )

    validation_records = []

    for file_type in ("SOURCE", "TARGET"):
        uploaded = files_by_type[file_type]
        report = reports[file_type]

        for issue in report["errors"]:
            validation_records.append(
                ValidationResult(
                    file_id=uploaded.file_id,
                    line_number=issue["row"],
                    journal_entry_id=None,
                    status="FAIL",
                    issue_code=issue["code"],
                    message=issue["message"],
                    details={
                        "file_type": file_type,
                        "severity": "ERROR",
                    },
                )
            )

        for issue in report["warnings"]:
            validation_records.append(
                ValidationResult(
                    file_id=uploaded.file_id,
                    line_number=issue["row"],
                    journal_entry_id=None,
                    status="NEEDS_REVIEW",
                    issue_code=issue["code"],
                    message=issue["message"],
                    details={
                        "file_type": file_type,
                        "severity": "WARNING",
                    },
                )
            )

    try:
        file_ids = [
            files_by_type["SOURCE"].file_id,
            files_by_type["TARGET"].file_id,
        ]

        db.execute(
            delete(ValidationResult).where(
                ValidationResult.file_id.in_(file_ids)
            )
        )

        db.add_all(validation_records)
        db.commit()

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save validation results.",
        )

    ready = (
        reports["SOURCE"]["is_valid"]
        and reports["TARGET"]["is_valid"]
    )

    return RunValidationResponse(
        run_id=run_id,
        ready_for_reconciliation=ready,
        source=reports["SOURCE"],
        target=reports["TARGET"],
    )


# 2. Retrieve saved validation findings.
@router.get(
    "/{run_id}/validation-results",
    response_model=RunValidationFindingsResponse,
)
def get_run_validation_findings(
    run_id: int,
    db: Session = Depends(get_db),
):
    run = db.get(ReconciliationRun, run_id)

    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation run not found.",
        )

    statement = (
        select(ValidationResult, UploadedFile)
        .join(
            UploadedFile,
            ValidationResult.file_id == UploadedFile.file_id,
        )
        .where(UploadedFile.run_id == run_id)
        .order_by(
            UploadedFile.file_type,
            ValidationResult.line_number,
            ValidationResult.validation_result_id,
        )
    )

    rows = db.execute(statement).all()

    findings = []

    for result, uploaded_file in rows:
        findings.append(
            ValidationFindingResponse(
                validation_result_id=result.validation_result_id,
                file_id=result.file_id,
                file_type=uploaded_file.file_type,
                original_filename=uploaded_file.original_filename,
                line_number=result.line_number,
                journal_entry_id=result.journal_entry_id,
                status=result.status,
                issue_code=result.issue_code,
                message=result.message,
                details=result.details,
                created_at=result.created_at,
            )
        )

    error_count = sum(
        1 for finding in findings
        if finding.status == "FAIL"
    )

    warning_count = sum(
        1 for finding in findings
        if finding.status == "NEEDS_REVIEW"
    )

    return RunValidationFindingsResponse(
        run_id=run_id,
        total_findings=len(findings),
        error_count=error_count,
        warning_count=warning_count,
        findings=findings,
    )


# 3. Recalculate the validation summary without modifying saved findings.
@router.get(
    "/{run_id}/validation",
    response_model=RunValidationResponse,
)
def get_run_validation_report(
    run_id: int,
    db: Session = Depends(get_db),
):
    run = db.get(ReconciliationRun, run_id)

    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation run not found.",
        )

    uploaded_files = db.scalars(
        select(UploadedFile).where(
            UploadedFile.run_id == run_id
        )
    ).all()

    files_by_type = {
        uploaded.file_type: uploaded
        for uploaded in uploaded_files
    }

    missing_types = [
        file_type
        for file_type in ("SOURCE", "TARGET")
        if file_type not in files_by_type
    ]

    if missing_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Missing files: {', '.join(missing_types)}.",
        )

    reports = {}

    for file_type in ("SOURCE", "TARGET"):
        uploaded = files_by_type[file_type]
        file_path = Path(uploaded.stored_path)

        if not file_path.is_file():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Stored {file_type} file is missing.",
            )

        reports[file_type] = validate_csv(
            file_path,
            file_type,
        )

    ready = (
        reports["SOURCE"]["is_valid"]
        and reports["TARGET"]["is_valid"]
    )

    return RunValidationResponse(
        run_id=run_id,
        ready_for_reconciliation=ready,
        source=reports["SOURCE"],
        target=reports["TARGET"],
    )
