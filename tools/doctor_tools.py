# from db.database import SessionLocal
# from models.doctors import Doctor
# from models.departments import Department
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from data.doctor_data import DOCTORS_DB

def run_search_doctors(department_name: str) -> list[dict]:

    cleaned = department_name.strip() if department_name else ""

    if not cleaned:
        raise ValueError("Department name is required.")

    doctors = [
        doctor
        for doctor in DOCTORS_DB
        if doctor["department"].lower() == cleaned.lower()
        and doctor["is_active"] is True
    ]

    return [
        {
            "id": doc["id"],
            "first_name": doc["first_name"],
            "last_name": doc["last_name"],
            "specialization": doc["specialization"],
            "department": doc["department"],
            "experience": doc["experience"],
            "fees": float(doc["fees"]) if doc["fees"] is not None else None,
        }
        for doc in doctors
    ]

# def run_search_doctors(department_name: str) -> list[dict]:
#     cleaned = department_name.strip() if department_name else ""
#     if not cleaned:
#         raise ValueError("Department name is required.")

#     with SessionLocal() as db:
#         stmt = (
#             select(Doctor)
#             .join(Doctor.department)
#             .options(selectinload(Doctor.department))
#             .where(
#                 Department.name.ilike(cleaned),
#                 Doctor.is_active.is_(True),
#             )
#         )
#         doctors = db.scalars(stmt).fetchall()

#         return [
#             {
#                 "id": doc.id,
#                 "first_name": doc.first_name,
#                 "last_name": doc.last_name,
#                 "specialization": doc.specialization,
#                 "department": doc.department.name if doc.department else None,
#                 "experience": doc.experience,
#                 "fees": float(doc.fees) if doc.fees is not None else None,
#             }
#             for doc in doctors
#         ]

# print(run_search_doctors(department_name="cardiology"))