from datetime import datetime, time
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Time,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base

if TYPE_CHECKING:
    from models.admissions import Admission
    from models.appointments import Appointment
    from models.departments import Department

class Doctor(Base):
    __tablename__ = "doctors"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(150), nullable=False)
    last_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(15), unique=True, nullable=False)
    specialization: Mapped[str] = mapped_column(String(100), nullable=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), nullable=False)
    experience: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fees: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    availabilities: Mapped[list["Availability"]] = relationship(
        back_populates="doctor",
        cascade="all, delete-orphan",
    )
    department: Mapped["Department"] = relationship(
    back_populates="doctors",
)
    appointments: Mapped[list["Appointment"]] = relationship(
        back_populates="doctor"
    )
    admissions: Mapped[list["Admission"]] = relationship(
        "Admission",
        back_populates="doctor"
    )

class Availability(Base):
    __tablename__ = "availabilities"

    id: Mapped[int] = mapped_column(primary_key=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), nullable=False)
    day: Mapped[str] = mapped_column(String(10), nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    doctor: Mapped["Doctor"] = relationship(back_populates="availabilities")
    __table_args__ = (
        Index("idx_availabilities_doctor_day", "doctor_id", "day"),
    )
    


