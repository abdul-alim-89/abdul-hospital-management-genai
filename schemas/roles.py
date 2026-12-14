from enum import Enum

from pydantic import BaseModel, ConfigDict


class Role(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    description: str | None = None

class RoleName(str, Enum):
    Admin = "admin"
    Receptionist = "receptionist"
    Nurse = "nurse"
    Lab_technician = "lab_technician"
