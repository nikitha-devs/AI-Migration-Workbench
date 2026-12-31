import csv
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.account_mapping import AccountMapping
from app.models.reconciliation_result import ReconciliationResult
from app.models.reconciliation_run import ReconciliationRun
from app.models.uploaded_file import UploadedFile
from app.schemas.account_mapping import (
    AccountMappingItem,
    AccountMappingUpdate,
    AccountMappingsResponse,
    AccountOption,
    AIAccountSuggestionsResponse,
)
from app.services.ai_account_mapper import (
    InvalidAISuggestionError,
    OllamaUnavailableError,
    generate_account_mapping_suggestions,
)
from app.services.csv_validator import FILE_CONFIGS


router = APIRouter(
    prefix="/reconciliation-runs",
    tags=["Account Mappings"],
)


def load_run_accounts(run_id: int, db: Session):
    if db.get(ReconciliationRun, run_id) is None:
        raise HTTPException(status_code=404, detail="Reconciliation run not found.")

    uploaded_files = db.scalars(
        select(UploadedFile).where(UploadedFile.run_id == run_id)
    ).all()
    files = {item.file_type: item for item in uploaded_files}
    missing = [kind for kind in ("SOURCE", "TARGET") if kind not in files]
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Both files are required. Missing: {', '.join(missing)}.",
        )

    def extract(file_type: str) -> dict[str, str | None]:
        path = Path(files[file_type].stored_path)
        if not path.is_file():
            raise HTTPException(
                status_code=500,
                detail=f"Stored {file_type} file is missing.",
            )

        config = FILE_CONFIGS[file_type]
        accounts: dict[str, str | None] = {}
        with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            if not reader.fieldnames:
                raise HTTPException(status_code=422, detail=f"{file_type} CSV has no header.")
            missing_columns = [column for column in config["columns"] if column not in reader.fieldnames]
            if missing_columns:
                raise HTTPException(status_code=422, detail=f"{file_type} CSV is missing required columns.")
            for row in reader:
                code = (row.get(config["account_code"]) or "").strip()
                name = (row.get(config["account_name"]) or "").strip()
                if code:
                    accounts.setdefault(code, name or None)
        return accounts

    return extract("SOURCE"), extract("TARGET")


def build_mapping_response(run_id, source_accounts, target_accounts, db):
    saved = db.scalars(
        select(AccountMapping).where(AccountMapping.run_id == run_id)
    ).all()
    saved_by_source = {item.source_account_code: item for item in saved}

    items = []
    mapped_count = 0
    for code, name in sorted(source_accounts.items()):
        record = saved_by_source.get(code)
        valid = (
            record is not None
            and record.status == "CONFIRMED"
            and record.target_account_code in target_accounts
        )
        if valid:
            mapped_count += 1
        items.append(
            AccountMappingItem(
                account_mapping_id=record.account_mapping_id if record else None,
                source_account_code=code,
                source_account_name=name,
                target_account_code=record.target_account_code if record else None,
                target_account_name=(
                    target_accounts.get(record.target_account_code)
                    if valid else None
                ),
                status="CONFIRMED" if valid else "NEEDS_REVIEW" if record else "UNMAPPED",
            )
        )

    total = len(source_accounts)
    unmapped = total - mapped_count
    return AccountMappingsResponse(
        run_id=run_id,
        source_accounts=items,
        target_accounts=[
            AccountOption(account_code=code, account_name=name)
            for code, name in sorted(target_accounts.items())
        ],
        mapped_count=mapped_count,
        unmapped_count=unmapped,
        all_mapped=total > 0 and unmapped == 0,
    )


@router.get("/{run_id}/account-mappings", response_model=AccountMappingsResponse)
def get_account_mappings(run_id: int, db: Session = Depends(get_db)):
    source, target = load_run_accounts(run_id, db)
    return build_mapping_response(run_id, source, target, db)


@router.post(
    "/{run_id}/account-mapping-suggestions",
    response_model=AIAccountSuggestionsResponse,
)
def suggest_account_mappings(run_id: int, db: Session = Depends(get_db)):
    """Generate suggestions only. This endpoint never inserts or updates mappings."""
    source, target = load_run_accounts(run_id, db)

    try:
        model, suggestions = generate_account_mapping_suggestions(source, target)
    except OllamaUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except InvalidAISuggestionError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return AIAccountSuggestionsResponse(
        run_id=run_id,
        model=model,
        suggestions=suggestions,
    )


@router.put("/{run_id}/account-mappings", response_model=AccountMappingsResponse)
def save_account_mapping(
    run_id: int,
    payload: AccountMappingUpdate,
    db: Session = Depends(get_db),
):
    source, target = load_run_accounts(run_id, db)

    # Keep completed reconciliation records immutable.
    existing_result = db.scalar(
        select(ReconciliationResult.reconciliation_result_id)
        .where(ReconciliationResult.run_id == run_id)
        .limit(1)
    )
    if existing_result is not None:
        raise HTTPException(
            status_code=409,
            detail="Mappings cannot be changed after reconciliation. Create a new run.",
        )

    source_code = payload.source_account_code
    target_code = payload.target_account_code
    if source_code not in source:
        raise HTTPException(
            status_code=404,
            detail="Source account does not exist in the uploaded SOURCE file.",
        )
    if target_code not in target:
        raise HTTPException(
            status_code=422,
            detail="Target account does not exist in the uploaded TARGET file.",
        )

    record = db.scalar(
        select(AccountMapping).where(
            AccountMapping.run_id == run_id,
            AccountMapping.source_account_code == source_code,
        )
    )

    if record is None:
        record = AccountMapping(
            run_id=run_id,
            source_account_code=source_code,
            source_account_name=source[source_code],
            target_account_code=target_code,
            target_account_name=target[target_code],
            status="CONFIRMED",
        )
        db.add(record)
    else:
        record.source_account_name = source[source_code]
        record.target_account_code = target_code
        record.target_account_name = target[target_code]
        record.status = "CONFIRMED"

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Account mapping already exists.") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not save account mapping.") from exc

    return build_mapping_response(run_id, source, target, db)
