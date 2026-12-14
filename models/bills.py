
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base
from schemas.bills import BillStatus

if TYPE_CHECKING:
    from models.admissions import Admission
    from models.bill_items import BillItem
    from models.payments import Payment


class Bill(Base):
    __tablename__ = "bills"

    id: Mapped[int] = mapped_column(primary_key=True)
    admission_id: Mapped[int | None] = mapped_column(ForeignKey("admissions.id"), nullable=True)
    bill_number: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    sub_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    discount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    remaining_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    status: Mapped[BillStatus] = mapped_column(Enum(BillStatus), nullable=False, default=BillStatus.DRAFT)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )
    admission: Mapped["Admission | None"] = relationship("Admission",
        back_populates="bills"
    )
    bill_items: Mapped[list["BillItem"]] = relationship("BillItem",
        back_populates="bill",
        foreign_keys="BillItem.bill_id"
    )
    payments: Mapped[list["Payment"]] = relationship("Payment",
        back_populates="bill"
    )
