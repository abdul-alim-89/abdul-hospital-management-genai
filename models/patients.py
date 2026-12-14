from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DATE, CheckConstraint, DateTime, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base

if TYPE_CHECKING:
    from models.address import Address
    from models.admissions import Admission
    from models.appointments import Appointment


class Patient(Base):

    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(primary_key=True, nullable=False)
    patient_code: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    first_name: Mapped[str] = mapped_column(String(150), nullable=False)
    last_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=True)
    phone: Mapped[str] = mapped_column(String(12), nullable=False, index=True)
    gender: Mapped[str] = mapped_column(String(10), nullable=False)
    dob: Mapped[date] = mapped_column(DATE, nullable=True)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    blood_group: Mapped[str] = mapped_column(String(5), nullable=True)
    aadhaar_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    addresses: Mapped["Address"] = relationship(
    back_populates="patient",
    uselist=False,
    cascade="all, delete-orphan"
)
    appointments: Mapped["Appointment"] = relationship(back_populates="patient")
    admissions: Mapped[list["Admission"]] = relationship(
    "Admission",
    back_populates="patient"
)

    __table_args__ = (CheckConstraint("age > 0", name="check_patient_age_postive"),
                      CheckConstraint("gender IN ('male', 'female', 'other')", name="check_patient_gender"),
                      CheckConstraint("blood_group IN ('A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-')", 
                                      name="check_patient_blood_group"),
                      Index( "idx_patients_duplicate_lower", func.lower("first_name"), func.lower("last_name"),
                            "phone","age"),)




    
