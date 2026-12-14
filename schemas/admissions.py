from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


class AdmissionStatus(str, Enum):

    ADMITTED = "admitted"
    DISCHARGED = "discharged"

class CreateAdmission(BaseModel):

    appointment_id: int | None = Field(gt=0, default=None)
    patient_id: int = Field(gt=0)
    doctor_id: int = Field(gt=0)
    ward_id: int = Field(gt=0)

class PatientAdmissionList(BaseModel):
    id: int
    appointment_id: int | None = Field(gt=0, default=None)
    patient_id: int = Field(gt=0)
    doctor_id: int = Field(gt=0)
    ward_id: int = Field(gt=0)
    status: AdmissionStatus
    discharge_date: date | None = None



