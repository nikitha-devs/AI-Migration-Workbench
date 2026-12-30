from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ReconciliationResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reconciliation_result_id: int
    run_id: int
    journal_entry_id: str
    document_reference: str | None
    source_total_debit: Decimal | None
    source_total_credit: Decimal | None
    target_total_debit: Decimal | None
    target_total_credit: Decimal | None
    debit_difference: Decimal | None
    credit_difference: Decimal | None
    currency_code: str | None
    status: str
    details: dict | None
    created_at: datetime


class ReconciliationExecutionResponse(BaseModel):
    run_id: int
    total_documents: int
    pass_count: int
    fail_count: int
    needs_review_count: int
    missing_in_source_count: int
    missing_in_target_count: int
    results: list[ReconciliationResultResponse] = Field(
        default_factory=list
    )