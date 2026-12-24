
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AccountMapping(Base):
    __tablename__ = "account_mappings"

    __table_args__ = (
        UniqueConstraint(
            "run_id",
            "source_account_code",
            name="uq_account_mappings_run_source",
        ),
        CheckConstraint(
            "status IN ('NEEDS_REVIEW', 'CONFIRMED')",
            name="ck_account_mappings_status",
        ),
    )

    account_mapping_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    run_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reconciliation_runs.run_id", ondelete="CASCADE"),
        nullable=False,
    )

    source_account_code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    source_account_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    target_account_code: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    target_account_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="NEEDS_REVIEW",
        server_default="NEEDS_REVIEW",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
