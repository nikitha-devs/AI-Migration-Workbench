
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ColumnMapping(Base):
    __tablename__ = "column_mappings"

    __table_args__ = (
        UniqueConstraint(
            "file_id",
            "canonical_field",
            name="uq_column_mappings_file_field",
        ),
        UniqueConstraint(
            "file_id",
            "csv_column_name",
            name="uq_column_mappings_file_csv_column",
        ),
    )

    mapping_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
    )

    file_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("uploaded_files.file_id", ondelete="CASCADE"),
        nullable=False,
    )

    canonical_field: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    csv_column_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    date_format: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    is_confirmed: Mapped[bool] = mapped_column(
        nullable=False,
        default=False,
        server_default="false",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
