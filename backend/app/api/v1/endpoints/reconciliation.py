from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.account_mapping import AccountMapping
from app.models.reconciliation_run import ReconciliationRun
from app.models.uploaded_file import UploadedFile
from app.models.reconciliation_result import (
    ReconciliationResult as ReconciliationResultModel,
)
from app.schemas.reconciliation_result import (
    ReconciliationExecutionResponse,
)
from app.services.csv_validator import validate_csv
from app.services.reconciliation_engine import reconcile_csv_files


router = APIRouter(
    prefix="/reconciliation-runs",
    tags=["Reconciliation"],
)


@router.post(
    "/{run_id}/reconcile",
    response_model=ReconciliationExecutionResponse,
    status_code=status.HTTP_200_OK,
)
def execute_reconciliation(
    run_id: int,
    db: Session = Depends(get_db),
):
    run = db.get(ReconciliationRun, run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation run not found.",
        )

    existing_result = db.scalar(
        select(ReconciliationResultModel).where(
            ReconciliationResultModel.run_id == run_id
        )
    )
    if existing_result:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Reconciliation has already been executed for this run.",
        )

    uploaded_files = db.scalars(
        select(UploadedFile).where(UploadedFile.run_id == run_id)
    ).all()
    files_by_type = {uploaded.file_type: uploaded for uploaded in uploaded_files}

    missing_types = [
        file_type for file_type in ("SOURCE", "TARGET")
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

    file_paths = {}
    for file_type in ("SOURCE", "TARGET"):
        file_path = Path(files_by_type[file_type].stored_path)
        if not file_path.is_file():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Stored {file_type} file is missing.",
            )

        validation_report = validate_csv(file_path, file_type)
        if not validation_report["is_valid"]:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail={
                    "message": f"{file_type} CSV validation failed.",
                    "validation_report": validation_report,
                },
            )
        file_paths[file_type] = file_path

    # Account-level reconciliation requires a confirmed mapping for every
    # SOURCE account. Multiple SOURCE accounts may map to the same TARGET.
    saved_mappings = db.scalars(
        select(AccountMapping).where(AccountMapping.run_id == run_id)
    ).all()
    confirmed_mappings = {
        item.source_account_code: item.target_account_code
        for item in saved_mappings
        if item.status == "CONFIRMED" and item.target_account_code
    }

    try:
        comparison_results = reconcile_csv_files(
            file_paths["SOURCE"],
            file_paths["TARGET"],
            account_mappings=confirmed_mappings,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Account mapping is incomplete or invalid. "
                "Map every SOURCE account to an existing TARGET account "
                f"before reconciliation. Details: {exc}"
            ),
        )
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Could not read CSV files: {exc}",
        )

    database_results = [
        ReconciliationResultModel(run_id=run_id, **result)
        for result in comparison_results
    ]

    try:
        completed_time = datetime.now(timezone.utc)
        db.add_all(database_results)
        run.status = "COMPLETED"
        run.completed_at = completed_time
        run.updated_at = completed_time
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Reconciliation results already exist for this run.",
        )
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save reconciliation results.",
        )

    for result in database_results:
        db.refresh(result)

    result_statuses = [result["status"] for result in comparison_results]
    return ReconciliationExecutionResponse(
        run_id=run_id,
        total_documents=len(comparison_results),
        pass_count=result_statuses.count("PASS"),
        fail_count=result_statuses.count("FAIL"),
        needs_review_count=result_statuses.count("NEEDS_REVIEW"),
        missing_in_source_count=result_statuses.count("MISSING_IN_SOURCE"),
        missing_in_target_count=result_statuses.count("MISSING_IN_TARGET"),
        results=database_results,
    )


@router.get(
    "/{run_id}/results",
    response_model=ReconciliationExecutionResponse,
    status_code=status.HTTP_200_OK,
)
def get_reconciliation_results(
    run_id: int,
    db: Session = Depends(get_db),
):
    run = db.get(ReconciliationRun, run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation run not found.",
        )

    results = db.scalars(
        select(ReconciliationResultModel)
        .where(ReconciliationResultModel.run_id == run_id)
        .order_by(ReconciliationResultModel.journal_entry_id)
    ).all()

    result_statuses = [result.status for result in results]
    return ReconciliationExecutionResponse(
        run_id=run_id,
        total_documents=len(results),
        pass_count=result_statuses.count("PASS"),
        fail_count=result_statuses.count("FAIL"),
        needs_review_count=result_statuses.count("NEEDS_REVIEW"),
        missing_in_source_count=result_statuses.count("MISSING_IN_SOURCE"),
        missing_in_target_count=result_statuses.count("MISSING_IN_TARGET"),
        results=results,
    )
