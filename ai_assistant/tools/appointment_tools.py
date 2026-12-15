
from datetime import date, datetime, time

from sqlalchemy import select, func
from sqlalchemy.orm import Session
from fastapi import HTTPException

from models.doctors import Doctor
from models.departments import Department
from services.appointments_service import get_available_time_slots


def check_appointment_availability(
    db: Session,
    department: str,
    appointment_date: date,
    appointment_time: time | None = None,
    doctor_name: str | None = None,
):
    """
    Check appointment availability from the database.

    Reuses get_available_time_slots().
    Does not create or modify appointments.
    """

    # Step 1: Validate appointment date
    if appointment_date < date.today():
        return {
            "success": False,
            "message": "Appointment date cannot be in the past.",
            "available_slots": [],
        }

    # Step 2: Find active doctors by department
    stmt = (
        select(Doctor)
        .join(
            Department,
            Department.id == Doctor.department_id
        )
        .where(
            Doctor.is_active.is_(True),
            func.lower(Department.name) == department.strip().lower(),
        )
    )

    # Step 3: Optional doctor name filter
    if doctor_name:
        cleaned_doctor_name = doctor_name.strip()
        if cleaned_doctor_name.lower().startswith("dr. "):
            cleaned_doctor_name = cleaned_doctor_name[4:]
        elif cleaned_doctor_name.lower().startswith("dr "):
            cleaned_doctor_name = cleaned_doctor_name[3:]

        full_name = func.concat(Doctor.first_name, " ", Doctor.last_name)
        stmt = stmt.where(func.lower(full_name) == cleaned_doctor_name.lower())

    doctors = db.scalars(stmt).all()

    if not doctors:
        return {
            "success": True,
            "department": department,
            "appointment_date": appointment_date.isoformat(),
            "available_slots": [],
            "total_available_slots": 0,
            "message": "No active doctors found in this department.",
        }

    # Step 4: Get available slots for each doctor
    available_slots = []

    for doctor in doctors:

        try:
            doctor_slots = get_available_time_slots(
                db=db,
                doctor_id=doctor.id,
                ap_date=appointment_date,
            )

        except HTTPException as exc:

            if exc.status_code == 404:
                continue

            raise

        # Step 5: Filter exact appointment time
        for slot in doctor_slots:

            slot_time = datetime.strptime(
                slot,
                "%H:%M"
            ).time()

            if (
                appointment_time is not None
                and slot_time != appointment_time
            ):
                continue

            available_slots.append({
                "doctor_id": doctor.id,
                "doctor_name": (
                    f"Dr. {doctor.first_name} "
                    f"{doctor.last_name}"
                ),
                "department": department,
                "appointment_date": appointment_date.isoformat(),
                "appointment_time": slot_time.strftime("%I:%M %p"),
                "consultation_fees": float(doctor.fees),
            })

    # Step 6: Return response
    return {
        "success": True,
        "department": department,
        "appointment_date": appointment_date.isoformat(),
        "appointment_time": (
            appointment_time.strftime("%I:%M %p")
            if appointment_time else None
        ),
        "available_slots": available_slots,
        "total_available_slots": len(available_slots),
        "message": (
            "Available appointment slots found."
            if available_slots
            else "No available slots found for the requested date and time."
        ),
        "data_source": "database",
    }
