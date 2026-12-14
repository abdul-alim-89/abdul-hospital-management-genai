
from datetime import date


# Temporary dummy doctor availability data
DUMMY_DOCTORS = [
    {
        "doctor_id": 1,
        "doctor_name": "Dr. Rahul Sharma",
        "department": "Cardiology",
        "slots": [
            {"date": "2026-12-11", "time": "09:00 AM"},
            {"date": "2026-12-11", "time": "10:00 AM"},
            {"date": "2026-12-11", "time": "11:00 AM"},
            {"date": "2026-12-11", "time": "02:00 PM"},
        ],
    },
    {
        "doctor_id": 2,
        "doctor_name": "Dr. Priya Verma",
        "department": "Cardiology",
        "slots": [
            {"date": "2026-12-11", "time": "09:30 AM"},
            {"date": "2026-12-11", "time": "11:30 AM"},
            {"date": "2026-12-11", "time": "03:00 PM"},
        ],
    },
    {
        "doctor_id": 3,
        "doctor_name": "Dr. Amit Patel",
        "department": "Neurology",
        "slots": [
            {"date": "2026-12-11", "time": "10:00 AM"},
            {"date": "2026-12-11", "time": "01:00 PM"},
        ],
    },
]


def check_appointment_availability(
    department: str,
    appointment_date: str,
    time_preference: str,
):
    """
    Check available appointment slots using dummy data.

    This tool only checks availability.
    It never books or modifies appointments.
    """

    # Step 1: Validate date
    try:
        date.fromisoformat(appointment_date)
    except ValueError:
        return {
            "success": False,
            "message": "Invalid date. Use YYYY-MM-DD format.",
            "available_slots": [],
        }

    # Step 2: Validate time preference
    allowed_preferences = [
        "morning",
        "afternoon",
        "evening",
    ]

    time_preference = time_preference.lower()

    if time_preference not in allowed_preferences:
        return {
            "success": False,
            "message": "Invalid time preference.",
            "available_slots": [],
        }

    # Step 3: Filter doctors by department
    matching_doctors = [
        doctor
        for doctor in DUMMY_DOCTORS
        if doctor["department"].lower() == department.lower()
    ]

    if not matching_doctors:
        return {
            "success": True,
            "department": department,
            "appointment_date": appointment_date,
            "time_preference": time_preference,
            "available_slots": [],
            "message": "No doctors found in this department.",
        }

    # Step 4: Filter available slots
    available_slots = []

    for doctor in matching_doctors:

        for slot in doctor["slots"]:

            if slot["date"] != appointment_date:
                continue

            hour = int(slot["time"].split(":")[0])

            if time_preference == "morning" and not (9 <= hour < 12):
                continue

            if time_preference == "afternoon" and not (12 <= hour < 17):
                continue

            if time_preference == "evening" and not (17 <= hour < 21):
                continue

            available_slots.append({
                "doctor_id": doctor["doctor_id"],
                "doctor_name": doctor["doctor_name"],
                "department": doctor["department"],
                "appointment_date": slot["date"],
                "appointment_time": slot["time"],
            })

    # Step 5: Return result
    return {
        "success": True,
        "department": department,
        "appointment_date": appointment_date,
        "time_preference": time_preference,
        "available_slots": available_slots,
        "total_available_slots": len(available_slots),
        "message": (
            "Available appointment slots found."
            if available_slots
            else "No available slots found for the requested time."
        ),
        "data_source": "dummy_data",
    }
