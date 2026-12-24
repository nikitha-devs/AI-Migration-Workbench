
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ReconciliationResult(Base):
    __tablename__ = "reconciliation_results"

    __table_args__ = (
        CheckConstraint(
            "status IN ('PASS', 'FAIL', 'NEEDS_REVIEW', "
            "'MISSING_IN_SOURCE', 'MISSING_IN_TARGET')",
            name="ck_reconciliation_results_status",
        ),
        UniqueConstraint(
            "run_id",
            "journal_entry_id",
            name="uq_reconciliation_results_run_entry",
        ),
    )

    reconciliation_result_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    run_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reconciliation_runs.run_id", ondelete="CASCADE"),
        nullable=False,
    )

    journal_entry_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    document_reference: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    source_total_debit: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2),
        nullable=True,
    )

    source_total_credit: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2),
        nullable=True,
    )

    target_total_debit: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2),
        nullable=True,
    )

    target_total_credit: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2),
        nullable=True,
    )

    debit_difference: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2),
        nullable=True,
    )

    credit_difference: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 2),
        nullable=True,
    )

    currency_code: Mapped[str | None] = mapped_column(
        String(3),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    details: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
