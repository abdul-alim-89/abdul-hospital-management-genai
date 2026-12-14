from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base

if TYPE_CHECKING:
    from models.appointments import Appointment
    from models.bills import Bill
    from models.doctors import Doctor
    from models.patients import Patient
    from models.wards import Wards


class Admission(Base):

    __tablename__ = "admissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id"), nullable=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), nullable=False)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False)
    ward_id: Mapped[int] = mapped_column(ForeignKey("wards.id"), nullable=False)
    admission_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    discharge_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="admitted")
    patient: Mapped["Patient"] = relationship(
            back_populates="admissions"
        )
    doctor: Mapped["Doctor"] = relationship(
        back_populates="admissions"
    )
    appointment: Mapped["Appointment"] = relationship(
    "Appointment",
    back_populates="admissions"
)
    bills: Mapped[list["Bill"]] = relationship(
    "Bill",
    back_populates="admission"
)
    ward: Mapped["Wards"] = relationship(
        "Wards",
        back_populates="admissions"
    )

    __table_args__ = (
    CheckConstraint(
        "status IN ('admitted', 'discharged')",
        name="check_admission_status"
    ),
)

