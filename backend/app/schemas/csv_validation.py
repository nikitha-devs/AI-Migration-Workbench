from datetime import datetime

from pydantic import BaseModel, Field


class ValidationIssue(BaseModel):
    row: int | None = None
    code: str
    message: str


class CSVValidationResult(BaseModel):
    file_type: str
    is_valid: bool
    total_rows: int
    error_count: int
    warning_count: int
    errors: list[ValidationIssue] = Field(default_factory=list)
    warnings: list[ValidationIssue] = Field(default_factory=list)


class RunValidationResponse(BaseModel):
    run_id: int
    ready_for_reconciliation: bool
    source: CSVValidationResult
    target: CSVValidationResult


class ValidationFindingResponse(BaseModel):
    validation_result_id: int
    file_id: int
    file_type: str
    original_filename: str
    line_number: int | None
    journal_entry_id: str | None
    status: str
    issue_code: str
    message: str
    details: dict | None
    created_at: datetime


class RunValidationFindingsResponse(BaseModel):
    run_id: int
    total_findings: int
    error_count: int
    warning_count: int
    findings: list[ValidationFindingResponse] = Field(
        default_factory=list
    )