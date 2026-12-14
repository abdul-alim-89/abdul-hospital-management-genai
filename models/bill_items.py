
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base

if TYPE_CHECKING:
    from models.bills import Bill
    from models.services import Services
    from models.wards import Wards


class BillItem(Base):
    __tablename__ = "bill_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    bill_id: Mapped[int] = mapped_column(ForeignKey("bills.id"), nullable=False)
    ward_id: Mapped[int | None] = mapped_column(ForeignKey("wards.id"), nullable=True)
    service_id: Mapped[int | None] = mapped_column(ForeignKey("services.id"), nullable=True)
    qunatity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now()
    )
    bill: Mapped["Bill"] = relationship("Bill",
        back_populates="bill_items",
        foreign_keys=[bill_id]
    )
    ward: Mapped["Wards | None"] = relationship("Wards",
        back_populates="bill_items"
    )
    service: Mapped["Services | None"] = relationship("Services",
    back_populates="bill_items"
    )

    __table_args__ = (
        CheckConstraint(
            "unit_price > 0",
            name="check_bill_items_unit_price"
        ),
        CheckConstraint(
            "qunatity > 0",
            name="check_bill_items_quantity"
        ),
    )
