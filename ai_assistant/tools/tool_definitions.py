
appointment_tool = {
    "type": "function",
    "function": {
        "name": "check_appointment_availability",
        "description": (
            "Check available hospital appointment slots for a department "
            "or a specific doctor on the requested date. "
            "An exact appointment time can optionally be provided. "
            "If no time is provided, return all available slots. "
            "This tool only checks availability and never books appointments."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "department": {
                    "type": "string",
                    "description": "Hospital department, for example Cardiology or Neurology."
                },
                "appointment_date": {
                    "type": "string",
                    "description": "Appointment date in YYYY-MM-DD format."
                },
                "appointment_time": {
                    "type": ["string", "null"],
                    "description": (
                        "Exact appointment time in HH:MM:SS 24-hour format, "
                        "for example 10:30:00. Use null if the patient "
                        "has not specified a time."
                    )
                },
                "doctor_name": {
                    "type": ["string", "null"],
                    "description": (
                        "Doctor's full name, for example Rahul Sharma. "
                        "Use null if the patient has not specified a doctor."
                    )
                }
            },
            "required": [
                "department",
                "appointment_date",
                "appointment_time",
                "doctor_name"
            ],
            "additionalProperties": False
        }
    }
}

search_doctors_tool = {
    "type": "function",
    "function": {
        "name": "search_doctors",
        "description": (
            "Search for active doctors in a hospital department. "
            "Use this tool when a patient asks for doctors in a specific "
            "department or wants to know which doctors are available. "
            "This tool only retrieves doctor information and does not "
            "check appointment slots or book appointments."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "department_name": {
                    "type": "string",
                    "description": (
                        "Name of the hospital department, "
                        "for example Cardiology, Neurology, or Orthopedics."
                    )
                }
            },
            "required": [
                "department_name"
            ],
            "additionalProperties": False
        }
    }
}
