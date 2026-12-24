
from fastapi import APIRouter, Depends, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.reconciliation_run import ReconciliationRun
from app.schemas.reconciliation_run import ReconciliationRunResponse


router = APIRouter(
    prefix="/reconciliation-runs",
    tags=["Reconciliation Runs"],
)


@router.post(
    "",
    response_model=ReconciliationRunResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_reconciliation_run(
    db: Session = Depends(get_db),
):
    run = ReconciliationRun(status="CREATED")

    try:
        db.add(run)
        db.commit()
        db.refresh(run)

    except SQLAlchemyError:
        db.rollback()
        raise

    return run
