
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base

if TYPE_CHECKING:
    from models.admissions import Admission
    from models.bill_items import BillItem
    


class Wards(Base):
    __tablename__ = "wards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ward_name: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    ward_type: Mapped[str] = mapped_column(String(50), nullable=False)
    daily_charge: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    total_beds: Mapped[int] = mapped_column(Integer, nullable=False)
    available_beds: Mapped[int | None] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean,nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    
    bill_items: Mapped[list["BillItem"]] = relationship(
        "BillItem",
        back_populates="ward"
    )
    admissions: Mapped[list["Admission"]] = relationship(
        "Admission",
        back_populates="ward"
    )

    __table_args__ = (
        CheckConstraint(
            "ward_type IN ('general', 'icu', 'private')",
            name="check_wards_type"
        ),
        CheckConstraint(
            "total_beds > 0",
            name="check_wards_total_beds"
        ),
        CheckConstraint(
            "available_beds >= 0 AND available_beds <= total_beds",
            name="check_wards_available_beds"
        ),
        CheckConstraint(
            "daily_charge > 0",
            name="check_wards_daily_charge"
        ),
    )
