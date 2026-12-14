from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base

if TYPE_CHECKING:
    from models.patients import Patient


class Country(Base):
    __tablename__ = "countries"

    id: Mapped[int] = mapped_column(primary_key=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(5), unique=True, nullable=True)
    states: Mapped[list["State"]] = relationship("State", back_populates="country", cascade="all, delete-orphan")


class State(Base):
    __tablename__ = "states"

    id: Mapped[int] = mapped_column(primary_key=True, nullable=False)
    country_id: Mapped[int] = mapped_column(ForeignKey("countries.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(150), unique=True, nullable=True)
    country: Mapped["Country"] = relationship("Country", back_populates="states")
    addresses: Mapped[list["Address"]] = relationship("Address", back_populates="state")


class Address(Base):
    __tablename__ = "addresses"

    id: Mapped[int] = mapped_column(primary_key=True, nullable=False)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    
    address_line_1: Mapped[str] = mapped_column(Text, nullable=False)
    address_line_2: Mapped[str] = mapped_column(Text, nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    
    state_id: Mapped[int] = mapped_column(ForeignKey("states.id"), nullable=False)
    pincode: Mapped[str] = mapped_column(String(6), nullable=False)
    country_id: Mapped[int] = mapped_column(ForeignKey("countries.id"), nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    patient: Mapped["Patient"] = relationship("Patient", back_populates="addresses")
    state: Mapped["State"] = relationship("State", back_populates="addresses")
    country: Mapped["Country"] = relationship("Country")