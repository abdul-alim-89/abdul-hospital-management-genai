
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.doctors import Doctor, Department


def search_doctors(
    department_name: str,
    db: Session,
):
    if not department_name:
        raise ValueError("Department name is required.")

    stmt = (
        select(Doctor)
        .join(
            Department,
            Doctor.department_id == Department.id
        )
        .where(
            Department.name.ilike(department_name),
            Doctor.is_active.is_(True),
        )
    )

    doctors = db.scalars(stmt).all()

    return [
        {
            "doctor_id": doctor.id,
            "doctor_name": (
                f"{doctor.first_name} {doctor.last_name}"
            ),
            "department": doctor.department.name,
            "experience": doctor.experience,
            "consultation_fee": doctor.fees,
        }
        for doctor in doctors
    ]
