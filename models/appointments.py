from datetime import date, datetime, time
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    DATE,
    TIME,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base
from schemas.appointments import AppointmentStatus

if TYPE_CHECKING:
    from models.admissions import Admission
    from models.doctors import Doctor
    from models.patients import Patient
    from models.payments import Payment
    from models.users import User

allowed_statuses = ", ".join([f"'{status.value}'" for status in AppointmentStatus])

class Appointment(Base):

    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True, nullable=False)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False)
    fees: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    
    appointment_date: Mapped[date] = mapped_column(DATE, nullable=False, index=True)
    appointment_time: Mapped[time] = mapped_column(TIME, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    status: Mapped[AppointmentStatus] = mapped_column(
        Enum(AppointmentStatus, native_enum=False, length=50), 
        nullable=False, 
        default=AppointmentStatus.PENDING
    )
    
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    
    patient: Mapped["Patient"] = relationship(
        back_populates="appointments"
    )
    doctor: Mapped["Doctor"] = relationship(
        back_populates="appointments"
    )
    user: Mapped["User"] = relationship(
        back_populates="appointments"
    )
    payments: Mapped[list["Payment"]] = relationship(
            back_populates="appointment"
        )
    admissions: Mapped[list["Admission"]] = relationship(
        "Admission",
        back_populates="appointment"
    )

    __table_args__ = (
        CheckConstraint(f"status IN ({allowed_statuses})", name="check_appointment_status"),
        Index(
            "uq_appointment_doctor_slot",
            "doctor_id", "appointment_date", "appointment_time",
            unique=True,
            postgresql_where=text("status IN ('PENDING', 'CONFIRM')"),
        ),
    )